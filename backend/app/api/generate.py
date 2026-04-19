"""
Generation API Routes

This module handles synthetic data generation using the LLM Council pattern
with rate limiting (10 generations per day per user).
"""

import asyncio
import json
import re
from typing import Any, List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.dataset import Dataset, GeneratedRecord, ReviewStatus
from app.models.generation import GenerationRecord
from app.schemas.generation import (
    GenerateRequest,
    GenerateResponse,
    LLMResponse,
    GenerationRecordResponse
)
from app.schemas.common import ResponseBase
from app.services.llm_council import LLMCouncilService
from app.services.llm_judge import LLMJudgeService, JudgeDecision
from app.services.knowledge_processor import KnowledgeProcessorService
from app.services.notification_service import emit_notification
from app.models.notification import NotificationSeverity, NotificationType
from app.config import settings

router = APIRouter()


async def check_rate_limit(user: User, db: AsyncSession) -> bool:
    """
    ตรวจสอบว่าผู้ใช้ยังเหลือโควต้าการสร้างข้อมูลหรือไม่
    
    Returns:
        bool: True ถ้ายังสามารถสร้างข้อมูลได้, False ถ้าเกินลิมิต
    """
    # นับจำนวนการสร้างข้อมูลในวันนี้
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    result = await db.execute(
        select(func.count()).where(
            (GenerationRecord.user_id == user.id) &
            (GenerationRecord.created_at >= today_start) &
            (GenerationRecord.created_at < today_end)
        )
    )
    daily_count = result.scalar() or 0
    
    return daily_count < settings.daily_generation_limit


