"""
Review API Routes

This module handles the review workflow for generated synthetic data,
allowing users to review, approve, or reject generated records.
"""

from typing import Any, List, Optional
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.generation import GenerationRecord
from app.models.review import ReviewRecord
from app.schemas.review import (
    ReviewRecordResponse,
    ReviewUpdateRequest,
    ReviewListResponse,
    ReviewStats,
    ReviewAction
)
from app.schemas.common import ResponseBase, PaginationParams

router = APIRouter()


@router.get("", response_model=ResponseBase[ReviewListResponse])
async def list_reviews(
    pagination: PaginationParams = Depends(),
    status_filter: Optional[str] = Query(None, alias="status", description="กรองตามสถานะ: pending, approved, rejected"),
    dataset_id: Optional[UUID] = Query(None, description="กรองตาม Dataset ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงรายการข้อมูลที่รอการตรวจสอบ (List records for review)
    
    - แสดงเฉพาะข้อมูลของผู้ใช้ที่ล็อกอิน
    - รองรับการกรองตามสถานะและ dataset
    - เรียงลำดับตามวันที่สร้าง
    """
    # สร้าง query พื้นฐาน
    query = select(GenerationRecord).where(
        (GenerationRecord.user_id == current_user.id) &
        (GenerationRecord.status == "completed")
    )
    
    # เพิ่มเงื่อนไขการกรองตาม dataset
    if dataset_id:
        query = query.where(GenerationRecord.dataset_id == dataset_id)
    
    # กรองตามสถานะการตรวจสอบ (ถ้ามี)
    if status_filter:
        # Join กับ ReviewRecord เพื่อกรองตามสถานะการตรวจสอบ
        query = query.outerjoin(
            ReviewRecord,
            ReviewRecord.generation_id == GenerationRecord.id
        )
        if status_filter == "pending":
            query = query.where(ReviewRecord.id.is_(None))
        elif status_filter in ["approved", "rejected"]:
            query = query.where(ReviewRecord.status == status_filter)
    
    # นับจำนวนรายการทั้งหมด
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # ดึงข้อมูลแบบแบ่งหน้า
    query = query.order_by(desc(GenerationRecord.created_at))
    query = query.offset((pagination.page - 1) * pagination.page_size)
    query = query.limit(pagination.page_size)
    
    result = await db.execute(query)
    records = result.scalars().all()
    
    # ดึงข้อมูลการตรวจสอบสำหรับแต่ละ record
    review_items = []
    for record in records:
        review_result = await db.execute(
            select(ReviewRecord).where(ReviewRecord.generation_id == record.id)
        )
        review = review_result.scalar_one_or_none()
        
        review_items.append(ReviewRecordResponse(
            generation_id=record.id,
            prompt=record.prompt,
            responses=record.responses,
            status=review.status if review else "pending",
            reviewed_at=review.reviewed_at if review else None,
            reviewed_by=review.reviewed_by if review else None,
            notes=review.notes if review else None,
            selected_response=review.selected_response if review else None,
            created_at=record.created_at
        ))
    
    return ResponseBase(
        success=True,
        message="ดึงรายการตรวจสอบสำเร็จ",
        data=ReviewListResponse(
            items=review_items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=(total + pagination.page_size - 1) // pagination.page_size
        )
    )


@router.get("/{record_id}", response_model=ResponseBase[ReviewRecordResponse])
async def get_review(
    record_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงข้อมูลการตรวจสอบตาม ID (Get review by record ID)
    
    - ตรวจสอบสิทธิ์การเข้าถึง
    - แสดงรายละเอียดการตรวจสอบทั้งหมด
    """
    # ค้นหา generation record
    result = await db.execute(
        select(GenerationRecord).where(
            (GenerationRecord.id == record_id) & 
            (GenerationRecord.user_id == current_user.id)
        )
    )
    record = result.scalar_one_or_none()
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบ Generation Record หรือคุณไม่มีสิทธิ์เข้าถึง"
        )
    
    # ค้นหาข้อมูลการตรวจสอบ
    review_result = await db.execute(
        select(ReviewRecord).where(ReviewRecord.generation_id == record_id)
    )
    review = review_result.scalar_one_or_none()
    
    return ResponseBase(
        success=True,
        message="ดึงข้อมูลการตรวจสอบสำเร็จ",
        data=ReviewRecordResponse(
            generation_id=record.id,
            prompt=record.prompt,
            responses=record.responses,
            status=review.status if review else "pending",
            reviewed_at=review.reviewed_at if review else None,
            reviewed_by=review.reviewed_by if review else None,
            notes=review.notes if review else None,
            selected_response=review.selected_response if review else None,
            created_at=record.created_at
        )
    )


@router.patch("/{record_id}", response_model=ResponseBase[ReviewRecordResponse])
async def update_review(
    record_id: UUID,
    review_data: ReviewUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    อัปเดตสถานะการตรวจสอบ (Update review status)
    
    - **action**: การกระทำ (approve, reject, flag)
    - **notes**: บันทึกเพิ่มเติม
    - **selected_response**: เลือกคำตอบที่ดีที่สุด (optional)
    
    ตรวจสอบสิทธิ์การเข้าถึงก่อนอัปเดต
    """
    # ค้นหา generation record
    result = await db.execute(
        select(GenerationRecord).where(
            (GenerationRecord.id == record_id) & 
            (GenerationRecord.user_id == current_user.id)
        )
    )
    record = result.scalar_one_or_none()
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ไม่พบ Generation Record หรือคุณไม่มีสิทธิ์เข้าถึง"
        )
    
    # ตรวจสอบว่า record สำเร็จหรือไม่
    if record.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ไม่สามารถตรวจสอบ Record ที่ยังไม่สำเร็จได้"
        )
    
    # ค้นหาหรือสร้าง ReviewRecord
    review_result = await db.execute(
        select(ReviewRecord).where(ReviewRecord.generation_id == record_id)
    )
    review = review_result.scalar_one_or_none()
    
    if not review:
        review = ReviewRecord(
            generation_id=record_id,
            user_id=current_user.id
        )
        db.add(review)
    
    # อัปเดตสถานะตาม action
    if review_data.action == ReviewAction.APPROVE:
        review.status = "approved"
    elif review_data.action == ReviewAction.REJECT:
        review.status = "rejected"
    elif review_data.action == ReviewAction.FLAG:
        review.status = "flagged"
    
    # อัปเดตข้อมูลอื่นๆ
    if review_data.notes is not None:
        review.notes = review_data.notes
    
    if review_data.selected_response is not None:
        review.selected_response = review_data.selected_response
    
    review.reviewed_at = datetime.utcnow()
    review.reviewed_by = current_user.id
    
    await db.commit()
    await db.refresh(review)
    
    return ResponseBase(
        success=True,
        message="อัปเดตการตรวจสอบสำเร็จ",
        data=ReviewRecordResponse(
            generation_id=record.id,
            prompt=record.prompt,
            responses=record.responses,
            status=review.status,
            reviewed_at=review.reviewed_at,
            reviewed_by=review.reviewed_by,
            notes=review.notes,
            selected_response=review.selected_response,
            created_at=record.created_at
        )
    )


@router.get("/stats/overview", response_model=ResponseBase[ReviewStats])
async def get_review_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงสถิติการตรวจสอบ (Get review statistics)
    
    - จำนวนที่รอตรวจสอบ
    - จำนวนที่อนุมัติ/ปฏิเสธ
    - อัตราการอนุมัติ
    """
    # นับจำนวน generation records ที่สำเร็จ
    result = await db.execute(
        select(func.count()).where(
            (GenerationRecord.user_id == current_user.id) &
            (GenerationRecord.status == "completed")
        )
    )
    total_completed = result.scalar() or 0
    
    # นับจำนวนที่ตรวจสอบแล้ว
    result = await db.execute(
        select(
            ReviewRecord.status,
            func.count()
        ).where(
            ReviewRecord.user_id == current_user.id
        ).group_by(ReviewRecord.status)
    )
    review_counts = {status: count for status, count in result.all()}
    
    approved = review_counts.get("approved", 0)
    rejected = review_counts.get("rejected", 0)
    flagged = review_counts.get("flagged", 0)
    reviewed = approved + rejected + flagged
    pending = total_completed - reviewed
    
    approval_rate = (approved / reviewed * 100) if reviewed > 0 else 0
    
    return ResponseBase(
        success=True,
        message="ดึงสถิติการตรวจสอบสำเร็จ",
        data=ReviewStats(
            total_completed=total_completed,
            pending=pending,
            approved=approved,
            rejected=rejected,
            flagged=flagged,
            approval_rate=round(approval_rate, 2),
            reviewed_count=reviewed
        )
    )


@router.post("/{record_id}/approve", response_model=ResponseBase[ReviewRecordResponse])
async def quick_approve(
    record_id: UUID,
    notes: Optional[str] = None,
    selected_response: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    อนุมัติรายการอย่างรวดเร็ว (Quick approve)
    
    - อนุมัติโดยไม่ต้องส่ง action
    - รองรับบันทึกและเลือกคำตอบ
    """
    review_data = ReviewUpdateRequest(
        action=ReviewAction.APPROVE,
        notes=notes,
        selected_response=selected_response
    )
    
    # เรียกใช้ update_review โดยตรง
    result = await update_review(record_id, review_data, db, current_user)
    return result


@router.post("/{record_id}/reject", response_model=ResponseBase[ReviewRecordResponse])
async def quick_reject(
    record_id: UUID,
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ปฏิเสธรายการอย่างรวดเร็ว (Quick reject)
    
    - ปฏิเสธโดยไม่ต้องส่ง action
    - ควรระบุเหตุผลใน notes
    """
    review_data = ReviewUpdateRequest(
        action=ReviewAction.REJECT,
        notes=notes
    )
    
    result = await update_review(record_id, review_data, db, current_user)
    return result
