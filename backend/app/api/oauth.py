"""
OAuth2 / Social Login API — Google and GitHub OAuth2 flows.
Uses httpx to exchange authorization codes for tokens without extra dependencies.
"""
import logging
import secrets
from typing import Any, Optional
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.database import get_db
from app.models.user import User
from app.models.workspace import OAuthAccount
from app.schemas.common import ResponseBase

logger = logging.getLogger(__name__)
router = APIRouter(tags=["oauth"])

PROVIDERS = {
    "google": {
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "userinfo_url": "https://www.googleapis.com/oauth2/v3/userinfo",
        "client_id_field": "google_client_id",
        "client_secret_field": "google_client_secret",
        "scope": "openid email profile",
    },
    "github": {
        "auth_url": "https://github.com/login/oauth/authorize",
        "token_url": "https://github.com/login/oauth/access_token",
        "userinfo_url": "https://api.github.com/user",
        "client_id_field": "github_client_id",
        "client_secret_field": "github_client_secret",
        "scope": "user:email",
    },
}


def _get_setting(field: str) -> Optional[str]:
    return getattr(settings, field, None)


@router.get("/{provider}/url")
async def get_oauth_url(provider: str) -> Any:
    """Return the OAuth2 authorization URL for the given provider."""
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise HTTPException(status_code=400, detail=f"Provider '{provider}' ไม่รองรับ")

    client_id = _get_setting(cfg["client_id_field"])
    if not client_id:
        raise HTTPException(status_code=503, detail=f"OAuth '{provider}' ยังไม่ได้รับการตั้งค่า")

    state = secrets.token_urlsafe(16)
    redirect_uri = getattr(settings, "oauth_redirect_uri", "http://localhost/api/v1/oauth/{provider}/callback").format(provider=provider)

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": cfg["scope"],
        "response_type": "code",
        "state": state,
    }
    url = cfg["auth_url"] + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    return ResponseBase(success=True, message="OAuth URL", data={"url": url, "state": state})


@router.get("/{provider}/callback")
async def oauth_callback(
    provider: str,
    code: str = Query(...),
    state: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Exchange authorization code for tokens and create/link user account."""
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise HTTPException(status_code=400, detail=f"Provider '{provider}' ไม่รองรับ")

    client_id = _get_setting(cfg["client_id_field"])
    client_secret = _get_setting(cfg["client_secret_field"])
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="OAuth ยังไม่ได้รับการตั้งค่า")

    redirect_uri = getattr(settings, "oauth_redirect_uri", "http://localhost/api/v1/oauth/{provider}/callback").format(provider=provider)

    # Exchange code for access token
    async with httpx.AsyncClient(timeout=15) as client:
        token_resp = await client.post(
            cfg["token_url"],
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            headers={"Accept": "application/json"},
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="ไม่ได้รับ access token จาก provider")

        # Get user info
        userinfo_resp = await client.get(
            cfg["userinfo_url"],
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        )
        userinfo_resp.raise_for_status()
        userinfo = userinfo_resp.json()

    # Extract provider user ID and email
    provider_user_id = str(userinfo.get("sub") or userinfo.get("id") or "")
    email = userinfo.get("email") or userinfo.get("login", "") + "@github.placeholder"
    name = userinfo.get("name") or userinfo.get("login", "")

    if not provider_user_id:
        raise HTTPException(status_code=400, detail="ไม่ได้รับ user ID จาก provider")

    # Find or create OAuth account
    oauth_res = await db.execute(
        select(OAuthAccount).where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_user_id == provider_user_id,
        )
    )
    oauth_account = oauth_res.scalar_one_or_none()

    if oauth_account:
        # Get existing user
        user_res = await db.execute(select(User).where(User.id == oauth_account.user_id))
        user = user_res.scalar_one_or_none()
    else:
        # Find user by email or create new one
        user_res = await db.execute(select(User).where(User.email == email))
        user = user_res.scalar_one_or_none()

        if not user:
            from app.core.security import get_password_hash
            user = User(
                email=email,
                hashed_password=get_password_hash(secrets.token_urlsafe(32)),
                full_name=name,
                is_active=True,
            )
            db.add(user)
            await db.flush()

        # Create OAuth account link
        oauth_account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id,
            provider_email=email,
            access_token=access_token,
        )
        db.add(oauth_account)

    await db.commit()

    # Issue JWT tokens
    jwt_access = create_access_token({"sub": str(user.id), "email": user.email})
    jwt_refresh = create_refresh_token({"sub": str(user.id)})

    return ResponseBase(
        success=True,
        message="เข้าสู่ระบบสำเร็จ",
        data={
            "access_token": jwt_access,
            "refresh_token": jwt_refresh,
            "token_type": "bearer",
            "user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
        },
    )
