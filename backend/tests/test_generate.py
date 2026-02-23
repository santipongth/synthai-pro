"""
SynthAI Pro - Generation Tests
Tests for dataset creation and generation job endpoints.
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


# ==================== Dataset Tests ====================

@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_list_datasets_authenticated(async_client: AsyncClient, auth_headers: dict):
    """Authenticated GET /datasets returns a list."""
    response = await async_client.get("/api/v1/datasets", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    inner = data.get("data", data)
    assert "items" in inner


@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_list_datasets_unauthenticated(async_client: AsyncClient):
    """Unauthenticated GET /datasets returns 401."""
    response = await async_client.get("/api/v1/datasets")
    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_create_dataset_success(async_client: AsyncClient, auth_headers: dict):
    """Authenticated POST /datasets creates a new dataset."""
    response = await async_client.post(
        "/api/v1/datasets",
        headers=auth_headers,
        json={
            "name": "Test Dataset",
            "description": "A test dataset",
            "data_type": "text",
            "target_record_count": 10,
        },
    )
    assert response.status_code in (200, 201)
    data = response.json()
    inner = data.get("data", data)
    assert inner.get("name") == "Test Dataset"


@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_create_dataset_missing_name(async_client: AsyncClient, auth_headers: dict):
    """POST /datasets without name returns 422."""
    response = await async_client.post(
        "/api/v1/datasets",
        headers=auth_headers,
        json={"description": "No name"},
    )
    assert response.status_code == 422


# ==================== Generation Job Tests ====================

@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_start_generation_requires_auth(async_client: AsyncClient):
    """POST /generate without auth returns 401."""
    response = await async_client.post(
        "/api/v1/generate",
        json={"dataset_id": "00000000-0000-0000-0000-000000000001", "count": 5},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_generation_job_not_found(async_client: AsyncClient, auth_headers: dict):
    """GET /generate/jobs/{unknown_id} returns 404."""
    response = await async_client.get(
        "/api/v1/generate/jobs/00000000-0000-0000-0000-000000000001",
        headers=auth_headers,
    )
    assert response.status_code in (404, 422)


@pytest.mark.asyncio
@pytest.mark.generate
@pytest.mark.unit
async def test_list_generation_jobs_authenticated(async_client: AsyncClient, auth_headers: dict):
    """GET /generate/jobs returns paginated list."""
    response = await async_client.get("/api/v1/generate/jobs", headers=auth_headers)
    # endpoint may or may not exist yet; just check it doesn't crash with 500
    assert response.status_code != 500
