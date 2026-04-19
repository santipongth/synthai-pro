"""
Minimal workspaces API.

The Workspaces management UI was removed, but api_keys, webhooks and
templates still reference workspace_id, so the list endpoint remains available
for the settings page to discover the user's default workspace.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.workspace import WorkspaceListResponse, WorkspaceResponse

router = APIRouter(tags=["workspaces"])


@router.get("", response_model=WorkspaceListResponse)
async def list_workspaces(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List workspaces the current user owns or belongs to."""
    query = (
        select(Workspace)
        .where(
            (Workspace.owner_id == current_user.id)
            | (Workspace.members.any(WorkspaceMember.user_id == current_user.id))
        )
        .options(selectinload(Workspace.members))
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    workspaces = result.scalars().all()

    count_query = select(func.count(Workspace.id)).where(
        (Workspace.owner_id == current_user.id)
        | (Workspace.members.any(WorkspaceMember.user_id == current_user.id))
    )
    total = (await db.execute(count_query)).scalar() or 0

    return WorkspaceListResponse(
        items=[WorkspaceResponse.model_validate(w) for w in workspaces],
        total=total,
    )
