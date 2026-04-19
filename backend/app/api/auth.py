"""
Authentication API Routes
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.core.security import create_access_token, create_refresh_token, verify_password, get_password_hash, decode_token
from app.database import get_db
from app.models.user import User
from app.schemas.auth import TokenResponse, RegisterRequest, RefreshTokenRequest, UserResponse
from app.schemas.common import ResponseBase

router = APIRouter()


@router.post("/register", response_model=ResponseBase[UserResponse])
async def register(
    user_data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="อีเมลนี้ถูกใช้งานแล้ว กรุณาใช้อีเมลอื่น"
        )
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=getattr(user_data, 'full_name', None),
        is_active=True,
        is_superuser=False,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return ResponseBase(
        success=True,
        message="ลงทะเบียนสำเร็จ",
        data=new_user
    )


@router.post("/login", response_model=ResponseBase[TokenResponse])
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="อีเมลหรือรหัสผ่านไม่ถูกต้อง",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="บัญชีผู้ใช้ถูกระงับการใช้งาน"
        )
    expire_minutes = settings.jwt_access_token_expire_minutes
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": "user"},
        expires_delta=timedelta(minutes=expire_minutes)
    )
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return ResponseBase(
        success=True,
        message="เข้าสู่ระบบสำเร็จ",
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expire_minutes * 60
        )
    )


@router.post("/refresh", response_model=ResponseBase[TokenResponse])
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Refresh access token using a valid refresh token."""
    payload = decode_token(request.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    expire_minutes = settings.jwt_access_token_expire_minutes
    new_access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": "user"},
        expires_delta=timedelta(minutes=expire_minutes)
    )
    new_refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return ResponseBase(
        success=True,
        message="Token refreshed",
        data=TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=expire_minutes * 60
        )
    )


logger = logging.getLogger(__name__)


@router.post("/forgot-password", response_model=ResponseBase[dict])
async def forgot_password(
    request: dict,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Request password reset. Sends reset token (in production: sends email).
    For security, always returns success even if email not found.
    """
    email = request.get("email", "").lower().strip()
    if not email:
        raise HTTPException(status_code=400, detail="อีเมลจำเป็นต้องกรอก")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user:
        # Generate secure reset token
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        user.password_reset_token = token_hash
        user.password_reset_expires_at = datetime.utcnow() + timedelta(hours=1)
        await db.commit()

        # TODO: Send email with reset link containing raw_token
        # For now, log it (in production, use email service)
        logger.info(f"Password reset token for {email}: {raw_token}")

    return ResponseBase(
        success=True,
        message="หากอีเมลนี้มีอยู่ในระบบ เราจะส่งลิงก์รีเซ็ตรหัสผ่านให้",
        data={"message": "reset_requested"}
    )


@router.post("/logout", response_model=ResponseBase[dict])
async def logout() -> Any:
    """
    Logout endpoint. JWTs are stateless so invalidation happens client-side.
    Returns success so the frontend can safely clear its stored tokens.
    """
    return ResponseBase(
        success=True,
        message="ออกจากระบบสำเร็จ",
        data={"logged_out": True}
    )


@router.post("/reset-password", response_model=ResponseBase[dict])
async def reset_password(
    request: dict,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Reset password using the token from forgot-password.
    """
    token = request.get("token", "")
    new_password = request.get("new_password", "")

    if not token or not new_password:
        raise HTTPException(status_code=400, detail="Token และรหัสผ่านใหม่จำเป็นต้องกรอก")

    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร")

    # Hash the incoming token to compare
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    result = await db.execute(
        select(User).where(
            User.password_reset_token == token_hash
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Token ไม่ถูกต้องหรือหมดอายุแล้ว")

    if user.password_reset_expires_at and datetime.utcnow() > user.password_reset_expires_at:
        raise HTTPException(status_code=400, detail="Token หมดอายุแล้ว กรุณาขอ Token ใหม่")

    # Update password and clear reset token
    user.hashed_password = get_password_hash(new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    await db.commit()

    return ResponseBase(
        success=True,
        message="รีเซ็ตรหัสผ่านสำเร็จ กรุณาเข้าสู่ระบบด้วยรหัสผ่านใหม่",
        data={"message": "password_reset_success"}
    )
