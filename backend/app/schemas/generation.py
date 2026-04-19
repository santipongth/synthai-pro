"""
Generation schemas for SynthAI Pro.

Pydantic schemas for the /generate endpoint - LLM Council generation,
history, and quota tracking.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Schema for synthetic data generation requests."""
    prompt: str = Field(..., min_length=1, description="Prompt for data generation")
    dataset_id: Optional[UUID] = Field(default=None, description="Optional dataset to associate with")
    models: Optional[List[str]] = Field(default=None, description="LLM models to use")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: int = Field(default=2000, ge=1, le=8192, description="Max tokens to generate")
    context: Optional[str] = Field(default=None, description="Additional context for generation")
    knowledge_source_ids: Optional[List[UUID]] = Field(
        default=None,
        description="Knowledge source IDs to ground generation via RAG retrieval",
    )
    rag_top_k: int = Field(default=5, ge=1, le=20, description="Top-K chunks to retrieve when RAG is active")
    rag_min_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Minimum cosine-similarity score for RAG chunks")


class LLMResponse(BaseModel):
    """Schema for a single LLM response from the council."""
    model_name: str = Field(..., description="Name of the model that generated this response")
    content: str = Field(..., description="Generated content")
    tokens_used: Optional[int] = Field(default=None, description="Tokens consumed")
    latency_ms: Optional[float] = Field(default=None, description="Response latency in ms")
    status: str = Field(default="success", description="Response status")


class GenerateResponse(BaseModel):
    """Schema for generation response (Stage 1 Council + Stage 2 Judge)."""
    record_id: UUID = Field(..., description="ID of the created GenerationRecord")
    prompt: str = Field(..., description="Original prompt used")
    responses: List[LLMResponse] = Field(..., description="Responses from each LLM in the council")
    generated_at: datetime = Field(..., description="Timestamp of generation")
    remaining_quota: int = Field(..., description="Remaining daily quota for this user")

    # ── Stage 1: LLM Council ──────────────────────────────────────────────
    consensus_level: Optional[str] = Field(None, description="high | partial | none")
    consensus_score: Optional[float] = Field(None, description="Consensus score 0-1")
    selected_response: Optional[str] = Field(None, description="Final synthesized response")
    selected_agent: Optional[str] = Field(None, description="Agent that produced / synthesized")
    synthesis_used: Optional[bool] = Field(None, description="Whether speaker synthesis was used")

    # ── Stage 2: LLM Judge ────────────────────────────────────────────────
    judge_score: Optional[float] = Field(None, description="Overall judge score 0-100")
    judge_decision: Optional[str] = Field(None, description="auto_approve | hitl_review | priority_review | auto_reject")
    judge_decision_label: Optional[str] = Field(None, description="Human-readable decision label")
    judge_dimensions: Optional[List[Dict[str, Any]]] = Field(None, description="Per-dimension scores")

    # ── RAG (optional) ────────────────────────────────────────────────────
    rag_used: bool = Field(default=False, description="Whether RAG context was injected")
    rag_chunks: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Retrieved chunk citations: chunk_id, source_name, score, chunk_index",
    )


class GenerationRecordResponse(BaseModel):
    """Schema for GenerationRecord responses."""
    model_config = {"from_attributes": True}

    id: UUID
    user_id: UUID
    dataset_id: Optional[UUID] = None
    prompt: str
    models_used: Optional[List[str]] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    responses: Optional[List[Dict[str, Any]]] = None
    status: str
    error_message: Optional[str] = None
    created_at: datetime
