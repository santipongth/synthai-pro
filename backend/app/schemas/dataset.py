"""
Dataset schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for dataset management,
including creation, listing, and detailed views.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class DatasetFormat(str, Enum):
    """Supported dataset formats."""
    JSON = "json"
    JSONL = "jsonl"
    CSV = "csv"
    PARQUET = "parquet"
    HF_DATASET = "hf_dataset"


class DatasetStatus(str, Enum):
    """Dataset processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"
    ARCHIVED = "archived"


class DatasetColumn(BaseModel):
    """Schema for dataset column metadata."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "instruction",
                "dtype": "string",
                "nullable": False,
                "sample_values": ["What is AI?", "Explain machine learning"]
            }
        }
    )
    
    name: str = Field(
        ...,
        description="Column name",
        examples=["instruction"]
    )
    dtype: str = Field(
        ...,
        description="Data type of the column",
        examples=["string", "int64", "float64"]
    )
    nullable: bool = Field(
        default=True,
        description="Whether the column allows null values",
        examples=[False]
    )
    sample_values: Optional[List[Any]] = Field(
        default=None,
        description="Sample values from the column",
        examples=[["What is AI?", "Explain machine learning"]]
    )


class DatasetCreate(BaseModel):
    """Schema for creating a new dataset."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Customer Support QA",
                "description": "Dataset for customer support question answering",
                "format": "jsonl",
                "source_url": "https://example.com/dataset.jsonl",
                "schema_definition": {
                    "instruction": {"type": "string", "required": True},
                    "output": {"type": "string", "required": True}
                },
                "tags": ["customer-support", "qa"]
            }
        }
    )
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Name of the dataset",
        examples=["Customer Support QA"]
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Detailed description of the dataset",
        examples=["Dataset for customer support question answering"]
    )
    format: DatasetFormat = Field(
        ...,
        description="Format of the dataset",
        examples=["jsonl"]
    )
    source_url: Optional[HttpUrl] = Field(
        default=None,
        description="URL to the dataset source file",
        examples=["https://example.com/dataset.jsonl"]
    )
    schema_definition: Optional[Dict[str, Any]] = Field(
        default=None,
        description="JSON schema defining the dataset structure",
        examples=[{
            "instruction": {"type": "string", "required": True},
            "output": {"type": "string", "required": True}
        }]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Tags for categorizing the dataset",
        examples=[["customer-support", "qa"]]
    )
    
    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate and normalize tags."""
        if v is None:
            return v
        return [tag.lower().strip() for tag in v]


class DatasetResponse(BaseModel):
    """Schema for basic dataset responses."""
    
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Customer Support QA",
                "description": "Dataset for customer support question answering",
                "format": "jsonl",
                "status": "ready",
                "row_count": 10000,
                "size_bytes": 5242880,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "owner_id": "550e8400-e29b-41d4-a716-446655440001",
                "tags": ["customer-support", "qa"]
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the dataset",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    name: str = Field(
        ...,
        description="Name of the dataset",
        examples=["Customer Support QA"]
    )
    description: Optional[str] = Field(
        default=None,
        description="Detailed description of the dataset",
        examples=["Dataset for customer support question answering"]
    )
    format: DatasetFormat = Field(
        ...,
        description="Format of the dataset",
        examples=["jsonl"]
    )
    status: DatasetStatus = Field(
        ...,
        description="Current processing status of the dataset",
        examples=["ready"]
    )
    row_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of rows in the dataset",
        examples=[10000]
    )
    size_bytes: Optional[int] = Field(
        default=None,
        ge=0,
        description="Size of the dataset in bytes",
        examples=[5242880]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the dataset was created",
        examples=["2024-01-15T10:30:00Z"]
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the dataset was last updated",
        examples=["2024-01-15T10:30:00Z"]
    )
    owner_id: UUID = Field(
        ...,
        description="ID of the dataset owner",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Tags for categorizing the dataset",
        examples=[["customer-support", "qa"]]
    )


class DatasetListResponse(BaseModel):
    """Schema for paginated dataset list responses."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Customer Support QA",
                        "description": "Dataset for customer support",
                        "format": "jsonl",
                        "status": "ready",
                        "row_count": 10000,
                        "size_bytes": 5242880,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-01-15T10:30:00Z",
                        "owner_id": "550e8400-e29b-41d4-a716-446655440001",
                        "tags": ["customer-support", "qa"]
                    }
                ],
                "total": 100,
                "page": 1,
                "page_size": 20,
                "pages": 5
            }
        }
    )
    
    items: List[DatasetResponse] = Field(
        ...,
        description="List of dataset items"
    )
    total: int = Field(
        ...,
        ge=0,
        description="Total number of datasets",
        examples=[100]
    )
    page: int = Field(
        ...,
        ge=1,
        description="Current page number",
        examples=[1]
    )
    page_size: int = Field(
        ...,
        ge=1,
        le=100,
        description="Number of items per page",
        examples=[20]
    )
    pages: int = Field(
        ...,
        ge=0,
        description="Total number of pages",
        examples=[5]
    )


