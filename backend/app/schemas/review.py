"""
Review and Edit History schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for reviewing generated data,
managing edits, and tracking edit history.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus(str, Enum):
    """Status of a review item."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FLAGGED = "flagged"
    EDITED = "edited"


class ReviewAction(str, Enum):
    """Actions that can be taken during review."""
    APPROVE = "approve"
    REJECT = "reject"
    FLAG = "flag"
    EDIT = "edit"
    SKIP = "skip"


class ReviewRequest(BaseModel):
    """Schema for submitting a review."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sample_id": "550e8400-e29b-41d4-a716-446655440000",
                "action": "approve",
                "comment": "Good quality sample",
                "edited_data": None,
                "quality_score": 0.95,
                "tags": ["high-quality", "diverse"]
            }
        }
    )
    
    sample_id: UUID = Field(
        ...,
        description="ID of the sample being reviewed",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    action: ReviewAction = Field(
        ...,
        description="Review action taken",
        examples=["approve"]
    )
    comment: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Optional comment about the review",
        examples=["Good quality sample"]
    )
    edited_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Edited data if action is 'edit'",
        examples=[{"instruction": "Updated instruction", "output": "Updated output"}]
    )
    quality_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Quality rating (0-1)",
        examples=[0.95]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Tags to associate with the review",
        examples=[["high-quality", "diverse"]]
    )


class ReviewResponse(BaseModel):
    """Schema for review response."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440001",
                "sample_id": "550e8400-e29b-41d4-a716-446655440000",
                "dataset_id": "550e8400-e29b-41d4-a716-446655440002",
                "reviewer_id": "550e8400-e29b-41d4-a716-446655440003",
                "action": "approve",
                "status": "approved",
                "comment": "Good quality sample",
                "original_data": {
                    "instruction": "What is AI?",
                    "output": "AI is artificial intelligence..."
                },
                "edited_data": None,
                "quality_score": 0.95,
                "tags": ["high-quality"],
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the review",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    sample_id: UUID = Field(
        ...,
        description="ID of the reviewed sample",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    dataset_id: UUID = Field(
        ...,
        description="ID of the dataset containing the sample",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    reviewer_id: UUID = Field(
        ...,
        description="ID of the reviewer",
        examples=["550e8400-e29b-41d4-a716-446655440003"]
    )
    action: ReviewAction = Field(
        ...,
        description="Action taken during review",
        examples=["approve"]
    )
    status: ReviewStatus = Field(
        ...,
        description="Current status of the review",
        examples=["approved"]
    )
    comment: Optional[str] = Field(
        default=None,
        description="Review comment",
        examples=["Good quality sample"]
    )
    original_data: Dict[str, Any] = Field(
        ...,
        description="Original sample data before any edits",
        examples=[{"instruction": "What is AI?", "output": "AI is artificial intelligence..."}]
    )
    edited_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Edited sample data if modified",
        examples=[{"instruction": "Updated", "output": "Updated output"}]
    )
    quality_score: Optional[float] = Field(
        default=None,
        description="Quality rating given",
        examples=[0.95]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Associated tags",
        examples=[["high-quality"]]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp of the review",
        examples=["2024-01-15T10:30:00Z"]
    )


