"""
SynthAI Pro - Dependencies Module
FastAPI dependencies for database, authentication, and common operations
"""

from typing import AsyncGenerator, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_token
from app.database import get_db as _get_db

# Re-export get_db for convenience
get_db = _get_db

# Security scheme for JWT token
security_bearer = HTTPBearer(auto_error=False)


def _get_client_ip(request: Request) -> str:
    """Extract the real client IP from request headers."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _ip_allowed(client_ip: str, allowed_ips: list) -> bool:
    """Check if client_ip matches any entry in allowed_ips (exact or CIDR)."""
    import ipaddress
    try:
        addr = ipaddress.ip_address(client_ip)
        for entry in allowed_ips:
            try:
                if "/" in entry:
                    if addr in ipaddress.ip_network(entry, strict=False):
                        return True
                else:
                    if addr == ipaddress.ip_address(entry):
                        return True
            except ValueError:
                continue
    except ValueError:
        pass
    return False


async def _authenticate_api_key(request: Request, db: AsyncSession):
    """Try to authenticate via X-API-Key header. Returns User or None."""
    import hashlib
    from app.models.workspace import ApiKey
    from app.models.user import User

    raw_key = request.headers.get("X-API-Key")
    if not raw_key:
        return None

    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    result = await db.execute(
        select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active == True)
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        return None

    # IP whitelist check
    allowed_ips = api_key.allowed_ips or []
    if allowed_ips:
        client_ip = _get_client_ip(request)
        if not _ip_allowed(client_ip, allowed_ips):
            raise AuthenticationError(
                message="IP ไม่ได้รับอนุญาต",
                detail=f"IP {client_ip} is not in the allowed list for this API key",
            )

    # Update last_used_at
    from datetime import datetime
    api_key.last_used_at = datetime.utcnow()
    await db.commit()

    user_result = await db.execute(select(User).where(User.id == api_key.user_id))
    return user_result.scalar_one_or_none()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: AsyncSession = Depends(get_db),
):
    """Get current authenticated user from JWT token or API key.

    Args:
        request: FastAPI request object
        credentials: HTTP Bearer credentials containing JWT token
        db: Database session

    Returns:
        User: Authenticated user ORM object

    Raises:
        AuthenticationError: When token is missing, invalid, or expired
        AuthorizationError: When user doesn't have required permissions
    """
    # Try API key authentication first (X-API-Key header)
    api_key_user = await _authenticate_api_key(request, db)
    if api_key_user:
        request.state.user_id = str(api_key_user.id)
        request.state.user_email = api_key_user.email
        request.state.user_role = "user"
        return api_key_user

    # Fall back to JWT Bearer token
    token = None

    # Try to get from Authorization header
    if credentials and credentials.credentials:
        token = credentials.credentials
    else:
        # Try to get from cookies
        token = request.cookies.get("access_token")

    if not token:
        raise AuthenticationError(
            message="กรุณาเข้าสู่ระบบก่อนใช้งาน",
            detail="Authentication token is missing"
        )

    # Decode and validate token
    payload = decode_token(token)

    if payload is None:
        raise AuthenticationError(
            message="โทเคนไม่ถูกต้องหรือหมดอายุ",
            detail="Invalid or expired token"
        )

    # Extract user information from token
    user_id = payload.get("sub")
    email = payload.get("email")
    role = payload.get("role", "user")

    if not user_id or not email:
        raise AuthenticationError(
            message="ข้อมูลโทเคนไม่สมบูรณ์",
            detail="Token payload is incomplete"
        )

    # Store user info in request state for later use
    request.state.user_id = user_id
    request.state.user_email = email
    request.state.user_role = role

    # Fetch the actual User model from the database
    from app.models.user import User
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise AuthenticationError(
            message="ไม่พบบัญชีผู้ใช้",
            detail="User account not found"
        )
    return user


async def get_current_active_user(
    current_user = Depends(get_current_user),
):
    """Get current active user.
    
    Extends get_current_user to check if user account is active.
    
    Args:
        current_user: User from get_current_user dependency
        
    Returns:
        dict: Active user information
        
    Raises:
        AuthorizationError: When user account is inactive
    """
    if not getattr(current_user, "is_active", True):
        raise AuthorizationError(
            message="บัญชีผู้ใช้ถูกระงับ",
            detail="User account is inactive"
        )
    return current_user


async def require_admin(
    current_user = Depends(get_current_user),
):
    """Require admin role for access.

    Args:
        current_user: User ORM object from get_current_user dependency

    Returns:
        User: Admin user object

    Raises:
        AuthorizationError: When user is not an admin
    """
    if not getattr(current_user, 'is_superuser', False):
        raise AuthorizationError(
            message="คุณไม่มีสิทธิ์เข้าถึงส่วนนี้",
            detail="Admin access required"
        )
    return current_user


async def require_premium(
    current_user = Depends(get_current_user),
):
    """Require premium subscription for access.

    Args:
        current_user: User ORM object from get_current_user dependency

    Returns:
        User: Premium user object

    Raises:
        AuthorizationError: When user doesn't have premium access
    """
    # Superusers always have premium access; otherwise check subscription field
    if not getattr(current_user, 'is_superuser', False):
        subscription = getattr(current_user, 'subscription_tier', 'free')
        if subscription not in ["pro", "enterprise", "premium"]:
            raise AuthorizationError(
                message="ต้องสมัครแพ็กเกจพรีเมียมเพื่อใช้งานฟีเจอร์นี้",
                detail="Premium subscription required"
            )
    return current_user


async def get_optional_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> Optional[dict]:
    """Get current user if authenticated, None otherwise.
    
    This is useful for endpoints that work for both authenticated and anonymous users.
    
    Args:
        request: FastAPI request object
        credentials: HTTP Bearer credentials
        
    Returns:
        Optional[dict]: User information or None if not authenticated
    """
    try:
        return await get_current_user(request, credentials)
    except AuthenticationError:
        return None


async def get_rate_limit_key(
    request: Request,
    current_user: Optional[dict] = Depends(get_optional_user),
) -> str:
    """Get rate limit key for request.
    
    Uses user ID for authenticated users, IP address for anonymous users.
    
    Args:
        request: FastAPI request object
        current_user: Optional user information
        
    Returns:
        str: Rate limit key
    """
    if current_user:
        return f"rate_limit:user:{str(current_user.id)}"
    
    # Get client IP
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    
    return f"rate_limit:ip:{ip}"


class PaginationParams:
    """Pagination parameters dependency."""
    
    def __init__(
        self,
        page: int = 1,
        page_size: int = 20,
    ):
        self.page = max(1, page)
        self.page_size = min(max(1, page_size), 100)  # Max 100 items per page
        self.offset = (self.page - 1) * self.page_size


async def get_pagination(
    page: int = 1,
    page_size: int = 20,
) -> PaginationParams:
    """Get pagination parameters.
    
    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        
    Returns:
        PaginationParams: Validated pagination parameters
    """
    return PaginationParams(page=page, page_size=page_size)


async def require_permissions(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Check user permissions. Currently allows all authenticated users."""
    return current_user


async def get_search_query(
    q: Optional[str] = None,
) -> Optional[str]:
    """Get and sanitize search query.
    
    Args:
        q: Raw search query
        
    Returns:
        Optional[str]: Sanitized search query or None
    """
    if q:
        # Basic sanitization - remove extra whitespace
        sanitized = " ".join(q.split())
        return sanitized[:200] if sanitized else None  # Limit length
    return None
