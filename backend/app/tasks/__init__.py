"""
SynthAI Pro - Celery Tasks Package

This module exports the Celery application instance and all background tasks
for the SynthAI Pro FastAPI application.
"""

from app.tasks.celery_app import celery_app
from app.tasks.generate_task import generate_content_task, batch_generate_task
from app.tasks.process_document import (
    process_document_task,
    extract_text_task,
    analyze_document_task,
)

__all__ = [
    # Celery app
    "celery_app",
    # Generation tasks
    "generate_content_task",
    "batch_generate_task",
    # Document processing tasks
    "process_document_task",
    "extract_text_task",
    "analyze_document_task",
]
