"""
SynthAI Pro - Workspace and Collaboration Schemas
Pydantic v2 schemas for workspace management, collaboration, and team features.
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, ConfigDict, Field, EmailStr


# ============== Workspace Schemas ==============

class WorkspaceRole(str):
    """Workspace role enumeration"""
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class WorkspaceSettings(BaseModel):
    """Workspace settings"""
    allow_public_datasets: bool = False
    default_language: str = "th"
    auto_review_threshold: int = Field(default=80, ge=0, le=100)
    retention_days: int = 90


class WorkspaceBase(BaseModel):
    """Base workspace schema"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class WorkspaceCreate(WorkspaceBase):
    """Create workspace request"""
    settings: Optional[WorkspaceSettings] = None


class WorkspaceUpdate(BaseModel):
    """Update workspace request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    settings: Optional[WorkspaceSettings] = None


class WorkspaceMemberResponse(BaseModel):
    """Workspace member response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    user_id: uuid.UUID
    role: str
    email: str
    full_name: Optional[str]
    avatar_url: Optional[str]
    joined_at: datetime
    invited_at: Optional[datetime]


class WorkspaceResponse(WorkspaceBase):
    """Workspace response"""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    owner_id: uuid.UUID
    settings: WorkspaceSettings
    plan_id: str
    member_count: int = 0
    created_at: datetime
    updated_at: datetime


class WorkspaceDetailResponse(WorkspaceResponse):
    """Detailed workspace response with members"""
    members: List[WorkspaceMemberResponse]


class WorkspaceListResponse(BaseModel):
    """List of workspaces response"""
    items: List[WorkspaceResponse]
    total: int


# ============== Member Invitation Schemas ==============

class MemberInviteRequest(BaseModel):
    """Invite member request"""
    email: EmailStr
    role: str = Field(default="viewer", pattern="^(owner|admin|editor|viewer)$")


class MemberInviteResponse(BaseModel):
    """Invite member response"""
    id: uuid.UUID
    email: str
    role: str
    invited_at: datetime
    invite_url: Optional[str] = None


class MemberRoleUpdateRequest(BaseModel):
    """Update member role request"""
    role: str = Field(..., pattern="^(owner|admin|editor|viewer)$")


class MemberRemoveRequest(BaseModel):
    """Remove member request"""
    user_id: uuid.UUID


# ============== Record Comment Schemas ==============

class RecordCommentBase(BaseModel):
    """Base comment schema"""
    content: str = Field(..., min_length=1, max_length=5000)


class RecordCommentCreate(RecordCommentBase):
    """Create comment request"""
    parent_id: Optional[uuid.UUID] = None


class RecordCommentUpdate(BaseModel):
    """Update comment request"""
    content: str = Field(..., min_length=1, max_length=5000)


class RecordCommentResponse(RecordCommentBase):
    """Comment response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    record_id: uuid.UUID
    user_id: uuid.UUID
    user_email: str
    user_full_name: Optional[str]
    user_avatar_url: Optional[str]
    parent_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime


class RecordCommentThreadResponse(RecordCommentResponse):
    """Comment with replies"""
    replies: List[RecordCommentResponse]


class CommentListResponse(BaseModel):
    """List of comments response"""
    items: List[RecordCommentResponse]
    total: int


# ============== Activity Log Schemas ==============

class ActivityLogResponse(BaseModel):
    """Activity log entry response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    action: str
    entity_type: str
    entity_id: Optional[uuid.UUID]
    metadata: Dict[str, Any] = Field(validation_alias="meta_data")
    user_id: Optional[uuid.UUID]
    user_email: Optional[str]
    created_at: datetime


class ActivityLogListResponse(BaseModel):
    """List of activity logs response"""
    items: List[ActivityLogResponse]
    total: int
    has_more: bool


# ============== Webhook Schemas ==============

class WebhookEvent(str):
    """Webhook event types"""
    DATASET_CREATED = "dataset.created"
    DATASET_UPDATED = "dataset.updated"
    DATASET_DELETED = "dataset.deleted"
    RECORD_GENERATED = "record.generated"
    RECORD_REVIEWED = "record.reviewed"
    GENERATION_COMPLETED = "generation.completed"
    GENERATION_FAILED = "generation.failed"


class WebhookBase(BaseModel):
    """Base webhook schema"""
    name: str = Field(..., min_length=1, max_length=255)
    url: str = Field(..., min_length=1, max_length=2000)
    events: List[str]
    is_active: bool = True


class WebhookCreate(WebhookBase):
    """Create webhook request"""
    pass


class WebhookUpdate(BaseModel):
    """Update webhook request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    url: Optional[str] = Field(None, min_length=1, max_length=2000)
    events: Optional[List[str]] = None
    is_active: Optional[bool] = None


class WebhookResponse(WebhookBase):
    """Webhook response"""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    secret: Optional[str] = None  # Only shown once on creation
    last_triggered_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class WebhookListResponse(BaseModel):
    """List of webhooks response"""
    items: List[WebhookResponse]
    total: int


class WebhookDeliveryResponse(BaseModel):
    """Webhook delivery response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    event: str
    status: str
    status_code: Optional[int]
    error_message: Optional[str]
    attempted_at: datetime
    completed_at: Optional[datetime]


