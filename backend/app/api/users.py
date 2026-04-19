"""
SynthAI Pro - Users API Routes
Endpoints for user profile management.
"""

from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr, Field

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.common import ResponseBase
from app.core.security import get_password_hash, verify_password

router = APIRouter()


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=255)
    avatar_url: Optional[str] = Field(default=None, max_length=500)


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


@router.get("/me", response_model=ResponseBase[UserResponse])
async def get_me(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get current user profile."""
    return ResponseBase(
        success=True,
        message="ดึงข้อมูลผู้ใช้สำเร็จ",
        data=UserResponse.model_validate(current_user)
    )


@router.patch("/me", response_model=ResponseBase[UserResponse])
async def update_me(
    update_data: UserUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Update current user profile."""
    if update_data.full_name is not None:
        current_user.full_name = update_data.full_name
    if update_data.avatar_url is not None:
        current_user.avatar_url = update_data.avatar_url

    await db.commit()
    await db.refresh(current_user)

    return ResponseBase(
        success=True,
        message="อัปเดตโปรไฟล์สำเร็จ",
        data=UserResponse.model_validate(current_user)
    )


@router.post("/me/change-password", response_model=ResponseBase[dict])
async def change_password(
    request: PasswordChangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Change current user password."""
    if not verify_password(request.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="รหัสผ่านปัจจุบันไม่ถูกต้อง"
        )

    current_user.hashed_password = get_password_hash(request.new_password)
    await db.commit()

    return ResponseBase(
        success=True,
        message="เปลี่ยนรหัสผ่านสำเร็จ",
        data={"changed": True}
    )


@router.patch("/me/onboarding")
async def update_onboarding_steps(
    request: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Mark onboarding step as complete."""
    import json

    step = request.get("step")
    valid_steps = ["created_workspace", "created_dataset", "ran_generation", "reviewed_record", "exported_data"]

    if step not in valid_steps:
        raise HTTPException(status_code=400, detail=f"ขั้นตอนไม่ถูกต้อง ต้องเป็นหนึ่งใน: {valid_steps}")

    # Get current steps
    current_steps = {}
    if current_user.onboarding_completed_steps:
        try:
            current_steps = json.loads(current_user.onboarding_completed_steps)
        except (json.JSONDecodeError, TypeError):
            current_steps = {}

    current_steps[step] = True
    current_user.onboarding_completed_steps = json.dumps(current_steps)
    await db.commit()

    return {"success": True, "completed_steps": current_steps}


@router.get("/me/usage", response_model=ResponseBase[dict])
async def get_usage(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get current user usage stats."""
    usage = current_user.usage
    if not usage:
        return ResponseBase(
            success=True,
            message="ดึงข้อมูลการใช้งานสำเร็จ",
            data={
                "api_calls_total": 0,
                "api_calls_this_month": 0,
                "storage_used_bytes": 0,
                "storage_limit_bytes": 1073741824,
                "records_generated_total": 0,
                "records_generated_this_month": 0,
                "records_limit_per_month": 10000,
            }
        )
    return ResponseBase(
        success=True,
        message="ดึงข้อมูลการใช้งานสำเร็จ",
        data={
            "api_calls_total": usage.api_calls_total,
            "api_calls_this_month": usage.api_calls_this_month,
            "storage_used_bytes": usage.storage_used_bytes,
            "storage_limit_bytes": usage.storage_limit_bytes,
            "records_generated_total": usage.records_generated_total,
            "records_generated_this_month": usage.records_generated_this_month,
            "records_limit_per_month": usage.records_limit_per_month,
        }
    )