@router.post("", response_model=ResponseBase[GenerateResponse])
async def generate_synthetic_data(
    request: GenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    สร้างข้อมูลสังเคราะห์ด้วย LLM Council (Generate synthetic data)
    
    - **prompt**: คำสั่งสำหรับการสร้างข้อมูล
    - **dataset_id**: ID ของ dataset (optional)
    - **models**: รายการโมเดล LLM ที่ต้องการใช้
    - **temperature**: ค่าความสร้างสรรค์ (0.0 - 1.0)
    - **max_tokens**: จำนวน token สูงสุด
    
    Rate Limit: 10 ครั้งต่อวันต่อผู้ใช้
    """
    # ตรวจสอบ rate limit
    can_generate = await check_rate_limit(current_user, db)
    if not can_generate:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"คุณใช้โควต้าการสร้างข้อมูลครบ {settings.daily_generation_limit} ครั้งต่อวันแล้ว กรุณารอถึงวันพรุ่งนี้"
        )
    
    # ตรวจสอบ dataset ถ้ามีการระบุ
    dataset = None
    if request.dataset_id:
        result = await db.execute(
            select(Dataset).where(
                (Dataset.id == request.dataset_id) & 
                (Dataset.owner_id == current_user.id)
            )
        )
        dataset = result.scalar_one_or_none()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ไม่พบ Dataset ที่ระบุ"
            )
    
    try:
        # ======================== Stage 0: Optional RAG retrieval =============
        rag_used = False
        rag_chunks_meta: List[dict] = []
        rag_context: str = request.context or ""

        if request.knowledge_source_ids:
            rag_processor = KnowledgeProcessorService()
            retrieved = await rag_processor.search(
                query=request.prompt,
                db=db,
                user_id=current_user.id,
                top_k=request.rag_top_k,
                source_ids=request.knowledge_source_ids,
                min_score=request.rag_min_score,
            )
            if retrieved:
                retrieved_block = await rag_processor.build_context_string(retrieved)
                rag_context = (
                    f"{rag_context}\n\n{retrieved_block}".strip()
                    if rag_context
                    else retrieved_block
                )
                rag_used = True
                rag_chunks_meta = [
                    {
                        "chunk_id": str(c.chunk_id),
                        "knowledge_source_id": str(c.knowledge_source_id),
                        "source_name": c.source_name,
                        "source_document": c.source_document,
                        "chunk_index": c.chunk_index,
                        "score": c.score,
                    }
                    for c in retrieved
                ]

        # ======================== Stage 1: LLM Council ========================
        council_service = LLMCouncilService()

        council_result = await council_service.generate(
            prompt=request.prompt,
            user_id=str(current_user.id),
            models=request.models or getattr(settings, "DEFAULT_LLM_MODELS", None),
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            context=rag_context or None,
            use_rag=rag_used,
        )

        # Build raw_responses from the new ConsensusResult / AgentResponse types
        raw_responses = [
            {
                "model": r.agent.label,
                "content": r.content,
                "tokens_used": r.tokens_used,
                "latency_ms": r.latency_ms,
                "status": "success" if r.ok else "error",
                "error": r.error,
                "is_selected": r.agent.label == council_result.selected_agent,
                "consensus_score": council_result.score,
                "consensus_level": council_result.level.value,
            }
            for r in council_result.all_responses
        ]

        # ======================== Stage 2: LLM Judge ==========================
        judge_service = LLMJudgeService()
        schema = getattr(request, "schema", None)

        judge_result = await judge_service.evaluate(
            prompt=request.prompt,
            response=council_result.selected_response,
            schema=schema,
            consensus_level=council_result.level.value,
            consensus_score=council_result.score,
            judge_config=getattr(dataset, "judge_config", None) if dataset else None,
        )

        # Map judge decision to review_status for the DB record
        review_status_map = {
            JudgeDecision.AUTO_APPROVE:    "approved",
            JudgeDecision.HITL_REVIEW:     "pending",
            JudgeDecision.PRIORITY_REVIEW: "pending",
            JudgeDecision.AUTO_REJECT:     "rejected",
        }
        review_status = review_status_map.get(judge_result.decision, "pending")

        # Build judge metadata for storage
        judge_meta = {
            "decision": judge_result.decision.value,
            "decision_label": judge_result.decision_label,
            "overall_score": judge_result.overall_score,
            "overall_pct": judge_result.overall_pct,
            "fallback_used": judge_result.fallback_used,
            "dimensions": [
                {
                    "name": d.name,
                    "weight": d.weight,
                    "raw_score": d.raw_score,
                    "weighted_score": d.weighted_score,
                    "feedback": d.feedback,
                }
                for d in judge_result.dimensions
            ],
        }

        # ======================== Persist =====================================
        record = GenerationRecord(
            user_id=current_user.id,
            dataset_id=request.dataset_id,
            prompt=request.prompt,
            models_used=[r["model"] for r in raw_responses],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            responses=raw_responses,
            status="completed",
            # Store selected content + judge metadata
            selected_content=council_result.selected_response,
            consensus_level=council_result.level.value,
            consensus_score=council_result.score,
            judge_score=judge_result.overall_score,
            judge_decision=judge_result.decision.value,
            judge_metadata=judge_meta,
            review_status=review_status,
            synthesis_used=council_result.synthesis_used,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)

        # Persist a GeneratedRecord on the target dataset so it shows up
        # in the dataset detail page / records tab.
        if request.dataset_id and dataset is not None:
            parsed_data: dict
            try:
                parsed_data = json.loads(council_result.selected_response)
                if not isinstance(parsed_data, dict):
                    parsed_data = {"output": parsed_data}
            except (json.JSONDecodeError, TypeError):
                parsed_data = {"output": council_result.selected_response}

            review_status_enum = {
                "approved": ReviewStatus.APPROVED,
                "pending": ReviewStatus.PENDING,
                "rejected": ReviewStatus.REJECTED,
            }.get(review_status, ReviewStatus.PENDING)

            ds_record = GeneratedRecord(
                dataset_id=dataset.id,
                data=parsed_data,
                raw_output=council_result.selected_response,
                quality_score=judge_result.overall_score,
                confidence_score=council_result.score,
                review_status=review_status_enum,
                meta_data={
                    "source": "generate",
                    "generation_record_id": str(record.id),
                    "selected_agent": council_result.selected_agent,
                    "consensus_level": council_result.level.value,
                    "consensus_score": council_result.score,
                    "judge_decision": judge_result.decision.value,
                    "judge_score_pct": judge_result.overall_pct,
                    "models_used": [r["model"] for r in raw_responses],
                    "synthesis_used": council_result.synthesis_used,
                },
            )
            db.add(ds_record)

            dataset.records_generated = (dataset.records_generated or 0) + 1
            if review_status_enum == ReviewStatus.APPROVED:
                dataset.records_approved = (dataset.records_approved or 0) + 1
            elif review_status_enum == ReviewStatus.REJECTED:
                dataset.records_rejected = (dataset.records_rejected or 0) + 1
            await db.commit()

        # Emit completion notification (matches Judge decision severity)
        sev = (
            NotificationSeverity.SUCCESS if judge_result.decision == JudgeDecision.AUTO_APPROVE
            else NotificationSeverity.WARNING if judge_result.decision == JudgeDecision.AUTO_REJECT
            else NotificationSeverity.INFO
        )
        await emit_notification(
            db, current_user.id,
            type=NotificationType.GENERATION_COMPLETED,
            severity=sev,
            title=f"Generation complete — {judge_result.overall_pct:.1f}%",
            message=(f"{judge_result.decision_label}. "
                     f"Consensus: {council_result.level.value} ({council_result.score*100:.0f}%)."),
            link_url=(f"/datasets/{request.dataset_id}" if request.dataset_id else "/generate"),
            payload={
                "record_id": str(record.id),
                "dataset_id": str(request.dataset_id) if request.dataset_id else None,
                "judge_decision": judge_result.decision.value,
                "judge_score": judge_result.overall_pct,
            },
        )

        # นับจำนวนการสร้างวันนี้เพื่อคำนวณโควต้า
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        count_result = await db.execute(
            select(func.count()).where(
                (GenerationRecord.user_id == current_user.id) &
                (GenerationRecord.created_at >= today_start) &
                (GenerationRecord.created_at < today_end)
            )
        )
        daily_used = count_result.scalar() or 0

        # สร้าง response
        llm_responses = [
            LLMResponse(
                model_name=r["model"],
                content=r["content"],
                tokens_used=r.get("tokens_used"),
                latency_ms=r.get("latency_ms"),
                status=r.get("status", "success")
            )
            for r in raw_responses
        ]

        return ResponseBase(
            success=True,
            message="สร้างข้อมูลสำเร็จ",
            data=GenerateResponse(
                record_id=record.id,
                prompt=request.prompt,
                responses=llm_responses,
                generated_at=record.created_at,
                remaining_quota=max(0, settings.daily_generation_limit - daily_used),
                # Stage 1 Council results
                consensus_level=council_result.level.value,
                consensus_score=council_result.score,
                selected_response=council_result.selected_response,
                selected_agent=council_result.selected_agent,
                synthesis_used=council_result.synthesis_used,
                # Stage 2 Judge results
                judge_score=judge_result.overall_pct,
                judge_decision=judge_result.decision.value,
                judge_decision_label=judge_result.decision_label,
                judge_dimensions=judge_meta["dimensions"],
                rag_used=rag_used,
                rag_chunks=rag_chunks_meta or None,
            )
        )
        
    except Exception as e:
        # บันทึกข้อผิดพลาด
        error_record = GenerationRecord(
            user_id=current_user.id,
            dataset_id=request.dataset_id,
            prompt=request.prompt,
            models_used=request.models or settings.DEFAULT_LLM_MODELS,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            responses=[],
            status="failed",
            error_message=str(e)
        )
        db.add(error_record)
        await db.commit()

        await emit_notification(
            db, current_user.id,
            type=NotificationType.GENERATION_FAILED,
            severity=NotificationSeverity.ERROR,
            title="Generation failed",
            message=str(e)[:500],
            link_url="/generate",
            payload={
                "dataset_id": str(request.dataset_id) if request.dataset_id else None,
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการสร้างข้อมูล: {str(e)}"
        )


@router.get("/history", response_model=ResponseBase[List[GenerationRecordResponse]])
async def get_generation_history(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงประวัติการสร้างข้อมูลของผู้ใช้ (Get generation history)
    
    - แสดงเฉพาะประวัติของผู้ใช้ที่ล็อกอิน
    - เรียงลำดับจากใหม่ไปเก่า
    """
    result = await db.execute(
        select(GenerationRecord)
        .where(GenerationRecord.user_id == current_user.id)
        .order_by(GenerationRecord.created_at.desc())
        .limit(limit)
    )
    records = result.scalars().all()
    
    return ResponseBase(
        success=True,
        message="ดึงประวัติการสร้างข้อมูลสำเร็จ",
        data=[GenerationRecordResponse.model_validate(r) for r in records]
    )


@router.get("/quota", response_model=ResponseBase[dict])
async def get_quota_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงสถานะโควต้าการใช้งาน (Get quota status)
    
    - แสดงจำนวนครั้งที่ใช้ไปและคงเหลือ
    """
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    result = await db.execute(
        select(func.count()).where(
            (GenerationRecord.user_id == current_user.id) &
            (GenerationRecord.created_at >= today_start) &
            (GenerationRecord.created_at < today_end)
        )
    )
    daily_used = result.scalar() or 0
    
    providers_configured = {
        "openai": bool(settings.openai_api_key),
        "anthropic": bool(getattr(settings, "anthropic_api_key", None)),
        "gemini": bool(settings.google_ai_api_key),
    }
    has_real_provider = any(providers_configured.values())

    return ResponseBase(
        success=True,
        message="ดึงสถานะโควต้าสำเร็จ",
        data={
            "daily_limit": settings.daily_generation_limit,
            "daily_used": daily_used,
            "daily_remaining": max(0, settings.daily_generation_limit - daily_used),
            "resets_at": today_end.isoformat(),
            "providers_configured": providers_configured,
            "demo_mode": not has_real_provider,
        },
    )


@router.get("/jobs/{generation_id}/stream")
async def stream_generation_progress(
    generation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Stream generation progress via Server-Sent Events (SSE).

    Polls the GenerationRecord status and streams updates.
    Client connects with EventSource('/generate/jobs/{id}/stream')
    """
    async def event_generator():
        last_status = None
        timeout_count = 0
        max_timeout = 60  # 60 * 2s = 120s max

        while timeout_count < max_timeout:
            try:
                result = await db.execute(
                    select(GenerationRecord).where(
                        GenerationRecord.id == generation_id,
                        GenerationRecord.user_id == current_user.id
                    )
                )
                record = result.scalar_one_or_none()

                if record is None:
                    yield f"data: {json.dumps({'error': 'not_found', 'message': 'Generation not found'})}\n\n"
                    return

                current_status = record.status

                # Only send if status changed or first iteration
                if current_status != last_status:
                    event_data = {
                        "generation_id": str(record.id),
                        "status": current_status,
                        "progress": 100 if current_status == "completed" else (10 if current_status == "pending" else 50),
                        "message": {
                            "pending": "รอการประมวลผล...",
                            "processing": "กำลังสร้างข้อมูล...",
                            "completed": "สร้างข้อมูลสำเร็จ",
                            "failed": "เกิดข้อผิดพลาด"
                        }.get(current_status, current_status),
                    }
                    if current_status == "failed" and record.error_message:
                        event_data["error"] = record.error_message

                    yield f"data: {json.dumps(event_data)}\n\n"
                    last_status = current_status

                # Stop streaming if terminal state
                if current_status in ["completed", "failed", "cancelled"]:
                    return

            except Exception as e:
                yield f"data: {json.dumps({'error': 'stream_error', 'message': str(e)})}\n\n"
                return

            await asyncio.sleep(2)
            timeout_count += 1

        # Timeout
        yield f"data: {json.dumps({'error': 'timeout', 'message': 'Stream timeout'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/infer-schema")
