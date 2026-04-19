"""Celery task: bias detection analysis for a dataset."""
import asyncio
import logging
from uuid import UUID

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, queue="default", name="app.tasks.bias_task.analyze_dataset_bias")
def analyze_dataset_bias(self, dataset_id: str):
    """Analyze a dataset for gender, sentiment, and toxicity bias."""
    async def _run():
        from sqlalchemy import select
        from app.database import AsyncSessionLocal
        from app.services.bias_detector import BiasDetectorService
        from app.models.workspace import QualityReport

        async with AsyncSessionLocal() as db:
            svc = BiasDetectorService()
            report_data = await svc.analyze_dataset(db, UUID(dataset_id))

            # Store result in QualityReport table
            existing = await db.execute(
                select(QualityReport).where(QualityReport.dataset_id == UUID(dataset_id))
            )
            qr = existing.scalar_one_or_none()
            if qr:
                dims = qr.dimensions or {}
                dims["bias"] = report_data
                qr.dimensions = dims
            else:
                qr = QualityReport(
                    dataset_id=UUID(dataset_id),
                    overall_score=int(report_data.get("overall_fairness_score", 80)),
                    dimensions={"bias": report_data},
                )
                db.add(qr)
            await db.commit()
            return report_data

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Bias task failed for dataset {dataset_id}: {exc}")
        raise self.retry(exc=exc, countdown=60)
