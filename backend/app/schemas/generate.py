"""
Generation schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for synthetic data generation,
including schema fields, generation requests, and response handling.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FieldType(str, Enum):
    """Supported field types for schema generation."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"
    ENUM = "enum"
    DATETIME = "datetime"
    UUID = "uuid"


class GenerationStatus(str, Enum):
    """Status of a generation job."""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SchemaField(BaseModel):
    """Schema for defining a field in the output structure."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "instruction",
                "field_type": "string",
                "description": "The user's question or instruction",
                "required": True,
                "constraints": {"min_length": 10, "max_length": 500}
            }
        }
    )
    
    name: str = Field(
        ...,
        description="Name of the field",
        examples=["instruction"]
    )
    field_type: FieldType = Field(
        ...,
        description="Data type of the field",
        examples=["string"]
    )
    description: str = Field(
        ...,
        description="Description of what this field should contain",
        examples=["The user's question or instruction"]
    )
    required: bool = Field(
        default=True,
        description="Whether this field is required in the output",
        examples=[True]
    )
    constraints: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Type-specific constraints (e.g., min_length, max_length, enum_values)",
        examples=[{"min_length": 10, "max_length": 500}]
    )
    default_value: Optional[Any] = Field(
        default=None,
        description="Default value if not generated",
        examples=["Default instruction"]
    )
    examples: Optional[List[Any]] = Field(
        default=None,
        description="Example values for this field",
        examples=[["What is machine learning?", "Explain neural networks"]]
    )
    
    @field_validator("name")
    @classmethod
    def validate_field_name(cls, v: str) -> str:
        """Validate field name is a valid Python identifier."""
        if not v.isidentifier():
            raise ValueError("Field name must be a valid identifier (letters, numbers, underscores, no spaces)")
        return v


class GenerateRequest(BaseModel):
    """Schema for synthetic data generation requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "Generate customer support conversations about product returns",
                "schema": [
                    {
                        "name": "customer_message",
                        "field_type": "string",
                        "description": "The customer's message",
                        "required": True,
                        "constraints": {"min_length": 20, "max_length": 500}
                    },
                    {
                        "name": "support_response",
                        "field_type": "string",
                        "description": "The support agent's response",
                        "required": True,
                        "constraints": {"min_length": 50, "max_length": 1000}
                    }
                ],
                "count": 100,
                "model": "gpt-4",
                "temperature": 0.7,
                "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
                "knowledge_source_ids": ["550e8400-e29b-41d4-a716-446655440001"],
                "batch_size": 10,
                "variation_strategy": "diverse"
            }
        }
    )
    
    prompt: str = Field(
        ...,
        min_length=10,
        max_length=10000,
        description="The generation prompt describing what to generate",
        examples=["Generate customer support conversations about product returns"]
    )
    schema: List[SchemaField] = Field(
        ...,
        min_length=1,
        description="Schema definition for the output structure"
    )
    count: int = Field(
        ...,
        ge=1,
        le=10000,
        description="Number of samples to generate",
        examples=[100]
    )
    model: str = Field(
        default="gpt-4",
        description="LLM model to use for generation",
        examples=["gpt-4", "gpt-3.5-turbo", "claude-3-opus"]
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for generation",
        examples=[0.7]
    )
    top_p: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Nucleus sampling parameter",
        examples=[0.9]
    )
    max_tokens: Optional[int] = Field(
        default=None,
        ge=1,
        le=8192,
        description="Maximum tokens per generation",
        examples=[2048]
    )
    dataset_id: Optional[UUID] = Field(
        default=None,
        description="ID of dataset to append generated data to",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    knowledge_source_ids: Optional[List[UUID]] = Field(
        default=None,
        description="IDs of knowledge sources to use for context",
        examples=[["550e8400-e29b-41d4-a716-446655440001"]]
    )
    batch_size: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Number of samples to generate per batch",
        examples=[10]
    )
    variation_strategy: Optional[str] = Field(
        default="diverse",
        description="Strategy for ensuring diversity in generated samples",
        examples=["diverse", "systematic", "random"]
    )
    seed_examples: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Example samples to guide generation style",
        examples=[[{"instruction": "Example", "output": "Example output"}]]
    )
    constraints: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional constraints for generation",
        examples=[{"avoid_topics": ["politics", "religion"]}]
    )


