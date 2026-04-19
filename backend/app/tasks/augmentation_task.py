"""Celery task: data augmentation for a dataset."""
import asyncio
import logging
from uuid import UUID

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, queue="generation", time_limit=3600, name="app.tasks.augmentation_task.augment_dataset_task")
def augment_dataset_task(self, dataset_id: str, method: str, factor: int = 2, quality_threshold: float = 0.7):
    """Generate augmented variants of approved records in a dataset."""
    async def _run():
        from app.database import AsyncSessionLocal
        from app.services.augmentation_service import AugmentationService

        async with AsyncSessionLocal() as db:
            svc = AugmentationService()
            count = await svc.augment_dataset(db, UUID(dataset_id), method, factor, quality_threshold)
            return {"augmented_records": count, "dataset_id": dataset_id, "method": method}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Augmentation task failed: {exc}")
        raise self.retry(exc=exc, countdown=60)
