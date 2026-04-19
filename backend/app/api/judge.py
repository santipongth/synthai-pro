"""
Judge API Routes

This module handles the LLM Judge functionality for evaluating
and selecting the best response from multiple LLM outputs.
"""

from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.generation import GenerationRecord
from app.schemas.judge import (
    JudgeRequest,
    JudgeResponse,
    JudgingCriteria,
    JudgedResponse,
    ComparisonResult
)
from app.schemas.common import ResponseBase
from app.services.llm_judge import LLMJudgeService

router = APIRouter()


@router.post("", response_model=ResponseBase[JudgeResponse])
async def judge_responses(
    request: JudgeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ประเมินและเลือกคำตอบที่ดีที่สุดด้วย LLM Judge (Judge responses)
    
    - **responses**: รายการคำตอบที่ต้องการประเมิน
    - **criteria**: เกณฑ์การประเมิน (คุณภาพ, ความถูกต้อง, ความสร้างสรรค์)
    - **context**: บริบทเพิ่มเติมสำหรับการประเมิน
    - **record_id**: ID ของ generation record (optional)
    
    Returns:
        - คำตอบที่ดีที่สุด
        - คะแนนประเมินของแต่ละคำตอบ
        - เหตุผลในการเลือก
    """
    # ตรวจสอบ record ถ้ามีการระบุ
    if request.record_id:
        result = await db.execute(
            select(GenerationRecord).where(
                (GenerationRecord.id == request.record_id) & 
                (GenerationRecord.user_id == current_user.id)
            )
        )
        record = result.scalar_one_or_none()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ไม่พบ Generation Record ที่ระบุ"
            )
    
    # ตรวจสอบว่ามีคำตอบอย่างน้อย 2 อัน
    if len(request.responses) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ต้องมีคำตอบอย่างน้อย 2 อันสำหรับการประเมิน"
        )
    
    try:
        # เรียกใช้ LLM Judge Service
        judge_service = LLMJudgeService()
        
        judging_result = await judge_service.judge(
            responses=request.responses,
            criteria=request.criteria or JudgingCriteria(),
            context=request.context
        )
        
        # สร้าง response
        judged_responses = [
            JudgedResponse(
                model_name=r["model_name"],
                content=r["content"],
                scores=r["scores"],
                total_score=r["total_score"],
                rank=r["rank"]
            )
            for r in judging_result["ranked_responses"]
        ]
        
        return ResponseBase(
            success=True,
            message="ประเมินคำตอบสำเร็จ",
            data=JudgeResponse(
                best_response=judging_result["best_response"],
                best_model=judging_result["best_model"],
                judged_responses=judged_responses,
                judging_criteria=request.criteria or JudgingCriteria(),
                reasoning=judging_result.get("reasoning"),
                judged_at=judging_result["judged_at"]
            )
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการประเมิน: {str(e)}"
        )


@router.post("/compare", response_model=ResponseBase[ComparisonResult])
async def compare_two_responses(
    response_a: str,
    response_b: str,
    criteria: Optional[JudgingCriteria] = None,
    context: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    เปรียบเทียบคำตอบ 2 อันโดยตรง (Compare two responses)
    
    - **response_a**: คำตอบแรก
    - **response_b**: คำตอบที่สอง
    - **criteria**: เกณฑ์การเปรียบเทียบ
    - **context**: บริบทเพิ่มเติม
    
    Returns:
        - คำตอบที่ชนะ
        - คะแนนเปรียบเทียบ
        - ความเหมือน/ต่าง
    """
    try:
        judge_service = LLMJudgeService()
        
        comparison = await judge_service.compare(
            response_a=response_a,
            response_b=response_b,
            criteria=criteria or JudgingCriteria(),
            context=context
        )
        
        return ResponseBase(
            success=True,
            message="เปรียบเทียบคำตอบสำเร็จ",
            data=ComparisonResult(
                winner=comparison["winner"],
                winner_content=comparison["winner_content"],
                similarity_score=comparison["similarity_score"],
                differences=comparison["differences"],
                a_scores=comparison["a_scores"],
                b_scores=comparison["b_scores"],
                reasoning=comparison.get("reasoning")
            )
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการเปรียบเทียบ: {str(e)}"
        )


@router.post("/batch", response_model=ResponseBase[List[JudgeResponse]])
async def judge_batch(
    requests: List[JudgeRequest],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ประเมินหลายชุดคำตอบพร้อมกัน (Batch judging)
    
    - รองรับการประเมินหลายชุดคำตอบในคำขอเดียว
    - คืนค่าผลลัพธ์เป็นรายการ
    """
    results = []
    errors = []
    
    judge_service = LLMJudgeService()
    
    for idx, req in enumerate(requests):
        try:
            if len(req.responses) < 2:
                errors.append({
                    "index": idx,
                    "error": "ต้องมีคำตอบอย่างน้อย 2 อัน"
                })
                continue
            
            judging_result = await judge_service.judge(
                responses=req.responses,
                criteria=req.criteria or JudgingCriteria(),
                context=req.context
            )
            
            judged_responses = [
                JudgedResponse(
                    model_name=r["model_name"],
                    content=r["content"],
                    scores=r["scores"],
                    total_score=r["total_score"],
                    rank=r["rank"]
                )
                for r in judging_result["ranked_responses"]
            ]
            
            results.append(JudgeResponse(
                best_response=judging_result["best_response"],
                best_model=judging_result["best_model"],
                judged_responses=judged_responses,
                judging_criteria=req.criteria or JudgingCriteria(),
                reasoning=judging_result.get("reasoning"),
                judged_at=judging_result["judged_at"]
            ))
            
        except Exception as e:
            errors.append({
                "index": idx,
                "error": str(e)
            })
    
    return ResponseBase(
        success=len(errors) == 0,
        message=f"ประเมินสำเร็จ {len(results)}/{len(requests)} ชุด" + (f" (ข้อผิดพลาด: {len(errors)})" if errors else ""),
        data=results,
        errors=errors if errors else None
    )
