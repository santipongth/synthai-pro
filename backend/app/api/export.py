"""
Export API Routes.

Streams datasets and synthetic-generation history out of SynthAI Pro in
fine-tune-ready formats (Alpaca, ShareGPT, DPO, RLHF, OpenAI fine-tune,
Parquet, HF Dataset bundle, plus JSON / CSV / JSONL). Supports direct push
to the Hugging Face Hub.
"""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.dataset import Dataset, GeneratedRecord
from app.models.generation import GenerationRecord
from app.models.user import User
from app.schemas.common import ResponseBase
from app.services.export_service import ExportFormat as ServiceExportFormat
from app.services.export_service import ExportService

router = APIRouter()


# ─────────────────────────────────────────────────── request schemas ──


class DatasetExportRequest(BaseModel):
    format: str = Field(..., description="Format: json|jsonl|csv|parquet|alpaca|sharegpt|dpo|rlhf|openai_finetune|hf_dataset")
    review_status: Optional[str] = Field(default=None, description="Filter by review_status (e.g. approved)")
    max_records: Optional[int] = Field(default=None, ge=1, le=100000)
    include_metadata: bool = Field(default=False)
    splits: Optional[dict] = Field(
        default=None,
        description="Only used by hf_dataset; e.g. {'train':0.8,'validation':0.1,'test':0.1}",
    )
    system_prompt: Optional[str] = Field(default=None, description="Used by openai_finetune")


class GenerationHistoryExportRequest(BaseModel):
    format: str = Field(..., description="Format: json|jsonl|csv|parquet")
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    max_records: int = Field(default=10000, ge=1, le=100000)


class HuggingFacePushRequest(BaseModel):
    dataset_id: UUID
    repo_id: str = Field(..., description="HF Hub repo id, e.g. 'username/my-dataset'")
    token: str = Field(..., description="HF Hub access token with write permission")
    private: bool = Field(default=True)
    review_status: Optional[str] = Field(default="approved")
    splits: Optional[dict] = Field(default=None)


class HuggingFacePushResponse(BaseModel):
    repo_id: str
    repo_url: str
    private: bool
    record_count: int
    uploaded_files: List[str]


# ─────────────────────────────────────────────────── helpers ──


def _parse_format(raw: str) -> ServiceExportFormat:
    try:
        return ServiceExportFormat(raw.lower())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"รูปแบบ '{raw}' ไม่รองรับ",
        )


async def _load_dataset_records(
    db: AsyncSession,
    dataset_id: UUID,
    user_id: UUID,
    review_status: Optional[str] = None,
    max_records: Optional[int] = None,
) -> List[dict]:
    dataset = (
        await db.execute(
            select(Dataset).where(
                Dataset.id == dataset_id,
                Dataset.owner_id == user_id,
                Dataset.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบ Dataset ที่ระบุ",
        )

    stmt = (
        select(GeneratedRecord)
        .where(
            GeneratedRecord.dataset_id == dataset_id,
            GeneratedRecord.deleted_at.is_(None),
        )
        .order_by(GeneratedRecord.created_at.asc())
    )
    if review_status:
        stmt = stmt.where(GeneratedRecord.review_status == review_status)
    if max_records:
        stmt = stmt.limit(max_records)

    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": str(r.id),
            "dataset_id": str(r.dataset_id),
            "data": r.data or {},
            "quality_score": r.quality_score,
            "confidence_score": r.confidence_score,
            "review_status": r.review_status.value if r.review_status else None,
            "version": r.version,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "metadata": r.meta_data or {},
        }
        for r in rows
    ]


def _stream_result(result) -> StreamingResponse:
    import io

    payload = result.data
    if isinstance(payload, str):
        body = payload.encode("utf-8")
    else:
        body = payload
    return StreamingResponse(
        io.BytesIO(body),
        media_type=result.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}"',
            "X-Record-Count": str(result.record_count),
        },
    )


# ─────────────────────────────────────────────────── routes ──


@router.get("/formats", response_model=ResponseBase[List[dict]])
async def list_supported_formats(
    current_user: User = Depends(get_current_user),
) -> Any:
    return ResponseBase(
        success=True,
        message="ดึงรายการรูปแบบสำเร็จ",
        data=ExportService().get_supported_formats(),
    )


@router.post("/datasets/{dataset_id}")
async def export_dataset(
    dataset_id: UUID,
    request: DatasetExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export a dataset's records in the requested format. Streams the file directly."""
    fmt = _parse_format(request.format)
    records = await _load_dataset_records(
        db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        review_status=request.review_status,
        max_records=request.max_records,
    )
    if not records:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบข้อมูลที่ตรงตามเงื่อนไข",
        )

    service = ExportService()
    try:
        result = await service.format_records(
            records,
            export_format=fmt,
            splits=request.splits,
            system_prompt=request.system_prompt,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการส่งออก: {exc}",
        )

    return _stream_result(result)


@router.post("/generations")
async def export_generation_history(
    request: GenerationHistoryExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export the user's LLM generation history (council results) in the requested format."""
    fmt = _parse_format(request.format)

    stmt = (
        select(GenerationRecord)
        .where(GenerationRecord.user_id == current_user.id)
        .order_by(desc(GenerationRecord.created_at))
        .limit(request.max_records)
    )
    if request.date_from:
        stmt = stmt.where(GenerationRecord.created_at >= request.date_from)
    if request.date_to:
        stmt = stmt.where(GenerationRecord.created_at <= request.date_to)

    rows = (await db.execute(stmt)).scalars().all()
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบประวัติการสร้างข้อมูล",
        )

    records = [
        {
            "id": str(r.id),
            "data": {
                "prompt": r.prompt,
                "response": r.selected_content,
            },
            "quality_score": r.judge_score,
            "confidence_score": r.consensus_score,
            "review_status": r.review_status,
            "consensus_level": r.consensus_level,
            "judge_decision": r.judge_decision,
            "models_used": r.models_used,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    service = ExportService()
    try:
        result = await service.format_records(records, export_format=fmt)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการส่งออก: {exc}",
        )

    return _stream_result(result)


@router.post(
    "/datasets/{dataset_id}/push-hf-hub",
    response_model=ResponseBase[HuggingFacePushResponse],
)
async def push_dataset_to_hf_hub(
    dataset_id: UUID,
    request: HuggingFacePushRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Push a dataset's records directly to the Hugging Face Hub as Parquet splits."""
    if request.dataset_id != dataset_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "dataset_id mismatch")

    records = await _load_dataset_records(
        db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        review_status=request.review_status,
    )
    if not records:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบข้อมูลที่ตรงตามเงื่อนไข",
        )

    service = ExportService()
    try:
        info = await service.push_to_hf_hub(
            data=records,
            repo_id=request.repo_id,
            token=request.token,
            private=request.private,
            splits=request.splits,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Hugging Face push failed: {exc}",
        )

    return ResponseBase(
        success=True,
        message="อัปโหลดไปยัง Hugging Face Hub สำเร็จ",
        data=HuggingFacePushResponse(**info),
    )


@router.post("/preview", response_model=ResponseBase[dict])
async def preview_dataset_export(
    dataset_id: UUID = Query(..., description="Dataset ID"),
    review_status: Optional[str] = Query(default=None),
    preview_limit: int = Query(5, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Preview the first N records that would be exported."""
    records = await _load_dataset_records(
        db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        review_status=review_status,
        max_records=preview_limit,
    )
    return ResponseBase(
        success=True,
        message="แสดงตัวอย่างสำเร็จ",
        data={
            "preview": records,
            "preview_count": len(records),
        },
    )
