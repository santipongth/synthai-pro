"""
SynthAI Pro - Generation Model
SQLAlchemy 2.0 model for tracking AI generation jobs.
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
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
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class GenerationStatus(str, PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class GenerationType(str, PyEnum):
    SINGLE = "single"
    BATCH = "batch"


class Generation(Base):
    """
    Generation model for tracking individual AI generation requests.
    """
    __tablename__ = "generations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        Enum(GenerationStatus, name="generation_status_enum"),
        default=GenerationStatus.PENDING,
        nullable=False,
        index=True,
    )

    generation_type: Mapped[str] = mapped_column(
        Enum(GenerationType, name="generation_type_enum"),
        default=GenerationType.SINGLE,
        nullable=False,
    )

    result: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    progress: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=func.now(),
    )

    def __repr__(self) -> str:
        return f"<Generation(id={self.id}, status={self.status})>"


class GenerationRecord(Base):
    """
    GenerationRecord model for tracking individual LLM generation requests.
    Used by the /generate endpoint for storing generation history and review workflow.
    """
    __tablename__ = "generation_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True, index=True)
    prompt = Column(Text, nullable=False)
    models_used = Column(JSON, nullable=True)
    temperature = Column(Float, nullable=True)
    max_tokens = Column(Integer, nullable=True)
    responses = Column(JSON, nullable=True)
    status = Column(String(50), default="pending", nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)

    # Stage 1: LLM Council results
    selected_content = Column(Text, nullable=True)
    consensus_level = Column(String(20), nullable=True)   # high | partial | none
    consensus_score = Column(Float, nullable=True)
    synthesis_used = Column(Boolean, nullable=True)

    # Stage 2: LLM Judge results
    judge_score = Column(Float, nullable=True)
    judge_decision = Column(String(50), nullable=True)    # auto_approve | hitl_review | priority_review | auto_reject
    judge_metadata = Column(JSON, nullable=True)

    # Review workflow
    review_status = Column(String(50), nullable=True, index=True)  # approved | pending | rejected

    def __repr__(self) -> str:
        return f"<GenerationRecord(id={self.id}, user_id={self.user_id}, status={self.status})>"
