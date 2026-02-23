"""
SynthAI Pro - pytest Configuration

Global fixtures and configuration for async testing.
"""

import asyncio
import os
import sys
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

# Add backend root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ==================== SQLite Compatibility Patches ====================
# Patch PostgreSQL-specific types so they work with SQLite in tests.
# Must happen BEFORE any app models are imported.

from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler
from sqlalchemy import JSON, Text, String


def _visit_jsonb(self, type_, **kw):
    return self.visit_JSON(JSON(), **kw)


def _visit_array(self, type_, **kw):
    return self.visit_JSON(JSON(), **kw)


def _visit_inet(self, type_, **kw):
    return self.visit_VARCHAR(String(45), **kw)


def _visit_uuid(self, type_, **kw):
    return self.visit_VARCHAR(String(36), **kw)


SQLiteTypeCompiler.visit_JSONB = _visit_jsonb  # type: ignore[attr-defined]
SQLiteTypeCompiler.visit_ARRAY = _visit_array  # type: ignore[attr-defined]
SQLiteTypeCompiler.visit_INET = _visit_inet    # type: ignore[attr-defined]
# UUID is usually handled but patch just in case
if not hasattr(SQLiteTypeCompiler, "visit_UUID"):
    SQLiteTypeCompiler.visit_UUID = _visit_uuid  # type: ignore[attr-defined]

# Patch pgvector Vector type if available
try:
    from pgvector.sqlalchemy import Vector as PGVector
    from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler as _STC

    def _visit_vector(self, type_, **kw):
        return "TEXT"

    _STC.visit_VECTOR = _visit_vector  # type: ignore[attr-defined]
except ImportError:
    pass

from app.main import app as main_app
from app.config import settings as app_settings
from app.database import Base, get_db
from app.core.security import create_access_token
from app.models.user import User

# ==================== Configuration ====================

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite+aiosqlite:///:memory:",
)


# ==================== Event Loop ====================

@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ==================== Database Fixtures ====================

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    # Use StaticPool for in-memory SQLite so all connections share the same DB.
    connect_args = {"check_same_thread": False}
    pool_kwargs: dict = (
        {"poolclass": StaticPool, "connect_args": connect_args}
        if TEST_DATABASE_URL.startswith("sqlite")
        else {"poolclass": NullPool}
    )
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, **pool_kwargs)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    async with async_session() as session:
        yield session


# ==================== Application Fixtures ====================

@pytest.fixture(scope="session")
def app() -> FastAPI:
    return main_app


@pytest_asyncio.fixture(scope="session")
async def async_client(app: FastAPI, db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def client(app: FastAPI, db_session: AsyncSession) -> Generator[TestClient, None, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# ==================== User Fixtures ====================

@pytest_asyncio.fixture(scope="session")
async def test_user(db_session: AsyncSession) -> User:
    from app.core.security import get_password_hash
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("TestPass123!"),
        full_name="Test User",
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="session")
async def test_admin(db_session: AsyncSession) -> User:
    from app.core.security import get_password_hash
    admin = User(
        email="admin@example.com",
        hashed_password=get_password_hash("AdminPass123!"),
        full_name="Admin User",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    return admin


# ==================== Authentication Fixtures ====================

@pytest.fixture(scope="session")
def user_token(test_user: User) -> str:
    return create_access_token({"sub": str(test_user.id), "email": test_user.email})


@pytest.fixture(scope="session")
def admin_token(test_admin: User) -> str:
    return create_access_token({"sub": str(test_admin.id), "email": test_admin.email})


@pytest.fixture(scope="session")
def auth_headers(user_token: str) -> dict:
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture(scope="session")
def admin_auth_headers(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


# ==================== Mock Fixtures ====================

@pytest.fixture
def mock_celery():
    with patch("app.tasks.celery_app.celery_app") as mock:
        mock.send_task = MagicMock(return_value=MagicMock(id="mock-task-id"))
        yield mock


@pytest.fixture
def mock_redis():
    with patch("app.core.cache.redis_client") as mock:
        mock.get = AsyncMock(return_value=None)
        mock.set = AsyncMock(return_value=True)
        mock.delete = AsyncMock(return_value=True)
        mock.exists = AsyncMock(return_value=0)
        yield mock


# ==================== Sample Data Fixtures ====================

@pytest.fixture
def sample_generation_data():
    return {
        "prompt": "Write a test sentence",
        "temperature": 0.7,
        "max_tokens": 100,
    }


@pytest.fixture
def sample_judge_evaluation_data():
    return {
        "content": "This is the content to be evaluated",
        "criteria": ["accuracy", "clarity", "relevance"],
    }


# ==================== Custom Markers ====================

def pytest_configure(config):
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")
    config.addinivalue_line("markers", "auth: marks tests as authentication tests")
    config.addinivalue_line("markers", "generate: marks tests as generation tests")
    config.addinivalue_line("markers", "judge: marks tests as judge tests")
