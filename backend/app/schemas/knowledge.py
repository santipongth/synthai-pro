"""
Knowledge Source schemas for SynthAI Pro.

Pydantic v2 schemas for managing knowledge sources, chunks, processing,
and semantic search for RAG-based generation.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class KnowledgeSourceType(str, Enum):
    DOCUMENTS = "documents"
    DOCUMENT = "document"
    URL = "url"
    DATABASE = "database"
    API = "api"
    CODEBASE = "codebase"


class KnowledgeSourceStatus(str, Enum):
    """Processing status — matches KnowledgeSource.processing_status values."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class ChunkingStrategy(str, Enum):
    """Chunking strategy. Only FIXED_SIZE is wired; reserved for future strategies."""
    FIXED_SIZE = "fixed_size"
    SEMANTIC = "semantic"
    PARAGRAPH = "paragraph"
    RECURSIVE = "recursive"


class KnowledgeSourceCreate(BaseModel):
    """Schema for creating a new knowledge source."""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    source_type: str = Field(default="documents", max_length=50)
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)
    embedding_model: str = Field(default="text-embedding-3-small", max_length=100)
    is_public: bool = Field(default=False)
    tags: Optional[List[str]] = Field(default=None)

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        return [t.strip().lower() for t in v if t.strip()]


class KnowledgeSourceResponse(BaseModel):
    """Schema for KnowledgeSource ORM responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    source_type: str
    source_config: Optional[Dict[str, Any]] = None
    chunk_size: int
    chunk_overlap: int
    embedding_model: str
    is_active: bool
    processing_status: str
    total_chunks: int
    total_documents: int
    total_size_bytes: int
    created_by: UUID
    organization_id: Optional[UUID] = None
    is_public: bool
    created_at: datetime
    updated_at: datetime
    last_processed_at: Optional[datetime] = None


class KnowledgeSourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    chunk_size: Optional[int] = Field(default=None, ge=100, le=10000)
    chunk_overlap: Optional[int] = Field(default=None, ge=0, le=1000)
    embedding_model: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None
    is_public: Optional[bool] = None


class KnowledgeChunkResponse(BaseModel):
    """Schema for KnowledgeChunk ORM responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    knowledge_source_id: UUID
    content: str
    content_hash: str
    source_document: Optional[str] = None
    source_uri: Optional[str] = None
    chunk_index: int
    start_position: int
    end_position: int
    token_count: int
    char_count: int
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="meta_data",
    )
    created_at: datetime


class KnowledgeProcessRequest(BaseModel):
    """Per-call processing overrides; otherwise the source's stored values are used."""

    chunk_size: Optional[int] = Field(default=None, ge=100, le=10000)
    chunk_overlap: Optional[int] = Field(default=None, ge=0, le=1000)
    embedding_model: Optional[str] = Field(default=None, max_length=100)


class KnowledgeProcessResponse(BaseModel):
    source_id: UUID
    status: str
    chunk_count: int
    char_count: int
    processed_at: datetime
    embedding_model: str
    processing_time_ms: float


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    source_ids: Optional[List[UUID]] = Field(default=None)
    top_k: int = Field(default=5, ge=1, le=50)
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)


class KnowledgeSearchResult(BaseModel):
    chunk_id: UUID
    knowledge_source_id: UUID
    source_name: str
    content: str
    chunk_index: int
    score: float = Field(..., ge=0.0, le=1.0)
    source_document: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: List[KnowledgeSearchResult]
    total_results: int = Field(..., ge=0)


class KnowledgeSourceListResponse(BaseModel):
    items: List[KnowledgeSourceResponse]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)
    pages: int = Field(..., ge=0)