class EditChange(BaseModel):
    """Schema representing a single field change."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "field": "output",
                "old_value": "AI is...",
                "new_value": "Artificial Intelligence is..."
            }
        }
    )
    
    field: str = Field(
        ...,
        description="Name of the field that was changed",
        examples=["output"]
    )
    old_value: Any = Field(
        ...,
        description="Previous value",
        examples=["AI is..."]
    )
    new_value: Any = Field(
        ...,
        description="New value",
        examples=["Artificial Intelligence is..."]
    )


class EditHistoryResponse(BaseModel):
    """Schema for edit history entries."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440004",
                "sample_id": "550e8400-e29b-41d4-a716-446655440000",
                "dataset_id": "550e8400-e29b-41d4-a716-446655440002",
                "editor_id": "550e8400-e29b-41d4-a716-446655440003",
                "edit_number": 2,
                "changes": [
                    {
                        "field": "output",
                        "old_value": "AI is...",
                        "new_value": "Artificial Intelligence is..."
                    }
                ],
                "edit_reason": "Improved clarity",
                "previous_version": {
                    "instruction": "What is AI?",
                    "output": "AI is..."
                },
                "new_version": {
                    "instruction": "What is AI?",
                    "output": "Artificial Intelligence is..."
                },
                "created_at": "2024-01-15T10:35:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the edit history entry",
        examples=["550e8400-e29b-41d4-a716-446655440004"]
    )
    sample_id: UUID = Field(
        ...,
        description="ID of the edited sample",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    dataset_id: UUID = Field(
        ...,
        description="ID of the dataset",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    editor_id: UUID = Field(
        ...,
        description="ID of the user who made the edit",
        examples=["550e8400-e29b-41d4-a716-446655440003"]
    )
    edit_number: int = Field(
        ...,
        ge=1,
        description="Sequential edit number for this sample",
        examples=[2]
    )
    changes: List[EditChange] = Field(
        ...,
        description="List of changes made in this edit"
    )
    edit_reason: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Reason for the edit",
        examples=["Improved clarity"]
    )
    previous_version: Dict[str, Any] = Field(
        ...,
        description="Complete sample data before edit",
        examples=[{"instruction": "What is AI?", "output": "AI is..."}]
    )
    new_version: Dict[str, Any] = Field(
        ...,
        description="Complete sample data after edit",
        examples=[{"instruction": "What is AI?", "output": "Artificial Intelligence is..."}]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp of the edit",
        examples=["2024-01-15T10:35:00Z"]
    )


class ReviewQueueItem(BaseModel):
    """Schema for items in the review queue."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sample_id": "550e8400-e29b-41d4-a716-446655440000",
                "dataset_id": "550e8400-e29b-41d4-a716-446655440002",
                "data": {
                    "instruction": "What is AI?",
                    "output": "AI is artificial intelligence..."
                },
                "generation_job_id": "550e8400-e29b-41d4-a716-446655440001",
                "quality_score": 0.85,
                "status": "pending",
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    sample_id: UUID = Field(
        ...,
        description="ID of the sample",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    dataset_id: UUID = Field(
        ...,
        description="ID of the dataset",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    data: Dict[str, Any] = Field(
        ...,
        description="The sample data to review",
        examples=[{"instruction": "What is AI?", "output": "AI is artificial intelligence..."}]
    )
    generation_job_id: Optional[UUID] = Field(
        default=None,
        description="ID of the generation job that created this sample",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    quality_score: Optional[float] = Field(
        default=None,
        description="Predicted quality score",
        examples=[0.85]
    )
    status: ReviewStatus = Field(
        ...,
        description="Current review status",
        examples=["pending"]
    )
    created_at: datetime = Field(
        ...,
        description="When the sample was created",
        examples=["2024-01-15T10:30:00Z"]
    )


class ReviewQueueResponse(BaseModel):
    """Schema for review queue responses."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total_pending": 150,
                "total_approved": 500,
                "total_rejected": 50,
                "page": 1,
                "page_size": 20
            }
        }
    )
    
    items: List[ReviewQueueItem] = Field(
        ...,
        description="Items in the review queue"
    )
    total_pending: int = Field(
        ...,
        ge=0,
        description="Total pending items",
        examples=[150]
    )
    total_approved: int = Field(
        ...,
        ge=0,
        description="Total approved items",
        examples=[500]
    )
    total_rejected: int = Field(
        ...,
        ge=0,
        description="Total rejected items",
        examples=[50]
    )
    page: int = Field(..., ge=1, description="Current page", examples=[1])
    page_size: int = Field(..., ge=1, le=100, description="Items per page", examples=[20])


class BulkReviewRequest(BaseModel):
    """Schema for bulk review operations."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sample_ids": [
                    "550e8400-e29b-41d4-a716-446655440000",
                    "550e8400-e29b-41d4-a716-446655440001"
                ],
                "action": "approve",
                "comment": "Bulk approval - all samples look good"
            }
        }
    )
    
    sample_ids: List[UUID] = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="IDs of samples to review in bulk"
    )
    action: ReviewAction = Field(
        ...,
        description="Action to apply to all samples",
        examples=["approve"]
    )
    comment: Optional[str] = Field(
        default=None,
        description="Comment for the bulk review",
        examples=["Bulk approval - all samples look good"]
    )


class BulkReviewResponse(BaseModel):
    """Schema for bulk review response."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "processed": 100,
                "succeeded": 98,
                "failed": 2,
                "errors": [
                    {
                        "sample_id": "550e8400-e29b-41d4-a716-446655440000",
                        "error": "Sample not found"
                    }
                ]
            }
        }
    )

    processed: int = Field(
        ...,
        ge=0,
        description="Total number of samples processed",
        examples=[100]
    )
    succeeded: int = Field(
        ...,
        ge=0,
        description="Number of successful reviews",
        examples=[98]
    )
    failed: int = Field(
        ...,
        ge=0,
        description="Number of failed reviews",
        examples=[2]
    )
    errors: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="List of errors if any",
        examples=[[{"sample_id": "550e8400-e29b-41d4-a716-446655440000", "error": "Sample not found"}]]
    )


# ─── Classes used by the review API routes ────────────────────────────────────

class ReviewRecordResponse(BaseModel):
    """Response schema for a single review record."""
    generation_id: UUID
    prompt: str
    responses: Optional[Any] = None
    status: str = "pending"
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[UUID] = None
    notes: Optional[str] = None
    selected_response: Optional[int] = None
    created_at: datetime


class ReviewUpdateRequest(BaseModel):
    """Request schema for updating a review."""
    action: ReviewAction
    notes: Optional[str] = None
    selected_response: Optional[int] = None


class ReviewListResponse(BaseModel):
    """Paginated list of review records."""
    items: List[ReviewRecordResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ReviewStats(BaseModel):
    """Statistics for the review dashboard."""
    total_completed: int
    pending: int
    approved: int
    rejected: int
    flagged: int
    approval_rate: float
    reviewed_count: int
