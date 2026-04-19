"""
SynthAI Pro - Background Generation Tasks

Celery tasks for AI content generation with retry logic,
progress tracking, and batch processing support.
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError, SoftTimeLimitExceeded

from app.tasks.celery_app import celery_app, QUEUE_GENERATION
from app.core.config import settings
from app.models.generation import GenerationStatus, GenerationType

# Configure logging
logger = logging.getLogger(__name__)


# ==================== Helper Functions ====================

def get_db_session():
    """Get database session for task execution."""
    from app.db.session import SessionLocal
    return SessionLocal()


def get_async_db_session():
    """Get async database session for task execution."""
    from app.db.session import AsyncSessionLocal
    return AsyncSessionLocal()


async def update_generation_status(
    generation_id: str,
    status: GenerationStatus,
    result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
    progress: Optional[int] = None
):
    """Update generation status in database."""
    from sqlalchemy import select
    from app.models.generation import Generation
    
    async with get_async_db_session() as db:
        stmt = select(Generation).where(Generation.id == generation_id)
        result_query = await db.execute(stmt)
        generation = result_query.scalar_one_or_none()
        
        if generation:
            generation.status = status
            generation.updated_at = datetime.utcnow()
            
            if result:
                generation.result = result
            if error_message:
                generation.error_message = error_message
            if progress is not None:
                generation.progress = progress
            
            await db.commit()


# ==================== Generation Tasks ====================

@shared_task(
    bind=True,
    queue=QUEUE_GENERATION,
    max_retries=3,
    default_retry_delay=60,
    time_limit=1800,  # 30 minutes
    soft_time_limit=1500,  # 25 minutes
)
def generate_content_task(
    self,
    generation_id: str,
    prompt: str,
    generation_type: str,
    model_config: Dict[str, Any],
    user_id: str,
    system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> Dict[str, Any]:
    """
    Background task for AI content generation.
    
    Args:
        self: Celery task instance
        generation_id: Unique generation request ID
        prompt: User prompt for generation
        generation_type: Type of generation (text, code, image, etc.)
        model_config: Model configuration parameters
        user_id: User ID requesting generation
        system_prompt: Optional system prompt
        temperature: Generation temperature
        max_tokens: Maximum tokens to generate
        
    Returns:
        dict: Generation result with content and metadata
    """
    logger.info(f"Starting generation task {generation_id} for user {user_id}")
    
    # Update status to processing
    try:
        asyncio.run(update_generation_status(
            generation_id=generation_id,
            status=GenerationStatus.PROCESSING,
            progress=10
        ))
    except Exception as e:
        logger.warning(f"Failed to update initial status: {e}")
    
    try:
        # Simulate progress updates (replace with actual generation logic)
        self.update_state(
            state="PROGRESS",
            meta={"progress": 20, "message": "Initializing model..."}
        )
        
        # TODO: Replace with actual AI model integration
        # Example integration with OpenAI or other providers:
        # result = await call_ai_model(
        #     prompt=prompt,
        #     system_prompt=system_prompt,
        #     temperature=temperature,
        #     max_tokens=max_tokens,
        #     **model_config
        # )
        
        # Simulated generation (replace with actual implementation)
        import time
        time.sleep(2)  # Simulate processing time
        
        self.update_state(
            state="PROGRESS",
            meta={"progress": 50, "message": "Generating content..."}
        )
        
        # Generate mock result
        generated_content = f"Generated content for: {prompt[:50]}..."
        
        self.update_state(
            state="PROGRESS",
            meta={"progress": 80, "message": "Finalizing output..."}
        )
        
        result = {
            "generation_id": generation_id,
            "content": generated_content,
            "model_used": model_config.get("model", "default"),
            "tokens_used": len(prompt.split()) + len(generated_content.split()),
            "generation_type": generation_type,
            "temperature": temperature,
            "created_at": datetime.utcnow().isoformat(),
            "processing_time": 2.0,  # Actual processing time
        }
        
        # Update status to completed
        try:
            asyncio.run(update_generation_status(
                generation_id=generation_id,
                status=GenerationStatus.COMPLETED,
                result=result,
                progress=100
            ))
        except Exception as e:
            logger.warning(f"Failed to update completion status: {e}")
        
        logger.info(f"Generation task {generation_id} completed successfully")
        return result
        
    except SoftTimeLimitExceeded:
        error_msg = "Generation task exceeded time limit"
        logger.error(f"{error_msg} for {generation_id}")
        
        try:
            asyncio.run(update_generation_status(
                generation_id=generation_id,
                status=GenerationStatus.FAILED,
                error_message=error_msg,
                progress=0
            ))
        except Exception as e:
            logger.warning(f"Failed to update failure status: {e}")
        
        raise self.retry(exc=Exception(error_msg), countdown=30)
        
    except Exception as exc:
        logger.exception(f"Generation task {generation_id} failed: {exc}")
        
        # Update status to failed
        try:
            asyncio.run(update_generation_status(
                generation_id=generation_id,
                status=GenerationStatus.FAILED,
                error_message=str(exc),
                progress=0
            ))
        except Exception as e:
            logger.warning(f"Failed to update failure status: {e}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying generation task {generation_id} (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))
        else:
            logger.error(f"Max retries exceeded for generation task {generation_id}")
            raise MaxRetriesExceededError(f"Failed after {self.max_retries} retries")


@shared_task(
    bind=True,
    queue=QUEUE_GENERATION,
    max_retries=2,
    default_retry_delay=30,
    time_limit=3600,  # 1 hour for batch processing
    soft_time_limit=3300,
)
def batch_generate_task(
    self,
    batch_id: str,
    prompts: List[str],
    generation_type: str,
    model_config: Dict[str, Any],
    user_id: str,
    system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> Dict[str, Any]:
    """
    Background task for batch content generation.
    
    Args:
        self: Celery task instance
        batch_id: Unique batch request ID
        prompts: List of prompts to generate content for
        generation_type: Type of generation
        model_config: Model configuration
        user_id: User ID requesting generation
        system_prompt: Optional system prompt
        temperature: Generation temperature
        max_tokens: Maximum tokens per generation
        
    Returns:
        dict: Batch generation results
    """
    logger.info(f"Starting batch generation {batch_id} with {len(prompts)} prompts")
    
    results = []
    errors = []
    total_prompts = len(prompts)
    
    for idx, prompt in enumerate(prompts):
        try:
            # Update progress
            progress = int((idx / total_prompts) * 100)
            self.update_state(
                state="PROGRESS",
                meta={
                    "current": idx + 1,
                    "total": total_prompts,
                    "progress": progress,
                    "message": f"Processing prompt {idx + 1}/{total_prompts}"
                }
            )
            
            # Generate content for each prompt
            generation_id = f"{batch_id}_{idx}"
            
            # Call individual generation (or use subtask)
            # For batch, we process sequentially to avoid rate limits
            result = generate_content_task.run(
                generation_id=generation_id,
                prompt=prompt,
                generation_type=generation_type,
                model_config=model_config,
                user_id=user_id,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            
            results.append({
                "index": idx,
                "prompt": prompt,
                "result": result,
                "status": "success"
            })
            
        except Exception as exc:
            logger.error(f"Batch item {idx} failed: {exc}")
            errors.append({
                "index": idx,
                "prompt": prompt,
                "error": str(exc),
                "status": "failed"
            })
    
    # Compile batch results
    batch_result = {
        "batch_id": batch_id,
        "total_prompts": total_prompts,
        "successful": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors,
        "completed_at": datetime.utcnow().isoformat(),
    }
    
    logger.info(f"Batch generation {batch_id} completed: {len(results)} successful, {len(errors)} failed")
    return batch_result


@shared_task(
    queue=QUEUE_GENERATION,
    time_limit=300,
    soft_time_limit=240,
)
def cleanup_old_generations(days: int = 30) -> Dict[str, int]:
    """
    Cleanup old generation records from database.
    
    Args:
        days: Number of days to keep records
        
    Returns:
        dict: Cleanup statistics
    """
    from datetime import timedelta
    from sqlalchemy import select, delete
    from app.models.generation import Generation
    
    logger.info(f"Starting cleanup of generations older than {days} days")
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    try:
        db = get_db_session()
        
        # Count records to delete
        count_stmt = select(Generation).where(Generation.created_at < cutoff_date)
        old_records = db.execute(count_stmt).scalars().all()
        count = len(old_records)
        
        # Delete old records
        delete_stmt = delete(Generation).where(Generation.created_at < cutoff_date)
        db.execute(delete_stmt)
        db.commit()
        
        logger.info(f"Cleaned up {count} old generation records")
        return {"deleted": count, "cutoff_date": cutoff_date.isoformat()}
        
    except Exception as exc:
        logger.exception(f"Cleanup failed: {exc}")
        db.rollback()
        raise
    finally:
        db.close()


# ==================== Scheduled Tasks ====================

@celery_app.task(queue=QUEUE_GENERATION)
def health_check_generation() -> Dict[str, Any]:
    """
    Health check task for generation queue.
    
    Returns:
        dict: Health status
    """
    return {
        "status": "healthy",
        "queue": QUEUE_GENERATION,
        "timestamp": datetime.utcnow().isoformat(),
    }
