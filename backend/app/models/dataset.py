"""
SynthAI Pro - Dataset Models
SQLAlchemy 2.0 models for datasets, generated records, and generation jobs.
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.template import Template
    from app.models.workspace import Workspace


class DatasetStatus(str, PyEnum):
    """Dataset status enumeration."""
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    PROCESSING = "processing"
    ERROR = "error"


class GenerationQuality(str, PyEnum):
    """Generation quality level enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    PREMIUM = "premium"


class ReviewStatus(str, PyEnum):
    """Record review status enumeration."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FLAGGED = "flagged"


class Dataset(Base):
    """
    Dataset model for organizing synthetic data generation.
    
    A dataset contains multiple generated records and is associated
    with a template that defines the data structure.
    """
    __tablename__ = "datasets"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Basic info
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Status and configuration
    status: Mapped[DatasetStatus] = mapped_column(
        Enum(DatasetStatus, name="dataset_status_enum"),
        default=DatasetStatus.DRAFT,
        nullable=False,
        index=True,
    )
    target_record_count: Mapped[int] = mapped_column(
        Integer,
        default=100,
        nullable=False,
    )
    quality_level: Mapped[GenerationQuality] = mapped_column(
        Enum(GenerationQuality, name="generation_quality_enum"),
        default=GenerationQuality.MEDIUM,
        nullable=False,
    )

    # Foreign keys
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Generation configuration (stored as JSON)
    generation_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="JSON configuration for generation parameters",
    )

    # Per-dataset judge rubric override (T3 #15). When null, falls back to
    # workspace-level judge_config or built-in 5-dimension defaults.
    judge_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        doc="Custom judge dimensions, weights, and thresholds for this dataset",
    )

    # Statistics
    records_generated: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    records_approved: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    records_rejected: Mapped[int] = mapped_column(
        Integer,
        default=0,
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
    generated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        "User",
        back_populates="datasets",
        lazy="selectin",
    )
    workspace: Mapped[Optional["Workspace"]] = relationship(
        "Workspace",
        back_populates="datasets",
        lazy="selectin",
    )
    template: Mapped[Optional["Template"]] = relationship(
        "Template",
        back_populates="datasets",
        lazy="selectin",
    )
    records: Mapped[List["GeneratedRecord"]] = relationship(
        "GeneratedRecord",
        back_populates="dataset",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="GeneratedRecord.created_at",
    )
    generation_jobs: Mapped[List["GenerationJob"]] = relationship(
        "GenerationJob",
        back_populates="dataset",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="GenerationJob.created_at.desc()",
    )

    def __repr__(self) -> str:
        return f"<Dataset(id={self.id}, name={self.name}, status={self.status})>"


class GeneratedRecord(Base):
    """
    GeneratedRecord model for individual synthetic data records.
    
    Each record represents a single generated data point with its
    content, quality score, and review status.
    """
    __tablename__ = "generated_records"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign key
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Record content
    data: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        doc="The generated record data as JSON",
    )
    raw_output: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Raw LLM output before parsing",
    )

    # Quality metrics
    quality_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        doc="Quality score from 0.0 to 1.0",
    )
    confidence_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        doc="Model confidence score from 0.0 to 1.0",
    )

    # Review status
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status_enum"),
        default=ReviewStatus.PENDING,
        nullable=False,
        index=True,
    )
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    review_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Generation metadata
    generation_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generation_jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    meta_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        name="metadata",
        nullable=True,
        default=dict,
        doc="Generation metadata (model used, tokens, etc.)",
    )

    # Version control
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )
    parent_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Deduplication
    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )
    duplicate_of_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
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
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    # Relationships
    dataset: Mapped["Dataset"] = relationship(
        "Dataset",
        back_populates="records",
        lazy="selectin",
    )
    generation_job: Mapped[Optional["GenerationJob"]] = relationship(
        "GenerationJob",
        back_populates="records",
        lazy="selectin",
    )
    parent_record: Mapped[Optional["GeneratedRecord"]] = relationship(
        "GeneratedRecord",
        foreign_keys="GeneratedRecord.parent_record_id",
        remote_side="GeneratedRecord.id",
        lazy="selectin",
    )
    edit_history: Mapped[List["EditHistory"]] = relationship(
        "EditHistory",
        back_populates="record",
        cascade="all, delete-orphan",
        lazy="selectin",
        foreign_keys="EditHistory.record_id",
    )

    def __repr__(self) -> str:
        return f"<GeneratedRecord(id={self.id}, dataset_id={self.dataset_id}, status={self.review_status})>"


class GenerationJob(Base):
    """
    GenerationJob model for tracking batch generation processes.
    
    A job represents a single generation run with its parameters,
    progress, and results.
    """
    __tablename__ = "generation_jobs"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign keys
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Job configuration
    target_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    quality_level: Mapped[GenerationQuality] = mapped_column(
        Enum(GenerationQuality, name="generation_quality_enum"),
        nullable=False,
    )
    prompt_template: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    generation_params: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="Generation parameters (temperature, max_tokens, etc.)",
    )

    # Progress tracking
    status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False,
        index=True,
    )
    records_generated: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    records_failed: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    progress_percentage: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    error_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    # Cost tracking
    estimated_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    actual_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    estimated_cost: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    actual_cost: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    # Timing
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    estimated_completion: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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
    dataset: Mapped["Dataset"] = relationship(
        "Dataset",
        back_populates="generation_jobs",
        lazy="selectin",
    )
    created_by_user: Mapped["User"] = relationship(
        "User",
        back_populates="generation_jobs",
        lazy="selectin",
    )
    records: Mapped[List["GeneratedRecord"]] = relationship(
        "GeneratedRecord",
        back_populates="generation_job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<GenerationJob(id={self.id}, dataset_id={self.dataset_id}, status={self.status})>"
