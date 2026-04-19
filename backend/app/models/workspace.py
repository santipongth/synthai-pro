"""
Workspace and Collaboration Models
"""
import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, Integer, BigInteger, Date, ARRAY, JSON, Enum as SQLEnum, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.dataset import Dataset


class WorkspaceRole(str, enum.Enum):
    """Workspace member roles"""
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class Workspace(Base):
    """Multi-tenant workspace for team collaboration"""
    __tablename__ = "workspaces"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Owner reference
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Settings
    settings: Mapped[dict] = mapped_column(JSONB, default={
        "allow_public_datasets": False,
        "default_language": "th",
        "auto_review_threshold": 80,
        "retention_days": 90
    })

    # LLM judge weight configuration
    judge_config: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        default=None,
        doc="LLM judge weights: {dimension_weights: {accuracy:0.3,...}, auto_approve_threshold:0.75}",
    )

    plan_id: Mapped[str] = mapped_column(String(100), default="free")
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="owned_workspaces")
    members: Mapped[List["WorkspaceMember"]] = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
    datasets: Mapped[List["Dataset"]] = relationship("Dataset", back_populates="workspace")
    webhooks: Mapped[List["Webhook"]] = relationship("Webhook", back_populates="workspace", cascade="all, delete-orphan")
    api_keys: Mapped[List["ApiKey"]] = relationship("ApiKey", back_populates="workspace", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Workspace(id={self.id}, name={self.name}, slug={self.slug})>"
    
    @property
    def member_count(self) -> int:
        return len(self.members)
    
    @property
    def is_premium(self) -> bool:
        return self.plan_id in ["pro", "enterprise"]


class WorkspaceMember(Base):
    """Workspace membership with role-based access"""
    __tablename__ = "workspace_members"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[WorkspaceRole] = mapped_column(SQLEnum(WorkspaceRole, name="workspace_role"), default=WorkspaceRole.VIEWER)
    
    # Invitation tracking
    invited_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    invited_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Unique constraint
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),
    )
    
    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="members")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], back_populates="workspace_memberships")
    inviter: Mapped[Optional["User"]] = relationship("User", foreign_keys=[invited_by])
    
    def __repr__(self) -> str:
        return f"<WorkspaceMember(workspace={self.workspace_id}, user={self.user_id}, role={self.role})>"
    
    def has_permission(self, permission: str) -> bool:
        """Check if member has specific permission"""
        permissions_map = {
            WorkspaceRole.OWNER: ["all"],
            WorkspaceRole.ADMIN: ["read", "write", "delete", "manage_members", "manage_settings"],
            WorkspaceRole.EDITOR: ["read", "write", "generate"],
            WorkspaceRole.VIEWER: ["read"]
        }
        member_perms = permissions_map.get(self.role, [])
        return "all" in member_perms or permission in member_perms


class Webhook(Base):
    """Webhook configuration for external integrations"""
    __tablename__ = "webhooks"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    events: Mapped[List[str]] = mapped_column(ARRAY(String), default=[])
    secret: Mapped[str] = mapped_column(String(255), nullable=False)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="webhooks")
    deliveries: Mapped[List["WebhookDelivery"]] = relationship("WebhookDelivery", back_populates="webhook", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Webhook(id={self.id}, name={self.name}, url={self.url[:50]}...)>"


class WebhookDelivery(Base):
    """Webhook delivery attempts tracking"""
    __tablename__ = "webhook_deliveries"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    webhook_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("webhooks.id", ondelete="CASCADE"), nullable=False, index=True)
    
    event: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, default={})
    
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, success, failed
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    webhook: Mapped["Webhook"] = relationship("Webhook", back_populates="deliveries")
    
    def __repr__(self) -> str:
        return f"<WebhookDelivery(id={self.id}, webhook={self.webhook_id}, status={self.status})>"


class ApiKey(Base):
    """API keys for programmatic access"""
    __tablename__ = "api_keys"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    
    permissions: Mapped[List[str]] = mapped_column(ARRAY(String), default=["read"])
    rate_limit: Mapped[int] = mapped_column(Integer, default=1000)
    allowed_ips: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        doc="Optional list of allowed IP addresses / CIDR ranges",
    )

    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="api_keys")
    creator: Mapped["User"] = relationship("User")
    
    def __repr__(self) -> str:
        return f"<ApiKey(id={self.id}, name={self.name}, prefix={self.key_prefix})>"
    
    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at


class QualityReport(Base):
    """Data quality analysis reports"""
    __tablename__ = "quality_reports"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 0-100
    dimensions: Mapped[dict] = mapped_column(JSONB, nullable=False)  # completeness, consistency, etc.
    comparisons: Mapped[dict] = mapped_column(JSONB, default={})
    
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self) -> str:
        return f"<QualityReport(dataset={self.dataset_id}, score={self.overall_score})>"


class TemplateVisibility(str, enum.Enum):
    """Template visibility levels"""
    PRIVATE = "private"
    WORKSPACE = "workspace"
    PUBLIC = "public"


class TemplateCategory(str, enum.Enum):
    """Template categories"""
    GENERAL = "general"
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    LEGAL = "legal"
    ECOMMERCE = "ecommerce"
    EDUCATION = "education"
    HR = "hr"
    CODE = "code"
    NER = "ner"
    SENTIMENT = "sentiment"
    QA = "qa"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"


class DataTemplate(Base):
    """Reusable data generation templates"""
    __tablename__ = "data_templates"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[TemplateCategory] = mapped_column(SQLEnum(TemplateCategory, name="template_category"), default=TemplateCategory.GENERAL)
    
    # Template content
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    schema_definition: Mapped[dict] = mapped_column(JSONB, nullable=False)
    few_shot_examples: Mapped[list] = mapped_column(JSONB, default=[])
    
    # Configuration
    default_model: Mapped[str] = mapped_column(String(100), default="gpt-4o")
    default_language: Mapped[str] = mapped_column(String(10), default="th")
    
    # Visibility
    visibility: Mapped[TemplateVisibility] = mapped_column(SQLEnum(TemplateVisibility, name="template_visibility"), default=TemplateVisibility.PRIVATE)
    workspace_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Stats
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    average_quality_score: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    workspace: Mapped[Optional["Workspace"]] = relationship("Workspace")
    creator: Mapped["User"] = relationship("User")
    
    def __repr__(self) -> str:
        return f"<DataTemplate(id={self.id}, name={self.name}, category={self.category})>"


class WorkspaceModelConfig(Base):
    """Custom LLM provider configuration per workspace."""
    __tablename__ = "workspace_model_configs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    provider_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        doc="openai | azure_openai | anthropic | ollama | together_ai",
    )
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    api_key_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace")
    creator: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<WorkspaceModelConfig(provider={self.provider_type}, model={self.model_name})>"


class OAuthAccount(Base):
    """OAuth2 / OIDC social login accounts linked to users."""
    __tablename__ = "oauth_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True, doc="google | github | microsoft")
    provider_user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    provider_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    access_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("provider", "provider_user_id", name="uq_oauth_provider_user"),
    )

    # Relationships
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<OAuthAccount(provider={self.provider}, user={self.user_id})>"
