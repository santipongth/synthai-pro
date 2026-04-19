"""
SynthAI Pro - Celery Application Configuration

Production-ready Celery configuration with Redis broker and backend.
Supports async tasks, proper retry logic, and monitoring.
"""

import os
import logging
from celery import Celery
from celery.signals import task_failure, task_success, task_retry
from kombu import Queue, Exchange

# Configure logging
logger = logging.getLogger(__name__)

# Environment configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
REDIS_BACKEND_URL = os.getenv("REDIS_BACKEND_URL", "redis://localhost:6379/1")
CELERY_LOG_LEVEL = os.getenv("CELERY_LOG_LEVEL", "INFO")

# Queue names
QUEUE_DEFAULT = "default"
QUEUE_GENERATION = "generation"
QUEUE_DOCUMENTS = "documents"
QUEUE_PRIORITY = "priority"

# Create Celery application
celery_app = Celery(
    "synthai_pro",
    broker=REDIS_URL,
    backend=REDIS_BACKEND_URL,
    include=[
        "app.tasks.generate_task",
        "app.tasks.process_document",
        "app.tasks.webhook_task",
        "app.tasks.dedup_task",
        "app.tasks.augmentation_task",
        "app.tasks.scheduled_generation_task",
        "app.tasks.bias_task",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Timezone settings
    timezone="UTC",
    enable_utc=True,
    
    # Task tracking
    task_track_started=True,
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3300,  # 55 minutes soft limit
    
    # Result backend settings
    result_backend=REDIS_BACKEND_URL,
    result_expires=86400,  # Results expire after 24 hours
    result_extended=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # Retry settings
    task_default_retry_delay=60,  # 1 minute
    task_max_retries=3,
    
    # Broker settings
    broker_connection_retry_on_startup=True,
    broker_connection_retry=True,
    broker_connection_max_retries=10,
    broker_pool_limit=10,
    
    # Queue configuration
    task_default_queue=QUEUE_DEFAULT,
    task_default_exchange=QUEUE_DEFAULT,
    task_default_routing_key=QUEUE_DEFAULT,
    
    # Define queues
    task_queues=(
        Queue(QUEUE_DEFAULT, Exchange(QUEUE_DEFAULT), routing_key=QUEUE_DEFAULT),
        Queue(QUEUE_GENERATION, Exchange(QUEUE_GENERATION), routing_key=QUEUE_GENERATION),
        Queue(QUEUE_DOCUMENTS, Exchange(QUEUE_DOCUMENTS), routing_key=QUEUE_DOCUMENTS),
        Queue(QUEUE_PRIORITY, Exchange(QUEUE_PRIORITY), routing_key=QUEUE_PRIORITY),
    ),
    
    # Routing configuration
    task_routes={
        "app.tasks.generate_task.*": {"queue": QUEUE_GENERATION},
        "app.tasks.process_document.*": {"queue": QUEUE_DOCUMENTS},
        "app.tasks.webhook_task.*": {"queue": QUEUE_DEFAULT},
        "app.tasks.dedup_task.*": {"queue": QUEUE_DEFAULT},
        "app.tasks.augmentation_task.*": {"queue": QUEUE_GENERATION},
        "app.tasks.scheduled_generation_task.*": {"queue": QUEUE_GENERATION},
        "app.tasks.bias_task.*": {"queue": QUEUE_DEFAULT},
    },
    
    # Rate limiting
    task_annotations={
        "app.tasks.generate_task.generate_content_task": {
            "rate_limit": "10/m",
        },
        "app.tasks.generate_task.batch_generate_task": {
            "rate_limit": "5/m",
        },
    },
)


# ==================== Event Handlers ====================

@task_success.connect
def handle_task_success(sender=None, result=None, task_id=None, **kwargs):
    """Handle successful task completion."""
    logger.info(f"Task {sender.name}[{task_id}] completed successfully")


@task_failure.connect
def handle_task_failure(sender=None, task_id=None, exception=None, 
                         args=None, kwargs=None, traceback=None, **extras):
    """Handle task failure and log error details."""
    logger.error(
        f"Task {sender.name}[{task_id}] failed: {exception}",
        extra={
            "task_id": task_id,
            "task_args": args,
            "task_kwargs": kwargs,
            "traceback": traceback,
        }
    )


@task_retry.connect
def handle_task_retry(sender=None, request=None, reason=None, **kwargs):
    """Handle task retry events."""
    logger.warning(
        f"Task {sender.name}[{request.id}] retrying: {reason}",
        extra={
            "task_id": request.id,
            "retries": request.retries,
            "reason": str(reason),
        }
    )


# ==================== Health Check ====================

def check_celery_health() -> dict:
    """
    Check Celery and broker health status.
    
    Returns:
        dict: Health status information
    """
    try:
        # Check broker connection
        with celery_app.connection() as conn:
            conn.ensure_connection(max_retries=1)
            broker_status = "connected"
    except Exception as e:
        broker_status = f"disconnected: {str(e)}"
    
    # Check backend connection
    try:
        celery_app.backend.ensure_connection(max_retries=1)
        backend_status = "connected"
    except Exception as e:
        backend_status = f"disconnected: {str(e)}"
    
    return {
        "status": "healthy" if broker_status == "connected" and backend_status == "connected" else "unhealthy",
        "broker": broker_status,
        "backend": backend_status,
        "queues": [QUEUE_DEFAULT, QUEUE_GENERATION, QUEUE_DOCUMENTS, QUEUE_PRIORITY],
    }


# ==================== Task Utilities ====================

def get_task_info(task_id: str) -> dict:
    """
    Get information about a task by its ID.
    
    Args:
        task_id: The Celery task ID
        
    Returns:
        dict: Task status and result information
    """
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
        "date_done": result.date_done if result.ready() else None,
    }


def revoke_task(task_id: str, terminate: bool = False) -> bool:
    """
    Revoke a running or pending task.
    
    Args:
        task_id: The Celery task ID to revoke
        terminate: Whether to terminate if task is running
        
    Returns:
        bool: True if revocation was successful
    """
    try:
        celery_app.control.revoke(task_id, terminate=terminate)
        return True
    except Exception as e:
        logger.error(f"Failed to revoke task {task_id}: {e}")
        return False


def get_queue_stats() -> dict:
    """
    Get statistics for all configured queues.
    
    Returns:
        dict: Queue statistics
    """
    try:
        inspect = celery_app.control.inspect()
        active = inspect.active() or {}
        scheduled = inspect.scheduled() or {}
        reserved = inspect.reserved() or {}
        
        return {
            "active_tasks": sum(len(tasks) for tasks in active.values()),
            "scheduled_tasks": sum(len(tasks) for tasks in scheduled.values()),
            "reserved_tasks": sum(len(tasks) for tasks in reserved.values()),
            "workers": list(active.keys()) if active else [],
        }
    except Exception as e:
        logger.error(f"Failed to get queue stats: {e}")
        return {"error": str(e)}


# Auto-discover tasks
celery_app.autodiscover_tasks()
