"""
Bias Detection API — analyze datasets for fairness and bias signals.
"""
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.common import ResponseBase

router = APIRouter(tags=["bias"])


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


@router.post("/datasets/{dataset_id}/bias-report")
async def trigger_bias_analysis(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Enqueue a background bias detection task."""
    await _verify_ownership(dataset_id, current_user, db)

    from app.tasks.bias_task import analyze_dataset_bias
    task = analyze_dataset_bias.delay(str(dataset_id))

    return ResponseBase(
        success=True,
        message="เริ่มวิเคราะห์ bias สำเร็จ",
        data={"task_id": task.id, "dataset_id": str(dataset_id)},
    )


@router.get("/datasets/{dataset_id}/bias-report")
async def get_bias_report(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get the latest bias report (from QualityReport.dimensions) or compute one synchronously."""
    await _verify_ownership(dataset_id, current_user, db)

    from app.models.workspace import QualityReport

    result = await db.execute(
        select(QualityReport).where(QualityReport.dataset_id == dataset_id)
    )
    qr = result.scalar_one_or_none()

    if qr and qr.dimensions and "bias" in qr.dimensions:
        return ResponseBase(success=True, message="รายงาน bias", data=qr.dimensions["bias"])

    # Compute synchronously if no cached report
    from app.services.bias_detector import BiasDetectorService
    svc = BiasDetectorService()
    report = await svc.analyze_dataset(db, dataset_id)
    return ResponseBase(success=True, message="รายงาน bias (คำนวณใหม่)", data=report)
