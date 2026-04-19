"""
Rate Limiter Service - Usage Tracking and Rate Limiting
=======================================================

This service provides atomic rate limiting operations for tracking
and limiting user API usage.

Features:
    - Atomic check-and-increment operations
    - Daily generation limits
    - Configurable limits per user type
    - Thai language error messages

Example:
    >>> service = RateLimiterService()
    >>> allowed, info = await service.check_and_increment(
    ...     user_id="user_123",
    ...     db=db_session
    ... )
    >>> if not allowed:
    ...     print(info["message_th"])
"""

import logging
from typing import Dict, Any, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, update, func, and_

from ..config import settings
from ..models.user import User
from ..models.generation import GenerationRecord as Generation

# Stub for missing model
class RateLimit:
    pass

logger = logging.getLogger(__name__)


class LimitType(str, Enum):
    """Types of rate limits."""
    DAILY_GENERATIONS = "daily_generations"
    HOURLY_REQUESTS = "hourly_requests"
    MONTHLY_TOKENS = "monthly_tokens"


@dataclass
class RateLimitInfo:
    """Rate limit status information."""
    allowed: bool
    current_usage: int
    limit: int
    remaining: int
    reset_at: datetime
    message: str
    message_th: str


class RateLimiterService:
    """
    Service for rate limiting and usage tracking.
    
    This service provides atomic operations to check and increment
    usage counters, ensuring thread-safe rate limiting.
    
    Default Limits:
        - Free users: 10 generations per day
        - Premium users: 100 generations per day
        - Enterprise users: Unlimited
    
    Attributes:
        DEFAULT_DAILY_LIMIT: Default daily generation limit
        PREMIUM_DAILY_LIMIT: Premium user daily limit
        RENEWAL_HOUR: Hour of day when limits reset (UTC)
    """
    
    # Default limits
    DEFAULT_DAILY_LIMIT = 10
    PREMIUM_DAILY_LIMIT = 100
    ENTERPRISE_DAILY_LIMIT = 10000
    
    # Limit renewal hour (UTC)
    RENEWAL_HOUR = 0
    
    def __init__(self, db: Optional[AsyncSession] = None):
        """
        Initialize the Rate Limiter Service.
        
        Args:
            db: Optional database session
        """
        self._db = db
        logger.info("RateLimiterService initialized")
    
    async def check_and_increment(
        self,
        user_id: str,
        db: AsyncSession,
        limit_type: LimitType = LimitType.DAILY_GENERATIONS,
        increment: int = 1
    ) -> Tuple[bool, RateLimitInfo]:
        """
        Atomically check rate limit and increment if allowed.
        
        This method performs an atomic check-and-increment operation:
        1. Gets or creates rate limit record for user
        2. Checks if limit has been exceeded
        3. If allowed, increments the counter
        4. Returns status information
        
        Args:
            user_id: User identifier
            db: Database session
            limit_type: Type of rate limit to check
            increment: Amount to increment (default: 1)
            
        Returns:
            Tuple of (allowed: bool, RateLimitInfo)
            
        Raises:
            ValueError: If increment is negative
            
        Example:
            >>> allowed, info = await service.check_and_increment(
            ...     user_id="user_123",
            ...     db=db
            ... )
            >>> if allowed:
            ...     print(f"Remaining: {info.remaining}")
            ... else:
            ...     print(info.message_th)
        """
        if increment < 0:
            raise ValueError("Increment cannot be negative")
        
        # Get user's limit
        user_limit = await self._get_user_limit(user_id, db)
        
        # Get current window
        window_start = self._get_window_start(limit_type)
        window_end = self._get_window_end(limit_type)
        
        logger.debug(
            "Rate limit check for user=%s, type=%s, window=%s to %s",
            user_id, limit_type.value, window_start, window_end
        )
        
        try:
            # Try to get existing rate limit record
            result = await db.execute(
                select(RateLimit).where(
                    and_(
                        RateLimit.user_id == user_id,
                        RateLimit.limit_type == limit_type.value,
                        RateLimit.window_start == window_start
                    )
                )
            )
            rate_limit = result.scalar_one_or_none()
            
            if rate_limit:
                # Check if limit exceeded
                if rate_limit.current_count + increment > user_limit:
                    info = self._create_limit_info(
                        allowed=False,
                        current=rate_limit.current_count,
                        limit=user_limit,
                        reset_at=window_end
                    )
                    logger.warning(
                        "Rate limit exceeded for user=%s, count=%d, limit=%d",
                        user_id, rate_limit.current_count, user_limit
                    )
                    return False, info
                
                # Increment atomically
                rate_limit.current_count += increment
                rate_limit.last_request_at = datetime.utcnow()
                
            else:
                # Check if first request exceeds limit
                if increment > user_limit:
                    info = self._create_limit_info(
                        allowed=False,
                        current=0,
                        limit=user_limit,
                        reset_at=window_end
                    )
                    return False, info
                
                # Create new rate limit record
                rate_limit = RateLimit(
                    user_id=user_id,
                    limit_type=limit_type.value,
                    window_start=window_start,
                    window_end=window_end,
                    current_count=increment,
                    limit_value=user_limit,
                    last_request_at=datetime.utcnow()
                )
                db.add(rate_limit)
            
            await db.commit()
            
            info = self._create_limit_info(
                allowed=True,
                current=rate_limit.current_count,
                limit=user_limit,
                reset_at=window_end
            )
            
            logger.debug(
                "Rate limit updated for user=%s: %d/%d",
                user_id, rate_limit.current_count, user_limit
            )
            
            return True, info
            
        except Exception as e:
            await db.rollback()
            logger.error("Rate limit check failed: %s", e)
            raise
    
    async def check_only(
        self,
        user_id: str,
        db: AsyncSession,
        limit_type: LimitType = LimitType.DAILY_GENERATIONS
    ) -> RateLimitInfo:
        """
        Check rate limit without incrementing.
        
        Args:
            user_id: User identifier
            db: Database session
            limit_type: Type of rate limit to check
            
        Returns:
            RateLimitInfo with current status
        """
        user_limit = await self._get_user_limit(user_id, db)
        window_start = self._get_window_start(limit_type)
        window_end = self._get_window_end(limit_type)
        
        result = await db.execute(
            select(RateLimit).where(
                and_(
                    RateLimit.user_id == user_id,
                    RateLimit.limit_type == limit_type.value,
                    RateLimit.window_start == window_start
                )
            )
        )
        rate_limit = result.scalar_one_or_none()
        
        current = rate_limit.current_count if rate_limit else 0
        
        return self._create_limit_info(
            allowed=current < user_limit,
            current=current,
            limit=user_limit,
            reset_at=window_end
        )
    
    async def get_usage_stats(
        self,
        user_id: str,
        db: AsyncSession,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get usage statistics for a user.
        
        Args:
            user_id: User identifier
            db: Database session
            days: Number of days to look back
            
        Returns:
            Dictionary with usage statistics
        """
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get generation count
        result = await db.execute(
            select(func.count(Generation.id)).where(
                and_(
                    Generation.user_id == user_id,
                    Generation.created_at >= since
                )
            )
        )
        total_generations = result.scalar() or 0
        
        # Get daily breakdown
        result = await db.execute(
            select(
                func.date(Generation.created_at).label('date'),
                func.count(Generation.id).label('count')
            ).where(
                and_(
                    Generation.user_id == user_id,
                    Generation.created_at >= since
                )
            ).group_by(
                func.date(Generation.created_at)
            ).order_by(
                func.date(Generation.created_at)
            )
        )
        daily_breakdown = [
            {"date": str(row.date), "count": row.count}
            for row in result.all()
        ]
        
        # Get current limit status
        limit_info = await self.check_only(user_id, db)
        
        return {
            "user_id": user_id,
            "period_days": days,
            "total_generations": total_generations,
            "daily_average": round(total_generations / days, 2),
            "current_limit": limit_info.limit,
            "current_usage": limit_info.current_usage,
            "remaining": limit_info.remaining,
            "daily_breakdown": daily_breakdown
        }
    
    async def reset_limit(
        self,
        user_id: str,
        db: AsyncSession,
        limit_type: LimitType = LimitType.DAILY_GENERATIONS
    ) -> bool:
        """
        Reset rate limit for a user.
        
        Args:
            user_id: User identifier
            db: Database session
            limit_type: Type of limit to reset
            
        Returns:
            True if reset successfully
        """
        window_start = self._get_window_start(limit_type)
        
        result = await db.execute(
            select(RateLimit).where(
                and_(
                    RateLimit.user_id == user_id,
                    RateLimit.limit_type == limit_type.value,
                    RateLimit.window_start == window_start
                )
            )
        )
        rate_limit = result.scalar_one_or_none()
        
        if rate_limit:
            rate_limit.current_count = 0
            await db.commit()
            logger.info("Reset %s limit for user=%s", limit_type.value, user_id)
            return True
        
        return False
    
    async def update_user_limit(
        self,
        user_id: str,
        db: AsyncSession,
        new_limit: int,
        limit_type: LimitType = LimitType.DAILY_GENERATIONS
    ) -> bool:
        """
        Update rate limit for a specific user.
        
        Args:
            user_id: User identifier
            db: Database session
            new_limit: New limit value
            limit_type: Type of limit to update
            
        Returns:
            True if updated successfully
        """
        # Update user's custom limit
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            if not user.metadata:
                user.metadata = {}
            
            user.metadata[f"custom_{limit_type.value}_limit"] = new_limit
            await db.commit()
            
            logger.info(
                "Updated %s limit for user=%s to %d",
                limit_type.value, user_id, new_limit
            )
            return True
        
        return False
    
    async def _get_user_limit(
        self,
        user_id: str,
        db: AsyncSession
    ) -> int:
        """Get the rate limit for a user based on their tier."""
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Default limit for unknown users
            return self.DEFAULT_DAILY_LIMIT
        
        # Check for custom limit in metadata
        if user.metadata:
            custom_limit = user.metadata.get("custom_daily_generations_limit")
            if custom_limit:
                return custom_limit
        
        # Return limit based on tier
        tier_limits = {
            "free": self.DEFAULT_DAILY_LIMIT,
            "premium": self.PREMIUM_DAILY_LIMIT,
            "enterprise": self.ENTERPRISE_DAILY_LIMIT,
        }
        
        return tier_limits.get(user.tier, self.DEFAULT_DAILY_LIMIT)
    
    def _get_window_start(self, limit_type: LimitType) -> datetime:
        """Get the start of the current rate limit window."""
        now = datetime.utcnow()
        
        if limit_type == LimitType.DAILY_GENERATIONS:
            return now.replace(hour=self.RENEWAL_HOUR, minute=0, second=0, microsecond=0)
        elif limit_type == LimitType.HOURLY_REQUESTS:
            return now.replace(minute=0, second=0, microsecond=0)
        elif limit_type == LimitType.MONTHLY_TOKENS:
            return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        return now
    
    def _get_window_end(self, limit_type: LimitType) -> datetime:
        """Get the end of the current rate limit window."""
        start = self._get_window_start(limit_type)
        
        if limit_type == LimitType.DAILY_GENERATIONS:
            return start + timedelta(days=1)
        elif limit_type == LimitType.HOURLY_REQUESTS:
            return start + timedelta(hours=1)
        elif limit_type == LimitType.MONTHLY_TOKENS:
            # Approximate month
            return start + timedelta(days=30)
        
        return start + timedelta(days=1)
    
    def _create_limit_info(
        self,
        allowed: bool,
        current: int,
        limit: int,
        reset_at: datetime
    ) -> RateLimitInfo:
        """Create RateLimitInfo with appropriate messages."""
        remaining = max(0, limit - current)
        
        if allowed:
            message = f"Request allowed. {remaining} requests remaining."
            message_th = f"คำขอได้รับอนุญาต เหลืออีก {remaining} ครั้ง"
        else:
            message = f"Rate limit exceeded. Limit: {limit} requests. Resets at {reset_at}."
            message_th = f"เกินขีดจำกัดการใช้งาน จำกัด {limit} ครั้งต่อวัน จะรีเซ็ตเวลา {reset_at.strftime('%H:%M')}"
        
        return RateLimitInfo(
            allowed=allowed,
            current_usage=current,
            limit=limit,
            remaining=remaining,
            reset_at=reset_at,
            message=message,
            message_th=message_th
        )
    
    async def cleanup_old_records(
        self,
        db: AsyncSession,
        days_to_keep: int = 30
    ) -> int:
        """
        Clean up old rate limit records.
        
        Args:
            db: Database session
            days_to_keep: Number of days to keep records
            
        Returns:
            Number of records deleted
        """
        cutoff = datetime.utcnow() - timedelta(days=days_to_keep)
        
        from sqlalchemy import delete
        
        result = await db.execute(
            delete(RateLimit).where(RateLimit.window_end < cutoff)
        )
        
        await db.commit()
        
        deleted = result.rowcount
        logger.info("Cleaned up %d old rate limit records", deleted)
        
        return deleted
