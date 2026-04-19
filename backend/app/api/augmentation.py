"""
Augmentation API — generate paraphrased / formality-shifted / back-translated record variants.
"""
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.common import ResponseBase
from app.tasks.celery_app import get_task_info

router = APIRouter(tags=["augmentation"])

VALID_METHODS = ["paraphrase", "formality_formal", "formality_informal", "backtranslation"]


class AugmentBody(BaseModel):
    method: str = Field(default="paraphrase", description="paraphrase | formality_formal | formality_informal | backtranslation")
    factor: int = Field(default=2, ge=2, le=10, description="Total copies per record (including original)")
    quality_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


async def _verify_ownership(dataset_id: UUID, user: User, db: AsyncSession) -> Dataset:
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


@router.post("/datasets/{dataset_id}/augment")
async def trigger_augmentation(
    dataset_id: UUID,
    body: AugmentBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Enqueue a background augmentation task."""
    if body.method not in VALID_METHODS:
        raise HTTPException(status_code=400, detail=f"method ต้องเป็นหนึ่งใน {VALID_METHODS}")
    await _verify_ownership(dataset_id, current_user, db)

    from app.tasks.augmentation_task import augment_dataset_task
    task = augment_dataset_task.delay(str(dataset_id), body.method, body.factor, body.quality_threshold)

    return ResponseBase(
        success=True,
        message="เริ่มงาน augmentation สำเร็จ",
        data={"task_id": task.id, "dataset_id": str(dataset_id), "method": body.method},
    )


@router.get("/datasets/{dataset_id}/augment-status/{task_id}")
async def get_augmentation_status(
    dataset_id: UUID,
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Check the status of an augmentation Celery task."""
    await _verify_ownership(dataset_id, current_user, db)
    info = get_task_info(task_id)
    return ResponseBase(success=True, message="สถานะ task", data=info)
