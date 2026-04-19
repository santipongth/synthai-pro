"""
SynthAI Pro - Template Model
SQLAlchemy 2.0 model for data generation templates.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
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
    from app.models.dataset import Dataset


class Template(Base):
    """
    Template model for defining data generation schemas and prompts.
    
    Templates define the structure of generated data, including
    field definitions, constraints, and generation prompts.
    """
    __tablename__ = "templates"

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

    # Template configuration
    schema_definition: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        doc="JSON Schema defining the data structure",
    )
    field_definitions: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        doc="Detailed field definitions with types, constraints, etc.",
    )

    # Prompts
    system_prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="You are a helpful assistant that generates synthetic data.",
        doc="System prompt for the LLM",
    )
    user_prompt_template: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Template for the user prompt with placeholders",
    )
    few_shot_examples: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        default=list,
        doc="Few-shot examples for in-context learning",
    )

    # Constraints and validation
    constraints: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="Validation constraints for generated data",
    )
    validation_rules: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="Custom validation rules",
    )

    # Categorization
    category: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )
    tags: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        default=list,
    )

    # Visibility and sharing
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="System templates cannot be deleted or modified by users",
    )

    # Usage statistics
    usage_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    average_quality_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # Foreign keys
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    parent_template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="For template versioning/forking",
    )

    # Version control
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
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
    created_by_user: Mapped["User"] = relationship(
        "User",
        back_populates="templates",
        lazy="selectin",
    )
    datasets: Mapped[List["Dataset"]] = relationship(
        "Dataset",
        back_populates="template",
        lazy="selectin",
    )
    parent_template: Mapped[Optional["Template"]] = relationship(
        "Template",
        remote_side="Template.id",
        lazy="selectin",
    )
    child_templates: Mapped[List["Template"]] = relationship(
        "Template",
        back_populates="parent_template",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Template(id={self.id}, name={self.name}, category={self.category})>"