class GeneratedSample(BaseModel):
    """Schema for a single generated sample."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "index": 1,
                "data": {
                    "customer_message": "I want to return my order #12345",
                    "support_response": "I'd be happy to help you with your return..."
                },
                "metadata": {
                    "model": "gpt-4",
                    "tokens_used": 150,
                    "generation_time_ms": 1200
                },
                "quality_score": 0.92
            }
        }
    )
    
    index: int = Field(
        ...,
        ge=0,
        description="Index of the sample in the generation batch",
        examples=[1]
    )
    data: Dict[str, Any] = Field(
        ...,
        description="The generated data matching the schema",
        examples=[{
            "customer_message": "I want to return my order #12345",
            "support_response": "I'd be happy to help you with your return..."
        }]
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Generation metadata (model, tokens, timing)",
        examples=[{"model": "gpt-4", "tokens_used": 150, "generation_time_ms": 1200}]
    )
    quality_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Quality score for this sample (if evaluated)",
        examples=[0.92]
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if generation failed for this sample",
        examples=["Timeout error"]
    )


class GenerateResponse(BaseModel):
    """Schema for generation response."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "completed",
                "samples": [
                    {
                        "index": 1,
                        "data": {
                            "customer_message": "I want to return my order",
                            "support_response": "I'd be happy to help..."
                        },
                        "quality_score": 0.92
                    }
                ],
                "generated_count": 100,
                "failed_count": 0,
                "total_tokens": 15000,
                "duration_seconds": 45.5,
                "dataset_id": "550e8400-e29b-41d4-a716-446655440001",
                "created_at": "2024-01-15T10:30:00Z",
                "completed_at": "2024-01-15T10:31:00Z"
            }
        }
    )
    
    job_id: UUID = Field(
        ...,
        description="Unique identifier for the generation job",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    status: GenerationStatus = Field(
        ...,
        description="Current status of the generation job",
        examples=["completed"]
    )
    samples: Optional[List[GeneratedSample]] = Field(
        default=None,
        description="Generated samples (if job is completed)"
    )
    generated_count: int = Field(
        default=0,
        ge=0,
        description="Number of successfully generated samples",
        examples=[100]
    )
    failed_count: int = Field(
        default=0,
        ge=0,
        description="Number of failed samples",
        examples=[0]
    )
    total_tokens: Optional[int] = Field(
        default=None,
        ge=0,
        description="Total tokens consumed during generation",
        examples=[15000]
    )
    duration_seconds: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Total time taken for generation in seconds",
        examples=[45.5]
    )
    dataset_id: Optional[UUID] = Field(
        default=None,
        description="ID of dataset where samples were saved",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the job was created",
        examples=["2024-01-15T10:30:00Z"]
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the job completed",
        examples=["2024-01-15T10:31:00Z"]
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if job failed",
        examples=["API rate limit exceeded"]
    )


class GenerationRecordResponse(BaseModel):
    """Schema for generation record/history responses."""
    
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "prompt": "Generate customer support conversations",
                "schema": [{"name": "message", "field_type": "string", "description": "..."}],
                "count": 100,
                "model": "gpt-4",
                "temperature": 0.7,
                "status": "completed",
                "generated_count": 100,
                "failed_count": 0,
                "total_tokens": 15000,
                "duration_seconds": 45.5,
                "dataset_id": "550e8400-e29b-41d4-a716-446655440002",
                "created_at": "2024-01-15T10:30:00Z",
                "completed_at": "2024-01-15T10:31:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the generation record",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    user_id: UUID = Field(
        ...,
        description="ID of the user who initiated the generation",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    prompt: str = Field(
        ...,
        description="The generation prompt used",
        examples=["Generate customer support conversations"]
    )
    schema: List[SchemaField] = Field(
        ...,
        description="Schema definition used for generation"
    )
    count: int = Field(
        ...,
        description="Number of samples requested",
        examples=[100]
    )
    model: str = Field(
        ...,
        description="Model used for generation",
        examples=["gpt-4"]
    )
    temperature: float = Field(
        ...,
        description="Temperature setting used",
        examples=[0.7]
    )
    status: GenerationStatus = Field(
        ...,
        description="Status of the generation",
        examples=["completed"]
    )
    generated_count: int = Field(
        ...,
        description="Number of successfully generated samples",
        examples=[100]
    )
    failed_count: int = Field(
        ...,
        description="Number of failed samples",
        examples=[0]
    )
    total_tokens: Optional[int] = Field(
        default=None,
        description="Total tokens consumed",
        examples=[15000]
    )
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Duration in seconds",
        examples=[45.5]
    )
    dataset_id: Optional[UUID] = Field(
        default=None,
        description="ID of associated dataset",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    knowledge_source_ids: Optional[List[UUID]] = Field(
        default=None,
        description="IDs of knowledge sources used"
    )
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="Completion timestamp",
        examples=["2024-01-15T10:31:00Z"]
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if failed",
        examples=["API error"]
    )


class GenerationListResponse(BaseModel):
    """Schema for paginated generation history list."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 50,
                "page": 1,
                "page_size": 20,
                "pages": 3
            }
        }
    )
    
    items: List[GenerationRecordResponse] = Field(
        ...,
        description="List of generation records"
    )
    total: int = Field(..., ge=0, description="Total number of records", examples=[50])
    page: int = Field(..., ge=1, description="Current page", examples=[1])
    page_size: int = Field(..., ge=1, le=100, description="Items per page", examples=[20])
    pages: int = Field(..., ge=0, description="Total pages", examples=[3])
