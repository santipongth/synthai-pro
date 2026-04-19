"""
SynthAI Pro Pydantic v2 Schemas.

This module exports all Pydantic schemas for request/response validation
in the FastAPI application.
"""

# Auth schemas
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

# Dataset schemas
from app.schemas.dataset import (
    DatasetColumn,
    DatasetCreate,
    DatasetDetailResponse,
    DatasetFormat,
    DatasetListResponse,
    DatasetResponse,
    DatasetStatus,
    DatasetUpdate,
    DatasetUploadResponse,
)

# Enhance schemas
from app.schemas.enhance import (
    EnhancePromptRequest,
    EnhancePromptResponse,
    EnhancementChange,
    EnhancementGoal,
    EnhancementTechnique,
    PromptAnalysis,
    PromptComparisonRequest,
    PromptComparisonResponse,
    PromptComparisonResult,
    PromptTemplate,
)

# Export schemas
from app.schemas.export import (
    ColumnMapping,
    ExportFilter,
    ExportFormat,
    ExportListResponse,
    ExportPreset,
    ExportRequest,
    ExportResponse,
    ExportSplitInfo,
    ExportStatus,
)

# Generate schemas
from app.schemas.generate import (
    FieldType,
    GeneratedSample,
    GenerateRequest,
    GenerateResponse,
    GenerationListResponse,
    GenerationRecordResponse,
    GenerationStatus,
    SchemaField,
)

# Judge schemas
from app.schemas.judge import (
    CriterionScore,
    EvaluationMetric,
    EvaluationStatus,
    EvaluationThreshold,
    JudgeCriteria,
    JudgeEvaluation,
    JudgeRequest,
    JudgeResponse,
    JudgeType,
    MetricScore,
    SampleEvaluation,
)

# Knowledge schemas
from app.schemas.knowledge import (
    ChunkingStrategy,
    KnowledgeChunkResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSearchResult,
    KnowledgeSourceCreate,
    KnowledgeSourceListResponse,
    KnowledgeSourceResponse,
    KnowledgeSourceStatus,
    KnowledgeSourceType,
    KnowledgeSourceUpdate,
)

# Review schemas
from app.schemas.review import (
    BulkReviewRequest,
    BulkReviewResponse,
    EditChange,
    EditHistoryResponse,
    ReviewAction,
    ReviewQueueItem,
    ReviewQueueResponse,
    ReviewRequest,
    ReviewResponse,
    ReviewStatus,
)

# Workspace & Collaboration schemas
from app.schemas.workspace import (
    # Workspace
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceResponse,
    WorkspaceDetailResponse,
    WorkspaceListResponse,
    WorkspaceMemberResponse,
    WorkspaceSettings,
    # Member Management
    MemberInviteRequest,
    MemberInviteResponse,
    MemberRoleUpdateRequest,
    MemberRemoveRequest,
    # Comments
    RecordCommentCreate,
    RecordCommentUpdate,
    RecordCommentResponse,
    RecordCommentThreadResponse,
    CommentListResponse,
    # Activity
    ActivityLogResponse,
    ActivityLogListResponse,
    # Webhooks
    WebhookCreate,
    WebhookUpdate,
    WebhookResponse,
    WebhookListResponse,
    WebhookDeliveryResponse,
    WebhookDeliveryListResponse,
    WebhookTestRequest,
    WebhookTestResponse,
    # API Keys
    ApiKeyCreate,
    ApiKeyUpdate,
    ApiKeyResponse,
    ApiKeyCreateResponse,
    ApiKeyListResponse,
    # Quality
    QualityReportResponse,
    QualityReportListResponse,
    QualityDimension,
    QualityComparison,
    # Audit
    AuditLogResponse,
    AuditLogListResponse,
    # Templates
    DataTemplateCreate,
    DataTemplateUpdate,
    DataTemplateResponse,
    DataTemplateListResponse,
    DataTemplateFilter,
    SchemaFieldDefinition,
)

