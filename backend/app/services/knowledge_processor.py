"""Compatibility facade — knowledge processor API used by app.api.knowledge."""

from app.services.rag_pipeline import (
    EMBEDDING_DIMENSION,
    RAGPipelineService,
    RetrievedChunk,
)

KnowledgeProcessorService = RAGPipelineService

__all__ = [
    "KnowledgeProcessorService",
    "RAGPipelineService",
    "RetrievedChunk",
    "EMBEDDING_DIMENSION",
]
