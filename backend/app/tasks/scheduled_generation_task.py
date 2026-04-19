"""Celery task: execute a scheduled generation job."""
import asyncio
import logging
from datetime import datetime
from uuid import UUID

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, queue="generation", name="app.tasks.scheduled_generation_task.run_scheduled_job")
def run_scheduled_job(self, scheduled_job_id: str):
    """Execute one run of a ScheduledJob: generate records and optionally auto-approve."""
    async def _run():
        from sqlalchemy import select
        from app.database import AsyncSessionLocal
        from app.models.scheduled_job import ScheduledJob
        from app.models.dataset import Dataset, GeneratedRecord, ReviewStatus
        from app.services.llm_council import LLMCouncilService

        async with AsyncSessionLocal() as db:
            res = await db.execute(select(ScheduledJob).where(ScheduledJob.id == UUID(scheduled_job_id)))
            job = res.scalar_one_or_none()
            if not job or not job.is_active:
                return {"skipped": True, "reason": "job inactive or not found"}

            ds_res = await db.execute(select(Dataset).where(Dataset.id == job.dataset_id))
            dataset = ds_res.scalar_one_or_none()
            if not dataset:
                return {"error": "Dataset not found"}

            prompt = job.prompt_template or (
                f"Generate {job.record_count} high-quality synthetic training records "
                f"for the dataset '{dataset.name}'."
            )

            svc = LLMCouncilService()
            try:
                result_text = await svc.generate(
                    prompt=prompt,
                    system_prompt="You are a synthetic data generation assistant. Produce diverse, accurate training data.",
                    max_tokens=4096,
                    temperature=0.8,
                    user_id=str(job.owner_id),
                    dataset_id=str(job.dataset_id),
                )
                quality = 0.75
                status = (
                    ReviewStatus.APPROVED
                    if job.auto_approve_threshold and quality >= job.auto_approve_threshold
                    else ReviewStatus.PENDING
                )
                record = GeneratedRecord(
                    dataset_id=job.dataset_id,
                    data={"generated": result_text},
                    raw_output=result_text,
                    quality_score=quality,
                    review_status=status,
                    version=1,
                )
                db.add(record)
            except Exception as exc:
                logger.error(f"Scheduled job generation error: {exc}")

            job.last_run_at = datetime.utcnow()
            await db.commit()
            return {"job_id": scheduled_job_id, "last_run_at": str(job.last_run_at)}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Scheduled job task failed: {exc}")
        raise self.retry(exc=exc, countdown=300)
