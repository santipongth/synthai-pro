"""
Scheduled Jobs API — CRUD for periodic automated generation jobs.
"""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.scheduled_job import ScheduledJob
from app.models.user import User
from app.schemas.common import ResponseBase

router = APIRouter(tags=["scheduled-jobs"])


def _serialize(job: ScheduledJob) -> dict:
    return {
        "id": str(job.id),
        "owner_id": str(job.owner_id),
        "dataset_id": str(job.dataset_id),
        "template_id": str(job.template_id) if job.template_id else None,
        "name": job.name,
        "cron_expression": job.cron_expression,
        "record_count": job.record_count,
        "auto_approve_threshold": job.auto_approve_threshold,
        "prompt_template": job.prompt_template,
        "is_active": job.is_active,
        "last_run_at": job.last_run_at.isoformat() if job.last_run_at else None,
        "next_run_at": job.next_run_at.isoformat() if job.next_run_at else None,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }


class ScheduledJobCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    dataset_id: UUID
    cron_expression: str = Field(..., description="Cron expression e.g. '0 9 * * 1'")
    record_count: int = Field(default=10, ge=1, le=1000)
    auto_approve_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    template_id: Optional[UUID] = None
    prompt_template: Optional[str] = None


class ScheduledJobUpdate(BaseModel):
    name: Optional[str] = None
    cron_expression: Optional[str] = None
    record_count: Optional[int] = Field(default=None, ge=1, le=1000)
    auto_approve_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    prompt_template: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("")
async def list_scheduled_jobs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    query = select(ScheduledJob).where(ScheduledJob.owner_id == current_user.id)
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    query = query.order_by(desc(ScheduledJob.created_at)).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    jobs = result.scalars().all()

    return ResponseBase(
        success=True,
        message="รายการ scheduled jobs",
        data={
            "items": [_serialize(j) for j in jobs],
            "meta": {"total": total, "page": page, "size": size},
        },
    )


@router.post("", status_code=201)
async def create_scheduled_job(
    body: ScheduledJobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    job = ScheduledJob(
        owner_id=current_user.id,
        dataset_id=body.dataset_id,
        template_id=body.template_id,
        name=body.name,
        cron_expression=body.cron_expression,
        record_count=body.record_count,
        auto_approve_threshold=body.auto_approve_threshold,
        prompt_template=body.prompt_template,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return ResponseBase(success=True, message="สร้าง scheduled job สำเร็จ", data=_serialize(job))


@router.get("/{job_id}")
async def get_scheduled_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    result = await db.execute(
        select(ScheduledJob).where(ScheduledJob.id == job_id, ScheduledJob.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="ไม่พบ Scheduled Job")
    return ResponseBase(success=True, message="ข้อมูล scheduled job", data=_serialize(job))


@router.patch("/{job_id}")
async def update_scheduled_job(
    job_id: UUID,
    body: ScheduledJobUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    result = await db.execute(
        select(ScheduledJob).where(ScheduledJob.id == job_id, ScheduledJob.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="ไม่พบ Scheduled Job")

    updates = body.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(job, field, value)

    await db.commit()
    await db.refresh(job)
    return ResponseBase(success=True, message="อัปเดต scheduled job สำเร็จ", data=_serialize(job))


@router.delete("/{job_id}", status_code=204)
async def delete_scheduled_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    result = await db.execute(
        select(ScheduledJob).where(ScheduledJob.id == job_id, ScheduledJob.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="ไม่พบ Scheduled Job")
    await db.delete(job)
    await db.commit()


@router.post("/{job_id}/run-now")
async def run_job_now(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Immediately enqueue the scheduled job for execution."""
    result = await db.execute(
        select(ScheduledJob).where(ScheduledJob.id == job_id, ScheduledJob.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="ไม่พบ Scheduled Job")

    from app.tasks.scheduled_generation_task import run_scheduled_job
    task = run_scheduled_job.delay(str(job.id))

    return ResponseBase(
        success=True,
        message="เริ่มรัน scheduled job แล้ว",
        data={"task_id": task.id, "job_id": str(job_id)},
    )
