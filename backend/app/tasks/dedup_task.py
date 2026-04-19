"""Celery task: semantic deduplication of a dataset."""
import asyncio
import logging
from uuid import UUID

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, queue="default", name="app.tasks.dedup_task.deduplicate_dataset_task")
def deduplicate_dataset_task(self, dataset_id: str, threshold: float = 0.92):
    """Find and mark duplicate records in a dataset using cosine similarity."""
    async def _run():
        from app.database import AsyncSessionLocal
        from app.services.deduplication_service import DeduplicationService

        async with AsyncSessionLocal() as db:
            svc = DeduplicationService()
            report = await svc.find_duplicates(db, UUID(dataset_id), threshold)
            if report["pairs"]:
                marked = await svc.mark_duplicates(db, report["pairs"])
                report["marked_as_duplicate"] = marked
            return report

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Dedup task failed for dataset {dataset_id}: {exc}")
        raise self.retry(exc=exc, countdown=60)
