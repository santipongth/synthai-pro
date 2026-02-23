"""
SynthAI Pro - Authentication Tests
Tests for register, login, token refresh, and user endpoints.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


# ==================== Registration Tests ====================

@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_register_user_success(async_client: AsyncClient):
    """Test successful user registration."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser_test@example.com",
            "password": "SecurePass123!",
            "full_name": "New User",
        },
    )

    assert response.status_code == 201 or response.status_code == 200
    data = response.json()
    # ResponseBase wrapper: {success, message, data}
    inner = data.get("data", data)
    assert inner.get("email") == "newuser_test@example.com"
    assert "hashed_password" not in inner
    assert "password" not in inner


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_register_duplicate_email(async_client: AsyncClient, test_user: User):
    """Test registration with duplicate email returns 400."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": test_user.email,
            "password": "SecurePass123!",
            "full_name": "Duplicate",
        },
    )

    assert response.status_code == 400


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_register_invalid_email(async_client: AsyncClient):
    """Test registration with invalid email format returns 422."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "SecurePass123!",
        },
    )

    assert response.status_code == 422


# ==================== Login Tests ====================

@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_login_success(async_client: AsyncClient, test_user: User):
    """Test successful login returns JWT tokens."""
    response = await async_client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "TestPass123!"},
    )

    assert response.status_code == 200
    data = response.json()
    inner = data.get("data", data)
    assert "access_token" in inner
    assert "refresh_token" in inner
    assert inner.get("token_type", "").lower() == "bearer"


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_login_wrong_password(async_client: AsyncClient, test_user: User):
    """Test login with wrong password returns 401."""
    response = await async_client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "WrongPassword!"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_login_nonexistent_user(async_client: AsyncClient):
    """Test login with non-existent email returns 401."""
    response = await async_client.post(
        "/api/v1/auth/login",
        data={"username": "ghost@example.com", "password": "SomePass123!"},
    )

    assert response.status_code == 401


# ==================== Protected Route Tests ====================

@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_get_me_authenticated(async_client: AsyncClient, auth_headers: dict):
    """Test that /users/me returns user data for authenticated request."""
    response = await async_client.get("/api/v1/users/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    inner = data.get("data", data)
    assert "email" in inner


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_get_me_unauthenticated(async_client: AsyncClient):
    """Test that /users/me returns 401 without a token."""
    response = await async_client.get("/api/v1/users/me")

    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.auth
@pytest.mark.unit
async def test_get_me_invalid_token(async_client: AsyncClient):
    """Test that /users/me returns 401 with an invalid token."""
    response = await async_client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer this.is.not.valid"},
    )

    assert response.status_code == 401
