"""
SynthAI Pro - Edit History Model
SQLAlchemy 2.0 model for undo/redo functionality on generated records.
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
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
    from app.models.dataset import GeneratedRecord


class EditAction(str, PyEnum):
    """Type of edit action performed."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    REGENERATE = "regenerate"
    APPROVE = "approve"
    REJECT = "reject"
    FLAG = "flag"
    BATCH_UPDATE = "batch_update"


class EditHistory(Base):
    """
    EditHistory model for tracking all changes to generated records.
    
    This enables undo/redo functionality and provides an audit trail
    of all modifications made to records.
    """
    __tablename__ = "edit_history"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign keys
    record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Edit information
    action: Mapped[EditAction] = mapped_column(
        Enum(EditAction, name="edit_action_enum"),
        nullable=False,
        index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Human-readable description of the edit",
    )

    # Data snapshots
    previous_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        doc="Record data before the edit",
    )
    new_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        doc="Record data after the edit",
    )
    diff: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        doc="Structured diff between previous and new data",
    )

    # Undo/Redo tracking
    is_undone: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )
    undone_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    undone_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # For redo chains
    parent_history_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("edit_history.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Previous edit in the chain (for redo)",
    )
    redo_history_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("edit_history.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Next edit in the chain (for redo)",
    )

    # Sequence number for ordering
    sequence_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Sequential number for ordering edits within a dataset",
    )

    # Metadata
    meta_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        name="metadata",
        nullable=True,
        default=dict,
        doc="Additional metadata about the edit",
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True,
        doc="IP address of the user who made the edit",
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(500),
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
    record: Mapped["GeneratedRecord"] = relationship(
        "GeneratedRecord",
        back_populates="edit_history",
        lazy="selectin",
        foreign_keys="EditHistory.record_id",
    )
    user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys="EditHistory.user_id",
        lazy="selectin",
    )
    undone_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys="EditHistory.undone_by",
        lazy="selectin",
    )
    parent_history: Mapped[Optional["EditHistory"]] = relationship(
        "EditHistory",
        remote_side="EditHistory.id",
        foreign_keys="EditHistory.parent_history_id",
        lazy="selectin",
    )
    redo_history: Mapped[Optional["EditHistory"]] = relationship(
        "EditHistory",
        remote_side="EditHistory.id",
        foreign_keys="EditHistory.redo_history_id",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<EditHistory(id={self.id}, record_id={self.record_id}, action={self.action}, is_undone={self.is_undone})>"

    def can_undo(self) -> bool:
        """Check if this edit can be undone."""
        return not self.is_undone and self.previous_data is not None

    def can_redo(self) -> bool:
        """Check if this edit can be redone."""
        return self.is_undone and self.new_data is not None
