"""
Notification Service.

Thin helper for emitting in-app notifications from anywhere in the codebase
(API routes, Celery tasks, webhook handlers, etc.). Always non-blocking from
the caller's perspective — failures are logged but never propagate.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import (
    Notification,
    NotificationSeverity,
    NotificationType,
)

logger = logging.getLogger(__name__)


async def emit_notification(
    db: AsyncSession,
    user_id: UUID,
    type: NotificationType,
    title: str,
    message: Optional[str] = None,
    severity: NotificationSeverity = NotificationSeverity.INFO,
    link_url: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> Optional[Notification]:
    """
    Persist a notification for a single user.

    Returns the Notification on success, None on failure (errors are swallowed
    so callers in critical paths — generation, exports — never break because
    the inbox write failed).
    """
    try:
        n = Notification(
            user_id=user_id,
            type=type,
            severity=severity,
            title=title,
            message=message,
            link_url=link_url,
            payload=payload or {},
        )
        db.add(n)
        await db.commit()
        await db.refresh(n)
        return n
    except Exception as exc:
        logger.warning("Failed to emit notification (%s for %s): %s",
                       type.value, user_id, exc)
        try:
            await db.rollback()
        except Exception:
            pass
        return None
