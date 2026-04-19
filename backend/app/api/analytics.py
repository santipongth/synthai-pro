"""
Analytics API Routes

Real-time analytics powered by DB queries across datasets, generation records,
and review records.
"""

from typing import Any, List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, text

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.dataset import Dataset, GeneratedRecord, ReviewStatus
from app.models.generation import GenerationRecord
from app.core.cache import cache_get, cache_set

router = APIRouter()


@router.get("/overview")
async def get_analytics_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Return high-level analytics: datasets, records, quality, generation counts."""

    # Check cache first (keyed per-user, per-hour)
    cache_key = f"analytics:overview:{current_user.id}:{datetime.utcnow().strftime('%Y-%m-%d-%H')}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    # Total datasets owned
    ds_result = await db.execute(
        select(func.count()).where(Dataset.owner_id == current_user.id)
    )
    total_datasets = ds_result.scalar() or 0

    # Total generated records across user's datasets
    rec_result = await db.execute(
        select(func.count(GeneratedRecord.id)).join(
            Dataset, GeneratedRecord.dataset_id == Dataset.id
        ).where(Dataset.owner_id == current_user.id)
    )
    total_records = rec_result.scalar() or 0

    # Approved records
    approved_result = await db.execute(
        select(func.count(GeneratedRecord.id)).join(
            Dataset, GeneratedRecord.dataset_id == Dataset.id
        ).where(
            (Dataset.owner_id == current_user.id) &
            (GeneratedRecord.review_status == ReviewStatus.APPROVED)
        )
    )
    total_approved = approved_result.scalar() or 0

    # Pending records
    pending_result = await db.execute(
        select(func.count(GeneratedRecord.id)).join(
            Dataset, GeneratedRecord.dataset_id == Dataset.id
        ).where(
            (Dataset.owner_id == current_user.id) &
            (GeneratedRecord.review_status == ReviewStatus.PENDING)
        )
    )
    total_pending = pending_result.scalar() or 0

    # Average quality score
    avg_quality_result = await db.execute(
        select(func.avg(GeneratedRecord.quality_score)).join(
            Dataset, GeneratedRecord.dataset_id == Dataset.id
        ).where(
            (Dataset.owner_id == current_user.id) &
            (GeneratedRecord.quality_score.isnot(None))
        )
    )
    avg_quality = avg_quality_result.scalar() or 0.0

    # Total generation API calls (from GenerationRecord)
    gen_result = await db.execute(
        select(func.count()).where(GenerationRecord.user_id == current_user.id)
    )
    total_generations = gen_result.scalar() or 0

    # Successful generations
    gen_success_result = await db.execute(
        select(func.count()).where(
            (GenerationRecord.user_id == current_user.id) &
            (GenerationRecord.status == "completed")
        )
    )
    successful_generations = gen_success_result.scalar() or 0

    success_rate = (
        (successful_generations / total_generations * 100) if total_generations > 0 else 0.0
    )

    result_data = {
        "total_datasets": total_datasets,
        "total_records": total_records,
        "total_approved": total_approved,
        "total_pending": total_pending,
        "approval_rate": round((total_approved / total_records * 100) if total_records > 0 else 0, 1),
        "avg_quality_score": round(float(avg_quality) * 100, 1),
        "total_generations": total_generations,
        "successful_generations": successful_generations,
        "success_rate": round(success_rate, 1),
    }

    # Cache result for 5 minutes
    await cache_set(cache_key, result_data, ttl=300)

    return result_data


@router.get("/generation-history")
async def get_generation_history(
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Return daily generation counts for the last N days."""

    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            func.date_trunc("day", GenerationRecord.created_at).label("day"),
            func.count().label("total"),
            func.sum(
                case((GenerationRecord.status == "completed", 1), else_=0)
            ).label("successful"),
            func.sum(
                case((GenerationRecord.status == "failed", 1), else_=0)
            ).label("failed"),
        ).where(
            (GenerationRecord.user_id == current_user.id) &
            (GenerationRecord.created_at >= since)
        ).group_by("day").order_by("day")
    )
    rows = result.fetchall()

    return {
        "days": days,
        "data": [
            {
                "date": str(row.day)[:10],
                "total": row.total,
                "successful": int(row.successful or 0),
                "failed": int(row.failed or 0),
            }
            for row in rows
        ],
    }


@router.get("/quality-distribution")
async def get_quality_distribution(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Return distribution of quality scores across the user's generated records."""

    result = await db.execute(
        select(
            case(
                (GeneratedRecord.quality_score >= 0.9, "Excellent (90-100%)"),
                (GeneratedRecord.quality_score >= 0.75, "Good (75-89%)"),
                (GeneratedRecord.quality_score >= 0.6, "Acceptable (60-74%)"),
                (GeneratedRecord.quality_score >= 0.4, "Poor (40-59%)"),
                else_="Rejected (<40%)"
            ).label("bucket"),
            func.count().label("count"),
        ).join(
            Dataset, GeneratedRecord.dataset_id == Dataset.id
        ).where(
            (Dataset.owner_id == current_user.id) &
            (GeneratedRecord.quality_score.isnot(None))
        ).group_by("bucket")
    )
    rows = result.fetchall()

    return {
        "distribution": [
            {"label": row.bucket, "count": row.count}
            for row in rows
        ]
    }


@router.get("/review-stats")
async def get_review_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Return review stats: pending, approved, rejected counts per dataset."""

    result = await db.execute(
        select(
            Dataset.name.label("dataset_name"),
            func.count(GeneratedRecord.id).label("total"),
            func.sum(
                case((GeneratedRecord.review_status == ReviewStatus.PENDING, 1), else_=0)
            ).label("pending"),
            func.sum(
                case((GeneratedRecord.review_status == ReviewStatus.APPROVED, 1), else_=0)
            ).label("approved"),
            func.sum(
                case((GeneratedRecord.review_status == ReviewStatus.REJECTED, 1), else_=0)
            ).label("rejected"),
        ).join(
            GeneratedRecord, Dataset.id == GeneratedRecord.dataset_id
        ).where(Dataset.owner_id == current_user.id).group_by(Dataset.id, Dataset.name).limit(10)
    )
    rows = result.fetchall()

    return {
        "by_dataset": [
            {
                "dataset": row.dataset_name,
                "total": row.total,
                "pending": int(row.pending or 0),
                "approved": int(row.approved or 0),
                "rejected": int(row.rejected or 0),
            }
            for row in rows
        ]
    }
