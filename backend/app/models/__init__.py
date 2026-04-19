"""
SynthAI Pro - SQLAlchemy 2.0 Models
Export all models for the application.
"""

from app.models.user import User, UserRole, UserUsage, AppRole
from app.models.dataset import Dataset, GeneratedRecord, GenerationJob, DatasetStatus, GenerationQuality, ReviewStatus
from app.models.generation import Generation, GenerationStatus, GenerationType
from app.models.document import Document, DocumentStatus, DocumentType
from app.models.template import Template
from app.models.knowledge import KnowledgeSource, KnowledgeChunk
from app.models.edit_history import EditHistory
from app.models.workspace import (
    Workspace, WorkspaceMember, WorkspaceRole,
    Webhook, WebhookDelivery,
    ApiKey,
    QualityReport,
    DataTemplate, TemplateVisibility, TemplateCategory,
)
from app.models.notification import Notification, NotificationType, NotificationSeverity

__all__ = [
    # User models
    "User",
    "UserRole",
    "UserUsage",
    "AppRole",
    # Dataset models
    "Dataset",
    "GeneratedRecord",
    "GenerationJob",
    "DatasetStatus",
    "GenerationQuality",
    "ReviewStatus",
    # Template model
    "Template",
    # Knowledge models
    "KnowledgeSource",
    "KnowledgeChunk",
    # Generation model
    "Generation",
    "GenerationStatus",
    "GenerationType",
    # Document model
    "Document",
    "DocumentStatus",
    "DocumentType",
    # Edit history model
    "EditHistory",
    # Workspace & Collaboration models
    "Workspace",
    "WorkspaceMember",
    "WorkspaceRole",
    # Integration models
    "Webhook",
    "WebhookDelivery",
    "ApiKey",
    # Analytics & Quality models
    "QualityReport",
    # Template models
    "DataTemplate",
    "TemplateVisibility",
    "TemplateCategory",
    # Notification models
    "Notification",
    "NotificationType",
    "NotificationSeverity",
]
