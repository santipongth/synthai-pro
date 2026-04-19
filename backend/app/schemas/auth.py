"""
Authentication and User schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for user authentication,
registration, and user profile management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """Schema for user registration requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "username": "johndoe",
                "password": "SecurePass123!",
                "full_name": "John Doe"
            }
        }
    )
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    username: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=50,
        description="Unique username for the user",
        examples=["johndoe"]
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="User password (min 8 characters)",
        examples=["SecurePass123!"]
    )
    full_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's full name",
        examples=["John Doe"]
    )
    
    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username contains only alphanumeric characters and underscores."""
        if not v.replace("_", "").isalnum():
            raise ValueError("Username must contain only letters, numbers, and underscores")
        return v.lower()
    
    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password contains at least one uppercase, one lowercase, and one digit."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class LoginRequest(BaseModel):
    """Schema for user login requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }
    )
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    password: str = Field(
        ...,
        description="User password",
        examples=["SecurePass123!"]
    )


class TokenResponse(BaseModel):
    """Schema for authentication token responses."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }
    )
    
    access_token: str = Field(
        ...,
        description="JWT access token for authentication",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token for obtaining new access tokens",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    token_type: str = Field(
        default="bearer",
        description="Type of token",
        examples=["bearer"]
    )
    expires_in: int = Field(
        ...,
        description="Token expiration time in seconds",
        examples=[3600]
    )


class UserResponse(BaseModel):
    """Schema for user profile responses."""
    
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "user@example.com",
                "username": "johndoe",
                "full_name": "John Doe",
                "is_active": True,
                "is_verified": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "avatar_url": "https://example.com/avatars/user.jpg"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the user",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    username: Optional[str] = Field(
        default=None,
        description="User's username",
        examples=["johndoe"]
    )
    full_name: Optional[str] = Field(
        default=None,
        description="User's full name",
        examples=["John Doe"]
    )
    is_active: bool = Field(
        default=True,
        description="Whether the user account is active",
        examples=[True]
    )
    is_verified: bool = Field(
        default=True,
        description="Whether the user's email is verified",
        examples=[True]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the user was created",
        examples=["2024-01-15T10:30:00Z"]
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the user was last updated",
        examples=["2024-01-15T10:30:00Z"]
    )
    avatar_url: Optional[str] = Field(
        default=None,
        description="URL to user's avatar image",
        examples=["https://example.com/avatars/user.jpg"]
    )


class PasswordResetRequest(BaseModel):
    """Schema for password reset requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com"
            }
        }
    )
    
    email: EmailStr = Field(
        ...,
        description="Email address for password reset",
        examples=["user@example.com"]
    )


class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "token": "reset-token-123",
                "new_password": "NewSecurePass123!"
            }
        }
    )
    
    token: str = Field(
        ...,
        description="Password reset token",
        examples=["reset-token-123"]
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password",
        examples=["NewSecurePass123!"]
    )


class RefreshTokenRequest(BaseModel):
    """Schema for token refresh requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }
    )
    
    refresh_token: str = Field(
        ...,
        description="Refresh token to obtain new access token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