class WebhookDeliveryListResponse(BaseModel):
    """List of webhook deliveries response"""
    items: List[WebhookDeliveryResponse]
    total: int


class WebhookTestRequest(BaseModel):
    """Test webhook request"""
    event: str = "test.event"
    payload: Optional[Dict[str, Any]] = None


class WebhookTestResponse(BaseModel):
    """Test webhook response"""
    success: bool
    status_code: Optional[int]
    response_body: Optional[str]
    error_message: Optional[str]
    latency_ms: float


# ============== API Key Schemas ==============

class ApiKeyPermission(str):
    """API key permissions"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"


class ApiKeyBase(BaseModel):
    """Base API key schema"""
    name: str = Field(..., min_length=1, max_length=255)
    permissions: List[str] = ["read"]
    rate_limit: int = Field(default=1000, ge=1, le=100000)


class ApiKeyCreate(ApiKeyBase):
    """Create API key request"""
    expires_at: Optional[datetime] = None


class ApiKeyUpdate(BaseModel):
    """Update API key request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    permissions: Optional[List[str]] = None
    rate_limit: Optional[int] = Field(None, ge=1, le=100000)


class ApiKeyResponse(ApiKeyBase):
    """API key response (without actual key)"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    workspace_id: uuid.UUID
    key_prefix: str
    last_used_at: Optional[datetime]
    expires_at: Optional[datetime]
    is_expired: bool
    created_at: datetime
    created_by: uuid.UUID


class ApiKeyCreateResponse(ApiKeyResponse):
    """API key creation response (includes full key once)"""
    key: Optional[str] = None  # Full API key - only shown once on creation


class ApiKeyListResponse(BaseModel):
    """List of API keys response"""
    items: List[ApiKeyResponse]
    total: int


# ============== Quality Report Schemas ==============

class QualityDimension(BaseModel):
    """Quality dimension score"""
    name: str
    score: int = Field(..., ge=0, le=100)
    description: Optional[str] = None


class QualityComparison(BaseModel):
    """Quality comparison metrics"""
    vs_real_data: Optional[float] = None
    vs_previous_batch: Optional[float] = None
    industry_benchmark: Optional[float] = None


class QualityReportResponse(BaseModel):
    """Quality report response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    dataset_id: uuid.UUID
    overall_score: int
    dimensions: List[QualityDimension]
    comparisons: QualityComparison
    generated_at: datetime


class QualityReportListResponse(BaseModel):
    """List of quality reports response"""
    items: List[QualityReportResponse]
    total: int


# ============== Audit Log Schemas ==============

class AuditLogResponse(BaseModel):
    """Audit log entry response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    timestamp: datetime
    action: str
    resource_type: str
    resource_id: Optional[uuid.UUID]
    changes: Dict[str, Any]
    user_id: Optional[uuid.UUID]
    user_email: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]


class AuditLogListResponse(BaseModel):
    """List of audit logs response"""
    items: List[AuditLogResponse]
    total: int
    has_more: bool


# ============== Data Template Schemas ==============

class TemplateCategory(str):
    """Template categories"""
    GENERAL = "general"
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    LEGAL = "legal"
    ECOMMERCE = "ecommerce"
    EDUCATION = "education"
    HR = "hr"
    CODE = "code"
    NER = "ner"
    SENTIMENT = "sentiment"
    QA = "qa"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"


class TemplateVisibility(str):
    """Template visibility"""
    PRIVATE = "private"
    WORKSPACE = "workspace"
    PUBLIC = "public"


class SchemaFieldDefinition(BaseModel):
    """Schema field definition"""
    name: str
    type: str
    description: Optional[str] = None
    required: bool = True
    constraints: Optional[Dict[str, Any]] = None


class DataTemplateBase(BaseModel):
    """Base data template schema"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = "general"
    system_prompt: str = Field(..., min_length=1)
    schema_definition: List[SchemaFieldDefinition]
    few_shot_examples: List[Dict[str, Any]] = []
    default_model: str = "gpt-4o"
    default_language: str = "th"
    visibility: str = "private"


class DataTemplateCreate(DataTemplateBase):
    """Create data template request"""
    workspace_id: Optional[uuid.UUID] = None


class DataTemplateUpdate(BaseModel):
    """Update data template request"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    system_prompt: Optional[str] = None
    schema_definition: Optional[List[SchemaFieldDefinition]] = None
    few_shot_examples: Optional[List[Dict[str, Any]]] = None
    default_model: Optional[str] = None
    default_language: Optional[str] = None
    visibility: Optional[str] = None


class DataTemplateResponse(DataTemplateBase):
    """Data template response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    workspace_id: Optional[uuid.UUID]
    created_by: uuid.UUID
    creator_email: str
    usage_count: int
    average_quality_score: Optional[float]
    created_at: datetime
    updated_at: datetime


class DataTemplateListResponse(BaseModel):
    """List of data templates response"""
    items: List[DataTemplateResponse]
    total: int


class DataTemplateFilter(BaseModel):
    """Filter for data templates"""
    category: Optional[str] = None
    visibility: Optional[str] = None
    search: Optional[str] = None
