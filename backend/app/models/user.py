"""
SynthAI Pro - User Models
SQLAlchemy 2.0 models for user management, roles, and usage tracking.
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.dataset import Dataset, GenerationJob
    from app.models.template import Template
    from app.models.knowledge import KnowledgeSource
    from app.models.workspace import Workspace, WorkspaceMember


class AppRole(str, PyEnum):
    """Application role enumeration for user permissions."""
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class User(Base):
    """
    User model for authentication and profile management.
    
    Relationships:
        - user_roles: Associated organization roles
        - datasets: Owned datasets
        - templates: Created templates
        - knowledge_sources: Created knowledge sources
        - generation_jobs: Initiated generation jobs
        - usage: Usage statistics
    """
    __tablename__ = "users"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Authentication fields
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # Profile fields
    full_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    avatar_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    preferences: Mapped[Optional[dict]] = mapped_column(
        type_=Text,
        nullable=True,
        doc="JSON string of user preferences",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    onboarding_completed_steps: Mapped[Optional[dict]] = mapped_column(
        type_=Text,
        nullable=True,
        doc="JSON string of completed onboarding steps",
    )

    # Password reset
    password_reset_token: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    password_reset_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    user_roles: Mapped[List["UserRole"]] = relationship(
        "UserRole",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    datasets: Mapped[List["Dataset"]] = relationship(
        "Dataset",
        back_populates="owner",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    templates: Mapped[List["Template"]] = relationship(
        "Template",
        back_populates="created_by_user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    knowledge_sources: Mapped[List["KnowledgeSource"]] = relationship(
        "KnowledgeSource",
        back_populates="created_by_user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    generation_jobs: Mapped[List["GenerationJob"]] = relationship(
        "GenerationJob",
        back_populates="created_by_user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    usage: Mapped["UserUsage"] = relationship(
        "UserUsage",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    
    # Workspace relationships
    owned_workspaces: Mapped[List["Workspace"]] = relationship(
        "Workspace",
        back_populates="owner",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    workspace_memberships: Mapped[List["WorkspaceMember"]] = relationship(
        "WorkspaceMember",
        back_populates="user",
        foreign_keys="WorkspaceMember.user_id",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, is_active={self.is_active})>"


class UserRole(Base):
    """
    UserRole model for organization-level role assignments.
    
    This allows users to have different roles in different organizations.
    """
    __tablename__ = "user_roles"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign keys
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Role assignment
    role: Mapped[AppRole] = mapped_column(
        Enum(AppRole, name="app_role_enum"),
        default=AppRole.MEMBER,
        nullable=False,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="user_roles",
        lazy="selectin",
    )
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="user_roles",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<UserRole(user_id={self.user_id}, org_id={self.organization_id}, role={self.role})>"


class UserUsage(Base):
    """
    UserUsage model for tracking resource consumption and limits.
    
    Tracks API calls, storage, and generation quotas.
    """
    __tablename__ = "user_usage"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign key
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # API usage
    api_calls_total: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    api_calls_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    # Storage usage (in bytes)
    storage_used_bytes: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    storage_limit_bytes: Mapped[int] = mapped_column(
        Integer,
        default=1073741824,  # 1GB default
        nullable=False,
    )

    # Generation quotas
    records_generated_total: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    records_generated_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    records_limit_per_month: Mapped[int] = mapped_column(
        Integer,
        default=10000,
        nullable=False,
    )

    # Billing period tracking
    current_period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    current_period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="usage",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<UserUsage(user_id={self.user_id}, api_calls={self.api_calls_total}, storage={self.storage_used_bytes})>"


# Organization model (referenced by UserRole, minimal implementation)
class Organization(Base):
    """
    Organization model for multi-tenancy support.
    """
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user_roles: Mapped[List["UserRole"]] = relationship(
        "UserRole",
        back_populates="organization",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name})>"
