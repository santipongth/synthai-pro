"""
Export schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for exporting datasets
in various formats and configurations.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExportFormat(str, Enum):
    """Supported export formats."""
    JSON = "json"
    JSONL = "jsonl"
    CSV = "csv"
    PARQUET = "parquet"
    XLSX = "xlsx"
    HF_DATASET = "hf_dataset"
    OPENAI_FINETUNE = "openai_finetune"
    ALPACA = "alpaca"
    SHAREGPT = "sharegpt"


class ExportStatus(str, Enum):
    """Status of an export job."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class ExportType(str, Enum):
    """Type of data to export."""
    SYNTHETIC_DATA = "synthetic_data"
    DATASET = "dataset"


class ColumnMapping(BaseModel):
    """Schema for mapping dataset columns to export format fields."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "source_column": "user_query",
                "target_field": "instruction",
                "transform": "lowercase"
            }
        }
    )
    
    source_column: str = Field(
        ...,
        description="Name of the column in the source dataset",
        examples=["user_query"]
    )
    target_field: str = Field(
        ...,
        description="Name of the field in the export format",
        examples=["instruction"]
    )
    transform: Optional[str] = Field(
        default=None,
        description="Optional transformation to apply",
        examples=["lowercase", "uppercase", "trim"]
    )


class ExportFilter(BaseModel):
    """Schema for filtering data during export."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "column": "quality_score",
                "operator": "gte",
                "value": 0.8
            }
        }
    )
    
    column: str = Field(
        ...,
        description="Column to filter on",
        examples=["quality_score"]
    )
    operator: str = Field(
        ...,
        description="Comparison operator",
        examples=["eq", "ne", "gt", "gte", "lt", "lte", "in", "contains"]
    )
    value: Any = Field(
        ...,
        description="Value to compare against",
        examples=[0.8]
    )


class ExportRequest(BaseModel):
    """Schema for export requests used by the /export endpoint."""

    export_type: ExportType = Field(
        ...,
        description="Type of data to export",
        examples=["synthetic_data"]
    )
    format: ExportFormat = Field(
        ...,
        description="Export format",
        examples=["jsonl"]
    )
    dataset_id: Optional[UUID] = Field(
        default=None,
        description="Filter by dataset ID",
    )
    status_filter: Optional[str] = Field(
        default=None,
        description="Filter records by status (e.g., approved, completed)",
    )
    date_from: Optional[datetime] = Field(
        default=None,
        description="Start date filter",
    )
    date_to: Optional[datetime] = Field(
        default=None,
        description="End date filter",
    )
    include_metadata: bool = Field(
        default=True,
        description="Whether to include metadata in the export",
    )
    column_mappings: Optional[List[ColumnMapping]] = Field(
        default=None,
        description="Column to field mappings for the export format",
    )
    filters: Optional[List[ExportFilter]] = Field(
        default=None,
        description="Additional filters to apply before exporting",
    )
    max_samples: Optional[int] = Field(
        default=None,
        ge=1,
        description="Maximum number of samples to export",
    )
    sample_ids: Optional[List[UUID]] = Field(
        default=None,
        description="Specific sample IDs to export",
    )

    @field_validator("date_from", "date_to", mode="before")
    @classmethod
    def parse_dates(cls, v: Any) -> Any:
        return v


class ExportSplitInfo(BaseModel):
    """Schema for export split information."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "train",
                "sample_count": 8000,
                "file_url": "https://storage.example.com/export/train.jsonl",
                "file_size_bytes": 1048576
            }
        }
    )
    
    name: str = Field(
        ...,
        description="Name of the split (train, test, validation)",
        examples=["train"]
    )
    sample_count: int = Field(
        ...,
        ge=0,
        description="Number of samples in this split",
        examples=[8000]
    )
    file_url: Optional[str] = Field(
        default=None,
        description="URL to download this split",
        examples=["https://storage.example.com/export/train.jsonl"]
    )
    file_size_bytes: Optional[int] = Field(
        default=None,
        ge=0,
        description="Size of the split file in bytes",
        examples=[1048576]
    )


class ExportResponse(BaseModel):
    """Schema for export response (returned by the /export endpoint)."""

    export_id: UUID = Field(..., description="Unique identifier for the export")
    download_url: Optional[str] = Field(default=None, description="URL to download the exported file")
    filename: str = Field(..., description="Name of the exported file")
    format: ExportFormat = Field(..., description="Export format used")
    record_count: int = Field(..., ge=0, description="Number of records exported")
    file_size_bytes: Optional[int] = Field(default=None, ge=0, description="Size of the file in bytes")
    expires_at: Optional[datetime] = Field(default=None, description="When the download URL expires")
    created_at: datetime = Field(..., description="Timestamp when the export was created")


class ExportHistoryItem(BaseModel):
    """A single item in the export history list."""

    export_id: UUID = Field(..., description="Export ID")
    export_type: ExportType = Field(..., description="Type of data exported")
    format: ExportFormat = Field(..., description="Format used")
    filename: str = Field(..., description="Filename")
    record_count: int = Field(..., ge=0, description="Number of records")
    file_size_bytes: Optional[int] = Field(default=None, description="File size in bytes")
    status: ExportStatus = Field(..., description="Export status")
    created_at: datetime = Field(..., description="Creation timestamp")
    expires_at: Optional[datetime] = Field(default=None, description="Expiry timestamp")
    download_url: Optional[str] = Field(default=None, description="Download URL if ready")


class ExportPreset(BaseModel):
    """Schema for export presets/templates."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440002",
                "name": "OpenAI Fine-tuning",
                "description": "Export format optimized for OpenAI fine-tuning",
                "format": "openai_finetune",
                "column_mappings": [
                    {
                        "source_column": "instruction",
                        "target_field": "messages"
                    }
                ],
                "default_filters": [
                    {
                        "column": "quality_score",
                        "operator": "gte",
                        "value": 0.8
                    }
                ],
                "created_by": "550e8400-e29b-41d4-a716-446655440003",
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the preset",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    name: str = Field(
        ...,
        description="Name of the preset",
        examples=["OpenAI Fine-tuning"]
    )
    description: Optional[str] = Field(
        default=None,
        description="Description of the preset",
        examples=["Export format optimized for OpenAI fine-tuning"]
    )
    format: ExportFormat = Field(
        ...,
        description="Export format",
        examples=["openai_finetune"]
    )
    column_mappings: Optional[List[ColumnMapping]] = Field(
        default=None,
        description="Default column mappings"
    )
    default_filters: Optional[List[ExportFilter]] = Field(
        default=None,
        description="Default filters"
    )
    created_by: UUID = Field(
        ...,
        description="ID of the user who created the preset",
        examples=["550e8400-e29b-41d4-a716-446655440003"]
    )
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )


class ExportListResponse(BaseModel):
    """Schema for listing export jobs."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 25,
                "page": 1,
                "page_size": 20,
                "pages": 2
            }
        }
    )
    
    items: List[ExportResponse] = Field(
        ...,
        description="List of export jobs"
    )
    total: int = Field(..., ge=0, description="Total count", examples=[25])
    page: int = Field(..., ge=1, description="Current page", examples=[1])
    page_size: int = Field(..., ge=1, le=100, description="Items per page", examples=[20])
    pages: int = Field(..., ge=0, description="Total pages", examples=[2])
