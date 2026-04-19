"""
Notification model — in-app inbox for long-running events.

Backs the bell icon in the Header. Events typically come from background
tasks (generation done, augmentation finished, webhook delivery failed,
review queue waiting, etc.) so the user can navigate away and still see
what happened.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class NotificationType(str, PyEnum):
    GENERATION_COMPLETED = "generation_completed"
    GENERATION_FAILED    = "generation_failed"
    REVIEW_NEEDED        = "review_needed"
    DEDUP_COMPLETED      = "dedup_completed"
    AUGMENTATION_COMPLETED = "augmentation_completed"
    BIAS_REPORT_READY    = "bias_report_ready"
    WEBHOOK_FAILED       = "webhook_failed"
    DATASET_IMPORTED     = "dataset_imported"
    DATASET_EXPORTED     = "dataset_exported"
    SYSTEM               = "system"


class NotificationSeverity(str, PyEnum):
    INFO    = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR   = "error"


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notification_type_enum"),
        nullable=False,
        index=True,
    )
    severity: Mapped[NotificationSeverity] = mapped_column(
        Enum(NotificationSeverity, name="notification_severity_enum"),
        default=NotificationSeverity.INFO,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    link_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="Arbitrary structured context (dataset_id, job_id, counts, etc.)",
    )

    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return (f"<Notification(id={self.id}, user_id={self.user_id}, "
                f"type={self.type}, read={self.read_at is not None})>")