async def infer_schema_from_examples(
    request: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Infer schema, system_prompt, and few-shot examples from user-provided samples.

    Body: {
        "examples": ["example1", "example2", "example3"],
        "task_description": "optional description of what the data should look like"
    }
    """
    examples = request.get("examples", [])
    task_description = request.get("task_description", "")

    if not examples or len(examples) < 1:
        raise HTTPException(status_code=400, detail="กรุณาระบุตัวอย่างอย่างน้อย 1 รายการ")

    if len(examples) > 10:
        raise HTTPException(status_code=400, detail="ตัวอย่างสูงสุด 10 รายการ")

    try:
        examples_text = "\n\n".join([f"Example {i+1}:\n{ex}" for i, ex in enumerate(examples)])
        task_ctx = f"\nTask description: {task_description}" if task_description else ""

        infer_prompt = f"""Analyze these data examples and infer a schema for synthetic data generation.{task_ctx}

Examples:
{examples_text}

Return a JSON object with EXACTLY this structure (no other text):
{{
  "schema_fields": [
    {{"name": "field_name", "type": "string|number|boolean|array|object", "description": "field description", "required": true}}
  ],
  "system_prompt": "A detailed system prompt for generating similar data. Should be in Thai if examples are Thai.",
  "few_shot_examples": [
    {{"field1": "value1", "field2": "value2"}}
  ],
  "suggested_name": "A short name for this dataset type",
  "description": "A description of what this data represents"
}}"""

        council_service = LLMCouncilService()
        result = await council_service.generate(
            prompt=infer_prompt,
            user_id=str(current_user.id),
            providers=["openai"],
            temperature=0.3,
            max_tokens=2000,
        )

        # ConsensusResult.selected_response holds the final answer
        response_text = result.selected_response

        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            inferred = json.loads(json_match.group())
        else:
            raise ValueError("Could not extract JSON from LLM response")

        return ResponseBase(
            success=True,
            message="วิเคราะห์โครงสร้างข้อมูลสำเร็จ",
            data=inferred
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"เกิดข้อผิดพลาดในการวิเคราะห์: {str(e)}"
        )


# ─── Multi-turn Dialogue Generation (T3 #12) ──────────────────────────────────


from pydantic import BaseModel, Field
from uuid import UUID as _UUID
from typing import Optional as _Optional


class DialogueGenerateRequest(BaseModel):
    seed_prompt: str = Field(..., min_length=1, max_length=10000,
                             description="The opening user message that starts the conversation")
    system_prompt: _Optional[str] = Field(default=None,
                                          description="Assistant system instruction")
    user_persona: _Optional[str] = Field(default=None,
                                         description="Persona for the agent that plays the user role")
    turns: int = Field(default=3, ge=1, le=20,
                       description="Number of assistant turns")
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=128, le=4096)
    dataset_id: _Optional[_UUID] = Field(default=None,
                                         description="If set, persist the dialogue as a record in this dataset")


@router.post("/dialogue", response_model=ResponseBase[dict])
async def generate_dialogue(
    request: DialogueGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Generate a multi-turn dialogue (system → user → assistant → user → assistant).

    Two LLM agents alternate as user and assistant. Output is in both
    ShareGPT and OpenAI chat formats — paste straight into a fine-tune
    pipeline. Optionally persist as a GeneratedRecord on a dataset.
    """
    if not await check_rate_limit(current_user, db):
        raise HTTPException(status_code=429, detail="เกินโควต้าการสร้างข้อมูลรายวัน")

    dataset = None
    if request.dataset_id:
        ds = (await db.execute(
            select(Dataset).where(
                (Dataset.id == request.dataset_id)
                & (Dataset.owner_id == current_user.id)
                & (Dataset.deleted_at.is_(None))
            )
        )).scalar_one_or_none()
        if not ds:
            raise HTTPException(404, "ไม่พบ Dataset ที่ระบุ")
        dataset = ds

    council = LLMCouncilService()
    try:
        dialogue = await council.generate_dialogue(
            seed_prompt=request.seed_prompt,
            system_prompt=request.system_prompt,
            turns=request.turns,
            user_persona=request.user_persona,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(500, f"เกิดข้อผิดพลาดในการสร้างบทสนทนา: {exc}")

    persisted_record_id = None
    if dataset:
        from app.models.dataset import GeneratedRecord, ReviewStatus
        rec = GeneratedRecord(
            dataset_id=dataset.id,
            data={
                "type": "dialogue",
                "messages": dialogue["sharegpt"]["conversations"],
                "openai_chat": dialogue["openai_chat"]["messages"],
                "turn_count": dialogue["turn_count"],
            },
            review_status=ReviewStatus.PENDING,
            confidence_score=None,
            quality_score=None,
            meta_data={
                "source": "dialogue_generation",
                "assistant_agent": dialogue["assistant_agent"],
                "user_agent": dialogue["user_agent"],
                "seed_prompt": request.seed_prompt,
            },
        )
        db.add(rec)
        dataset.records_generated = (dataset.records_generated or 0) + 1
        await db.commit()
        await db.refresh(rec)
        persisted_record_id = str(rec.id)

    # Track quota
    quota_record = GenerationRecord(
        user_id=current_user.id,
        prompt=request.seed_prompt,
        models_used=[dialogue["assistant_agent"], dialogue["user_agent"]],
        responses=[],
        status="completed",
        dataset_id=request.dataset_id,
    )
    db.add(quota_record)
    await db.commit()

    return ResponseBase(
        success=True,
        message=f"สร้างบทสนทนา {dialogue['turn_count']} รอบสำเร็จ",
        data={
            **dialogue,
            "persisted_record_id": persisted_record_id,
            "dataset_id": str(request.dataset_id) if request.dataset_id else None,
        },
    )
