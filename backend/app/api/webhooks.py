"""
SynthAI Pro - Webhooks API Routes
API endpoints for webhook management and testing.
"""

import uuid
import hmac
import hashlib
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.models.workspace import Webhook, WebhookDelivery, Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.workspace import (
    WebhookCreate, WebhookUpdate, WebhookResponse,
    WebhookListResponse, WebhookDeliveryResponse,
    WebhookDeliveryListResponse, WebhookTestRequest, WebhookTestResponse,
)
from app.core.exceptions import NotFoundError, AuthorizationError
from app.core.security import generate_random_string

router = APIRouter(tags=["webhooks"])


def generate_webhook_secret() -> str:
    """Generate a secure webhook secret"""
    return f"whsec_{generate_random_string(32)}"


def generate_webhook_signature(payload: str, secret: str) -> str:
    """Generate HMAC signature for webhook payload"""
    return hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()


@router.get("", response_model=WebhookListResponse)
async def list_webhooks(
    workspace_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    List all webhooks for a workspace.
    """
    # Check workspace access
    workspace = await db.execute(select(Workspace).where(Workspace.id == workspace_id))
    workspace = workspace.scalar()
    
    if not workspace:
        raise NotFoundError("ไม่พบ Workspace", "WORKSPACE_NOT_FOUND")
    
    is_member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    is_member = is_member.scalar()
    
    if workspace.owner_id != current_user.id and not is_member:
        raise AuthorizationError("คุณไม่มีสิทธิ์ดู Webhooks ของ Workspace นี้")
    
    query = select(Webhook).where(
        Webhook.workspace_id == workspace_id
    ).offset(skip).limit(limit)
    
    result = await db.execute(query)
    webhooks = result.scalars().all()
    
    # Get total
    count_query = select(func.count(Webhook.id)).where(
        Webhook.workspace_id == workspace_id
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return WebhookListResponse(
        items=[WebhookResponse.model_validate(w) for w in webhooks],
        total=total
    )


@router.post("", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    workspace_id: uuid.UUID,
    data: WebhookCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new webhook.
    """
    # Check workspace and permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == workspace_id))
    workspace = workspace.scalar()
    
    if not workspace:
        raise NotFoundError("ไม่พบ Workspace", "WORKSPACE_NOT_FOUND")
    
    # Check permission (admin or owner)
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์สร้าง Webhook")
    
    secret = generate_webhook_secret()
    
    webhook = Webhook(
        workspace_id=workspace_id,
        name=data.name,
        url=data.url,
        events=data.events,
        secret=secret,
        is_active=data.is_active,
    )
    
    db.add(webhook)
    await db.commit()
    await db.refresh(webhook)
    
    # Return with secret (only shown once)
    response = WebhookResponse.model_validate(webhook)
    response.secret = secret
    return response


@router.get("/{webhook_id}", response_model=WebhookResponse)
async def get_webhook(
    webhook_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get webhook details.
    """
    query = select(Webhook).where(Webhook.id == webhook_id)
    result = await db.execute(query)
    webhook = result.scalar()
    
    if not webhook:
        raise NotFoundError("ไม่พบ Webhook", "WEBHOOK_NOT_FOUND")
    
    # Check access
    workspace = await db.execute(select(Workspace).where(Workspace.id == webhook.workspace_id))
    workspace = workspace.scalar()
    
    is_member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == webhook.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    is_member = is_member.scalar()
    
    if workspace.owner_id != current_user.id and not is_member:
        raise AuthorizationError("คุณไม่มีสิทธิ์ดู Webhook นี้")
    
    return WebhookResponse.model_validate(webhook)


@router.patch("/{webhook_id}", response_model=WebhookResponse)
async def update_webhook(
    webhook_id: uuid.UUID,
    data: WebhookUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update a webhook.
    """
    query = select(Webhook).where(Webhook.id == webhook_id)
    result = await db.execute(query)
    webhook = result.scalar()
    
    if not webhook:
        raise NotFoundError("ไม่พบ Webhook", "WEBHOOK_NOT_FOUND")
    
    # Check permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == webhook.workspace_id))
    workspace = workspace.scalar()
    
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == webhook.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์แก้ไข Webhook นี้")
    
    if data.name is not None:
        webhook.name = data.name
    if data.url is not None:
        webhook.url = data.url
    if data.events is not None:
        webhook.events = data.events
    if data.is_active is not None:
        webhook.is_active = data.is_active
    
    await db.commit()
    await db.refresh(webhook)
    
    return WebhookResponse.model_validate(webhook)


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    webhook_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a webhook.
    """
    query = select(Webhook).where(Webhook.id == webhook_id)
    result = await db.execute(query)
    webhook = result.scalar()
    
    if not webhook:
        raise NotFoundError("ไม่พบ Webhook", "WEBHOOK_NOT_FOUND")
    
    # Check permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == webhook.workspace_id))
    workspace = workspace.scalar()
    
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == webhook.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์ลบ Webhook นี้")
    
    await db.delete(webhook)
    await db.commit()
    
    return None


@router.post("/{webhook_id}/test", response_model=WebhookTestResponse)
async def test_webhook(
    webhook_id: uuid.UUID,
    data: Optional[WebhookTestRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Test a webhook by sending a test event.
    """
    query = select(Webhook).where(Webhook.id == webhook_id)
    result = await db.execute(query)
    webhook = result.scalar()
    
    if not webhook:
        raise NotFoundError("ไม่พบ Webhook", "WEBHOOK_NOT_FOUND")
    
    # Check permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == webhook.workspace_id))
    workspace = workspace.scalar()
    
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == webhook.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์ทดสอบ Webhook นี้")
    
    # Prepare test payload
    test_event = data.event if data else "test.event"
    test_payload = data.payload if data and data.payload else {
        "message": "This is a test event from SynthAI Pro",
        "timestamp": datetime.utcnow().isoformat(),
    }

    # Dispatch delivery via Celery task (async, with retry support)
    from app.tasks.webhook_task import deliver_webhook
    deliver_webhook.delay(
        webhook_id=str(webhook.id),
        event=test_event,
        payload=test_payload,
    )

    return WebhookTestResponse(
        success=True,
        status_code=None,
        response_body=None,
        latency_ms=None,
    )


@router.get("/{webhook_id}/deliveries", response_model=WebhookDeliveryListResponse)
async def get_webhook_deliveries(
    webhook_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """
    Get delivery history for a webhook.
    """
    query = select(Webhook).where(Webhook.id == webhook_id)
    result = await db.execute(query)
    webhook = result.scalar()
    
    if not webhook:
        raise NotFoundError("ไม่พบ Webhook", "WEBHOOK_NOT_FOUND")
    
    # Check access
    workspace = await db.execute(select(Workspace).where(Workspace.id == webhook.workspace_id))
    workspace = workspace.scalar()
    
    is_member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == webhook.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    is_member = is_member.scalar()
    
    if workspace.owner_id != current_user.id and not is_member:
        raise AuthorizationError("คุณไม่มีสิทธิ์ดูประวัติการส่ง Webhook นี้")
    
    query = select(WebhookDelivery).where(
        WebhookDelivery.webhook_id == webhook_id
    ).order_by(WebhookDelivery.attempted_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    deliveries = result.scalars().all()
    
    # Get total
    count_query = select(func.count(WebhookDelivery.id)).where(
        WebhookDelivery.webhook_id == webhook_id
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return WebhookDeliveryListResponse(
        items=[WebhookDeliveryResponse.model_validate(d) for d in deliveries],
        total=total
    )
