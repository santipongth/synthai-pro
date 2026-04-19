"""
SynthAI Pro - API Keys API Routes
API endpoints for API key management.
"""

import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.models.workspace import ApiKey, Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.workspace import (
    ApiKeyCreate, ApiKeyUpdate, ApiKeyResponse,
    ApiKeyCreateResponse, ApiKeyListResponse,
)
from app.core.exceptions import NotFoundError, AuthorizationError
from app.core.security import generate_random_string

router = APIRouter(tags=["api-keys"])


def generate_api_key() -> str:
    """Generate a secure API key"""
    return f"synthai_{generate_random_string(32)}"


def hash_api_key(key: str) -> str:
    """Hash an API key for storage"""
    import hashlib
    return hashlib.sha256(key.encode()).hexdigest()


@router.get("", response_model=ApiKeyListResponse)
async def list_api_keys(
    workspace_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    List all API keys for a workspace.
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
        raise AuthorizationError("คุณไม่มีสิทธิ์ดู API Keys ของ Workspace นี้")
    
    query = select(ApiKey).where(
        ApiKey.workspace_id == workspace_id
    ).offset(skip).limit(limit)
    
    result = await db.execute(query)
    api_keys = result.scalars().all()
    
    # Get total
    count_query = select(func.count(ApiKey.id)).where(
        ApiKey.workspace_id == workspace_id
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    return ApiKeyListResponse(
        items=[ApiKeyResponse.model_validate(k) for k in api_keys],
        total=total
    )


@router.post("", response_model=ApiKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    workspace_id: uuid.UUID,
    data: ApiKeyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new API key.
    
    ⚠️ The API key will only be shown once. Store it securely!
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
        raise AuthorizationError("คุณไม่มีสิทธิ์สร้าง API Key")
    
    # Generate key
    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)
    key_prefix = raw_key[:12]
    
    api_key = ApiKey(
        workspace_id=workspace_id,
        name=data.name,
        key_hash=key_hash,
        key_prefix=key_prefix,
        permissions=data.permissions,
        rate_limit=data.rate_limit,
        expires_at=data.expires_at,
        created_by=current_user.id,
    )
    
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    
    # Build response with full key (only shown once)
    response = ApiKeyCreateResponse.model_validate(api_key)
    response.key = raw_key
    return response


@router.get("/{key_id}", response_model=ApiKeyResponse)
async def get_api_key(
    key_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get API key details.
    """
    query = select(ApiKey).where(ApiKey.id == key_id)
    result = await db.execute(query)
    api_key = result.scalar()
    
    if not api_key:
        raise NotFoundError("ไม่พบ API Key", "API_KEY_NOT_FOUND")
    
    # Check access
    workspace = await db.execute(select(Workspace).where(Workspace.id == api_key.workspace_id))
    workspace = workspace.scalar()
    
    is_member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == api_key.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    is_member = is_member.scalar()
    
    if workspace.owner_id != current_user.id and not is_member:
        raise AuthorizationError("คุณไม่มีสิทธิ์ดู API Key นี้")
    
    return ApiKeyResponse.model_validate(api_key)


@router.patch("/{key_id}", response_model=ApiKeyResponse)
async def update_api_key(
    key_id: uuid.UUID,
    data: ApiKeyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update an API key.
    """
    query = select(ApiKey).where(ApiKey.id == key_id)
    result = await db.execute(query)
    api_key = result.scalar()
    
    if not api_key:
        raise NotFoundError("ไม่พบ API Key", "API_KEY_NOT_FOUND")
    
    # Check permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == api_key.workspace_id))
    workspace = workspace.scalar()
    
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == api_key.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์แก้ไข API Key นี้")
    
    if data.name is not None:
        api_key.name = data.name
    if data.permissions is not None:
        api_key.permissions = data.permissions
    if data.rate_limit is not None:
        api_key.rate_limit = data.rate_limit
    
    await db.commit()
    await db.refresh(api_key)
    
    return ApiKeyResponse.model_validate(api_key)


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Revoke (delete) an API key.
    """
    query = select(ApiKey).where(ApiKey.id == key_id)
    result = await db.execute(query)
    api_key = result.scalar()
    
    if not api_key:
        raise NotFoundError("ไม่พบ API Key", "API_KEY_NOT_FOUND")
    
    # Check permission
    workspace = await db.execute(select(Workspace).where(Workspace.id == api_key.workspace_id))
    workspace = workspace.scalar()
    
    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == api_key.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = member.scalar()
    
    is_admin = member and member.role in [WorkspaceRole.ADMIN, WorkspaceRole.OWNER]
    if workspace.owner_id != current_user.id and not is_admin:
        raise AuthorizationError("คุณไม่มีสิทธิ์ลบ API Key นี้")
    
    await db.delete(api_key)
    await db.commit()
    
    return None
