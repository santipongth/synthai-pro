"""
SynthAI Pro - Judge / Review Tests
Tests for LLM Judge evaluation and review endpoints.
"""

import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient

from app.models.user import User


# ==================== Review Stats Tests ====================

@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_review_stats_requires_auth(async_client: AsyncClient):
    """GET /review/stats without auth returns 401."""
    response = await async_client.get("/api/v1/review/stats/overview")
    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_review_stats_authenticated(async_client: AsyncClient, auth_headers: dict):
    """GET /review/stats/overview returns stats for authenticated user."""
    response = await async_client.get("/api/v1/review/stats/overview", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data.get("success") is True


# ==================== Review Queue Tests ====================

@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_review_queue_authenticated(async_client: AsyncClient, auth_headers: dict):
    """GET /review returns paginated list."""
    response = await async_client.get("/api/v1/review", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    inner = data.get("data", data)
    assert "items" in inner


@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_review_record_not_found(async_client: AsyncClient, auth_headers: dict):
    """PATCH /review/{unknown_id} returns 404."""
    response = await async_client.patch(
        "/api/v1/review/00000000-0000-0000-0000-000000000001",
        headers=auth_headers,
        json={"action": "approve"},
    )
    assert response.status_code in (404, 422)


# ==================== Judge Endpoint Tests ====================

@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_judge_evaluate_requires_auth(async_client: AsyncClient):
    """POST /judge without auth returns 401."""
    response = await async_client.post(
        "/api/v1/judge",
        json={"record_id": "00000000-0000-0000-0000-000000000001"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.judge
@pytest.mark.unit
async def test_judge_batch_requires_auth(async_client: AsyncClient):
    """POST /judge/batch without auth returns 401."""
    response = await async_client.post(
        "/api/v1/judge/batch",
        json={"dataset_id": "00000000-0000-0000-0000-000000000001"},
    )
    assert response.status_code == 401