class DatasetDetailResponse(DatasetResponse):
    """Schema for detailed dataset responses with full metadata."""
    
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Customer Support QA",
                "description": "Dataset for customer support question answering",
                "format": "jsonl",
                "status": "ready",
                "row_count": 10000,
                "size_bytes": 5242880,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "owner_id": "550e8400-e29b-41d4-a716-446655440001",
                "tags": ["customer-support", "qa"],
                "schema_definition": {
                    "instruction": {"type": "string", "required": True},
                    "output": {"type": "string", "required": True}
                },
                "columns": [
                    {
                        "name": "instruction",
                        "dtype": "string",
                        "nullable": False,
                        "sample_values": ["What is AI?"]
                    }
                ],
                "sample_data": [
                    {"instruction": "What is AI?", "output": "AI stands for..."}
                ],
                "statistics": {
                    "avg_instruction_length": 45.5,
                    "avg_output_length": 120.3
                },
                "source_url": "https://example.com/dataset.jsonl"
            }
        }
    )
    
    schema_definition: Optional[Dict[str, Any]] = Field(
        default=None,
        description="JSON schema defining the dataset structure",
        examples=[{
            "instruction": {"type": "string", "required": True},
            "output": {"type": "string", "required": True}
        }]
    )
    columns: Optional[List[DatasetColumn]] = Field(
        default=None,
        description="List of column metadata"
    )
    sample_data: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Sample rows from the dataset",
        examples=[[{"instruction": "What is AI?", "output": "AI stands for..."}]]
    )
    statistics: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Dataset statistics and metrics",
        examples=[{"avg_instruction_length": 45.5, "avg_output_length": 120.3}]
    )
    source_url: Optional[str] = Field(
        default=None,
        description="URL to the dataset source file",
        examples=["https://example.com/dataset.jsonl"]
    )
    processing_error: Optional[str] = Field(
        default=None,
        description="Error message if processing failed",
        examples=["Invalid JSON format at line 42"]
    )


class DatasetUpdate(BaseModel):
    """Schema for updating a dataset."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Updated Dataset Name",
                "description": "Updated description",
                "tags": ["updated-tag"]
            }
        }
    )
    
    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="New name for the dataset",
        examples=["Updated Dataset Name"]
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Updated description",
        examples=["Updated description"]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Updated tags",
        examples=[["updated-tag"]]
    )
    schema_definition: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Updated schema definition"
    )


class DatasetUploadResponse(BaseModel):
    """Schema for dataset upload responses."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
                "upload_url": "https://storage.example.com/upload/...",
                "status": "pending",
                "message": "Dataset created successfully. Upload your file to the provided URL."
            }
        }
    )
    
    dataset_id: UUID = Field(
        ...,
        description="ID of the created dataset",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    upload_url: Optional[str] = Field(
        default=None,
        description="Presigned URL for file upload",
        examples=["https://storage.example.com/upload/..."]
    )
    status: DatasetStatus = Field(
        ...,
        description="Initial status of the dataset",
        examples=["pending"]
    )
    message: str = Field(
        ...,
        description="Status message",
        examples=["Dataset created successfully. Upload your file to the provided URL."]
    )
