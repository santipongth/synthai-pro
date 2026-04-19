"""
SynthAI Pro - Knowledge Models
SQLAlchemy 2.0 models for knowledge sources and vector embeddings.

Requires pgvector extension for PostgreSQL:
    CREATE EXTENSION IF NOT EXISTS vector;
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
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

# Import pgvector's Vector type
try:
    from pgvector.sqlalchemy import Vector
    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False
    # Fallback for type checking without pgvector installed
    class Vector:
        def __init__(self, dimensions: int):
            self.dimensions = dimensions


class KnowledgeSource(Base):
    """
    KnowledgeSource model for managing knowledge bases.
    
    A knowledge source represents a collection of documents or
    information that can be used for RAG (Retrieval Augmented Generation).
    """
    __tablename__ = "knowledge_sources"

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

    # Source configuration
    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="documents",
        doc="Type: documents, url, database, api, etc.",
    )
    source_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        doc="Configuration for the source (URLs, credentials, etc.)",
    )

    # Processing configuration
    chunk_size: Mapped[int] = mapped_column(
        Integer,
        default=1000,
        nullable=False,
        doc="Number of tokens per chunk",
    )
    chunk_overlap: Mapped[int] = mapped_column(
        Integer,
        default=200,
        nullable=False,
        doc="Overlap between chunks in tokens",
    )
    embedding_model: Mapped[str] = mapped_column(
        String(100),
        default="text-embedding-3-large",
        nullable=False,
        doc="Model used for embeddings",
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )
    processing_status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False,
        doc="pending, processing, completed, error",
    )

    # Statistics
    total_chunks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    total_documents: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    total_size_bytes: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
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

    # Visibility
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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
    last_processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    # Relationships
    created_by_user: Mapped["User"] = relationship(
        "User",
        back_populates="knowledge_sources",
        lazy="selectin",
    )
    chunks: Mapped[List["KnowledgeChunk"]] = relationship(
        "KnowledgeChunk",
        back_populates="knowledge_source",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<KnowledgeSource(id={self.id}, name={self.name}, chunks={self.total_chunks})>"


class KnowledgeChunk(Base):
    """
    KnowledgeChunk model for vector-embedded text chunks.
    
    Each chunk represents a segment of text from a knowledge source
    with its vector embedding for semantic search.
    
    Note: Requires pgvector extension with Vector(768) for embeddings.
    """
    __tablename__ = "knowledge_chunks"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Foreign key
    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("knowledge_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Content
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="The actual text content of the chunk",
    )
    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        doc="SHA-256 hash of content for deduplication",
    )

    # Vector embedding (768 dimensions for text-embedding-3-large)
    # Using pgvector's Vector type
    embedding: Mapped[Optional[List[float]]] = mapped_column(
        Vector(768) if PGVECTOR_AVAILABLE else JSON,
        nullable=True,
        doc="Vector embedding for semantic search",
    )

    # Source metadata
    source_document: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Original document name/path",
    )
    source_uri: Mapped[Optional[str]] = mapped_column(
        String(1000),
        nullable=True,
        doc="URI to the original document",
    )
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Index of this chunk within the document",
    )

    # Position tracking
    start_position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Character position where chunk starts",
    )
    end_position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Character position where chunk ends",
    )

    # Additional metadata
    meta_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        name="metadata",
        nullable=True,
        default=dict,
        doc="Additional metadata (headers, tags, etc.)",
    )

    # Token counts
    token_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    char_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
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
    knowledge_source: Mapped["KnowledgeSource"] = relationship(
        "KnowledgeSource",
        back_populates="chunks",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<KnowledgeChunk(id={self.id}, source_id={self.knowledge_source_id}, index={self.chunk_index})>"

    # HNSW vector index created via Alembic migration when pgvector is available
