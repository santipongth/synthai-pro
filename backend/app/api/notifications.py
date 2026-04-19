"""
Notifications API Routes.

Backs the bell icon — paginated unread-first list, mark-as-read,
clear-all, and an unread count for the badge.
"""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.notification import (
    Notification,
    NotificationSeverity,
    NotificationType,
)
from app.models.user import User
from app.schemas.common import ResponseBase

router = APIRouter()


# ─── schemas ──────────────────────────────────────────────────────────────────


class NotificationOut(BaseModel):
    id: UUID
    type: str
    severity: str
    title: str
    message: Optional[str] = None
    link_url: Optional[str] = None
    payload: Optional[dict] = None
    read: bool
    read_at: Optional[datetime] = None
    created_at: datetime


class NotificationListMeta(BaseModel):
    total: int
    unread_count: int
    page: int
    size: int
    total_pages: int


class CreateNotificationBody(BaseModel):
    """Self-test endpoint body — emit a notification to the current user."""
    type: NotificationType = NotificationType.SYSTEM
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str = Field(..., min_length=1, max_length=255)
    message: Optional[str] = Field(default=None, max_length=4000)
    link_url: Optional[str] = Field(default=None, max_length=1024)
    payload: Optional[dict] = None


def _serialize(n: Notification) -> dict:
    return {
        "id": str(n.id),
        "type": n.type.value if hasattr(n.type, "value") else str(n.type),
        "severity": n.severity.value if hasattr(n.severity, "value") else str(n.severity),
        "title": n.title,
        "message": n.message,
        "link_url": n.link_url,
        "payload": n.payload or {},
        "read": n.read_at is not None,
        "read_at": n.read_at.isoformat() if n.read_at else None,
        "created_at": n.created_at.isoformat() if n.created_at else None,
    }


# ─── routes ───────────────────────────────────────────────────────────────────


@router.get("")
async def list_notifications(
    unread_only: bool = Query(default=False),
    type: Optional[NotificationType] = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List notifications for the current user, newest first."""
    base = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        base = base.where(Notification.read_at.is_(None))
    if type:
        base = base.where(Notification.type == type)

    total = (await db.execute(
        select(func.count()).select_from(base.subquery())
    )).scalar() or 0
    unread = (await db.execute(
        select(func.count()).where(
            Notification.user_id == current_user.id,
            Notification.read_at.is_(None),
        )
    )).scalar() or 0

    rows = (await db.execute(
        base.order_by(desc(Notification.created_at))
            .offset((page - 1) * size)
            .limit(size)
    )).scalars().all()

    return ResponseBase(
        success=True,
        message="ดึงรายการแจ้งเตือนสำเร็จ",
        data={
            "items": [_serialize(n) for n in rows],
            "meta": {
                "total": total,
                "unread_count": unread,
                "page": page,
                "size": size,
                "total_pages": max(1, (total + size - 1) // size),
            },
        },
    )


@router.get("/unread-count", response_model=ResponseBase[dict])
async def unread_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Cheap endpoint for the bell badge (poll this every ~30s)."""
    count = (await db.execute(
        select(func.count()).where(
            Notification.user_id == current_user.id,
            Notification.read_at.is_(None),
        )
    )).scalar() or 0
    return ResponseBase(
        success=True,
        message="ดึงจำนวนการแจ้งเตือนที่ยังไม่ได้อ่านสำเร็จ",
        data={"unread_count": count},
    )


@router.post("/{notification_id}/read", response_model=ResponseBase[dict])
async def mark_read(
    notification_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    n = (await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    )).scalar_one_or_none()
    if not n:
        raise HTTPException(404, "ไม่พบการแจ้งเตือน")
    if n.read_at is None:
        n.read_at = datetime.utcnow()
        await db.commit()
    return ResponseBase(success=True, message="ทำเครื่องหมายอ่านแล้ว",
                       data={"id": str(n.id), "read_at": n.read_at.isoformat()})


@router.post("/read-all", response_model=ResponseBase[dict])
async def mark_all_read(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    now = datetime.utcnow()
    res = await db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.read_at.is_(None),
        )
        .values(read_at=now)
    )
    await db.commit()
    return ResponseBase(
        success=True,
        message="ทำเครื่องหมายอ่านทั้งหมดแล้ว",
        data={"updated": res.rowcount or 0, "read_at": now.isoformat()},
    )


@router.delete("/{notification_id}", response_model=ResponseBase[dict])
async def delete_notification(
    notification_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    n = (await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    )).scalar_one_or_none()
    if not n:
        raise HTTPException(404, "ไม่พบการแจ้งเตือน")
    await db.delete(n)
    await db.commit()
    return ResponseBase(success=True, message="ลบการแจ้งเตือนสำเร็จ",
                       data={"deleted_id": str(notification_id)})


@router.delete("", response_model=ResponseBase[dict])
async def clear_all(
    only_read: bool = Query(default=True, description="If true, only delete already-read notifications"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    from sqlalchemy import delete
    stmt = delete(Notification).where(Notification.user_id == current_user.id)
    if only_read:
        stmt = stmt.where(Notification.read_at.is_not(None))
    res = await db.execute(stmt)
    await db.commit()
    return ResponseBase(
        success=True,
        message="ลบการแจ้งเตือนสำเร็จ",
        data={"deleted": res.rowcount or 0, "only_read": only_read},
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ResponseBase[dict])
async def create_notification_self(
    body: CreateNotificationBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Emit a notification to the current user (self-test / smoke endpoint)."""
    n = Notification(
        user_id=current_user.id,
        type=body.type,
        severity=body.severity,
        title=body.title,
        message=body.message,
        link_url=body.link_url,
        payload=body.payload or {},
    )
    db.add(n)
    await db.commit()
    await db.refresh(n)
    return ResponseBase(success=True, message="สร้างการแจ้งเตือนสำเร็จ", data=_serialize(n))
