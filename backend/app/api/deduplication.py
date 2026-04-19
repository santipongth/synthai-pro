"""
Deduplication API — find and remove near-duplicate records in a dataset.
"""
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.common import ResponseBase

router = APIRouter(tags=["deduplication"])


async def _verify_dataset_ownership(dataset_id: UUID, user: User, db: AsyncSession) -> Dataset:
    result = await db.execute(
        select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.owner_id == user.id,
            Dataset.deleted_at.is_(None),
        )
    )
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="ไม่พบ Dataset")
    return ds


@router.post("/datasets/{dataset_id}/deduplicate")
async def trigger_deduplication(
    dataset_id: UUID,
    threshold: float = Query(default=0.92, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Enqueue a background deduplication task for a dataset."""
    await _verify_dataset_ownership(dataset_id, current_user, db)

    from app.tasks.dedup_task import deduplicate_dataset_task
    task = deduplicate_dataset_task.delay(str(dataset_id), threshold)

    return ResponseBase(
        success=True,
        message="เริ่มงาน deduplication สำเร็จ",
        data={"task_id": task.id, "dataset_id": str(dataset_id), "threshold": threshold},
    )


@router.get("/datasets/{dataset_id}/dedup-report")
async def get_dedup_report(
    dataset_id: UUID,
    threshold: float = Query(default=0.92, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Synchronously compute and return a deduplication report (no DB changes)."""
    await _verify_dataset_ownership(dataset_id, current_user, db)

    from app.services.deduplication_service import DeduplicationService
    svc = DeduplicationService()
    report = await svc.find_duplicates(db, dataset_id, threshold)

    return ResponseBase(success=True, message="รายงาน dedup", data=report)


@router.delete("/datasets/{dataset_id}/duplicates")
async def remove_duplicates(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Soft-delete all records currently flagged as duplicates in a dataset."""
    await _verify_dataset_ownership(dataset_id, current_user, db)

    from app.services.deduplication_service import DeduplicationService
    svc = DeduplicationService()
    removed = await svc.remove_duplicates(db, dataset_id)

    return ResponseBase(
        success=True,
        message=f"ลบ duplicate {removed} records สำเร็จ",
        data={"removed_count": removed, "dataset_id": str(dataset_id)},
    )