__all__ = [
    # Auth
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "UserResponse",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "RefreshTokenRequest",
    # Dataset
    "DatasetCreate",
    "DatasetResponse",
    "DatasetListResponse",
    "DatasetDetailResponse",
    "DatasetUpdate",
    "DatasetUploadResponse",
    "DatasetColumn",
    "DatasetFormat",
    "DatasetStatus",
    # Generate
    "SchemaField",
    "GenerateRequest",
    "GenerateResponse",
    "GenerationRecordResponse",
    "GenerationListResponse",
    "GeneratedSample",
    "FieldType",
    "GenerationStatus",
    # Review
    "ReviewRequest",
    "ReviewResponse",
    "EditHistoryResponse",
    "ReviewAction",
    "ReviewStatus",
    "EditChange",
    "ReviewQueueItem",
    "ReviewQueueResponse",
    "BulkReviewRequest",
    "BulkReviewResponse",
    # Knowledge
    "KnowledgeSourceCreate",
    "KnowledgeSourceResponse",
    "KnowledgeChunkResponse",
    "KnowledgeSourceListResponse",
    "KnowledgeSourceUpdate",
    "KnowledgeSearchRequest",
    "KnowledgeSearchResponse",
    "KnowledgeSearchResult",
    "KnowledgeSourceType",
    "KnowledgeSourceStatus",
    "ChunkingStrategy",
    # Judge
    "JudgeRequest",
    "JudgeResponse",
    "JudgeEvaluation",
    "JudgeCriteria",
    "JudgeType",
    "EvaluationMetric",
    "EvaluationStatus",
    "CriterionScore",
    "MetricScore",
    "SampleEvaluation",
    "EvaluationThreshold",
    # Export
    "ExportRequest",
    "ExportResponse",
    "ExportListResponse",
    "ExportPreset",
    "ColumnMapping",
    "ExportFilter",
    "ExportSplitInfo",
    "ExportFormat",
    "ExportStatus",
    # Enhance
    "EnhancePromptRequest",
    "EnhancePromptResponse",
    "PromptAnalysis",
    "EnhancementChange",
    "EnhancementGoal",
    "EnhancementTechnique",
    "PromptTemplate",
    "PromptComparisonRequest",
    "PromptComparisonResponse",
    "PromptComparisonResult",
    # Workspace
    "WorkspaceCreate",
    "WorkspaceUpdate",
    "WorkspaceResponse",
    "WorkspaceDetailResponse",
    "WorkspaceListResponse",
    "WorkspaceMemberResponse",
    "WorkspaceSettings",
    # Member Management
    "MemberInviteRequest",
    "MemberInviteResponse",
    "MemberRoleUpdateRequest",
    "MemberRemoveRequest",
    # Comments
    "RecordCommentCreate",
    "RecordCommentUpdate",
    "RecordCommentResponse",
    "RecordCommentThreadResponse",
    "CommentListResponse",
    # Activity
    "ActivityLogResponse",
    "ActivityLogListResponse",
    # Webhooks
    "WebhookCreate",
    "WebhookUpdate",
    "WebhookResponse",
    "WebhookListResponse",
    "WebhookDeliveryResponse",
    "WebhookDeliveryListResponse",
    "WebhookTestRequest",
    "WebhookTestResponse",
    # API Keys
    "ApiKeyCreate",
    "ApiKeyUpdate",
    "ApiKeyResponse",
    "ApiKeyCreateResponse",
    "ApiKeyListResponse",
    # Quality
    "QualityReportResponse",
    "QualityReportListResponse",
    "QualityDimension",
    "QualityComparison",
    # Audit
    "AuditLogResponse",
    "AuditLogListResponse",
    # Templates
    "DataTemplateCreate",
    "DataTemplateUpdate",
    "DataTemplateResponse",
    "DataTemplateListResponse",
    "DataTemplateFilter",
    "SchemaFieldDefinition",
]
