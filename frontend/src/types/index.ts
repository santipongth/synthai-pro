// SynthAI Pro – TypeScript types mirroring backend Pydantic schemas

// ─── Auth ─────────────────────────────────────────────────────────────────────

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  username?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// ─── User ─────────────────────────────────────────────────────────────────────

export type UserRole = 'admin' | 'member' | 'viewer';

export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
  updated_at?: string;
}

export interface UserUsage {
  api_calls_total: number;
  api_calls_this_month: number;
  storage_used: number;
  storage_limit: number;
  records_generated: number;
  records_limit: number;
}

// ─── Dataset ──────────────────────────────────────────────────────────────────

export type DatasetStatus = 'draft' | 'active' | 'archived' | 'processing' | 'error';

export type QualityLevel = 'low' | 'medium' | 'high' | 'premium';

export interface Dataset {
  id: string;
  name: string;
  description?: string;
  status: DatasetStatus;
  target_record_count: number;
  quality_level: QualityLevel;
  owner_id: string;
  workspace_id?: string;
  template_id?: string;
  generation_config?: Record<string, unknown>;
  records_generated: number;
  records_approved: number;
  records_rejected: number;
  created_at: string;
  updated_at?: string;
}

export interface DatasetCreate {
  name: string;
  description?: string;
  target_record_count?: number;
  quality_level?: QualityLevel;
  generation_config?: Record<string, unknown>;
}

export interface DatasetUpdate {
  name?: string;
  description?: string;
  status?: DatasetStatus;
  target_record_count?: number;
  quality_level?: QualityLevel;
}

// ─── Generated Records ────────────────────────────────────────────────────────

export type ReviewStatus = 'pending' | 'approved' | 'rejected' | 'flagged';

export interface GeneratedRecord {
  id: string;
  dataset_id: string;
  data: Record<string, unknown>;
  raw_output?: string;
  quality_score?: number;
  confidence_score?: number;
  review_status: ReviewStatus;
  reviewed_by?: string;
  review_notes?: string;
  generation_job_id?: string;
  metadata?: Record<string, unknown>;
  version: number;
  created_at: string;
  updated_at?: string;
}

// ─── Generation ───────────────────────────────────────────────────────────────

export type GenerationStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';

export interface GenerationParams {
  prompt: string;
  dataset_id?: string;
  models?: string[];
  temperature?: number;
  max_tokens?: number;
  record_count?: number;
  use_knowledge_base?: boolean;
  enable_hitl?: boolean;
}

export interface LLMResponse {
  model: string;
  content: string;
  tokens_used: number;
  latency_ms: number;
}

export interface ConsensusData {
  level: string;
  score: number;
  selected_response: string;
}

export interface GenerationResult {
  generation_id: string;
  prompt: string;
  responses: LLMResponse[];
  consensus: ConsensusData;
  selected_response: string;
  rag_context?: string;
}

export interface GenerationJob {
  id: string;
  dataset_id: string;
  status: GenerationStatus;
  progress: number;
  records_generated: number;
  records_failed: number;
  error_message?: string;
  estimated_tokens?: number;
  estimated_cost?: number;
  actual_tokens?: number;
  actual_cost?: number;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

export interface QuotaStatus {
  daily_limit: number;
  used_today: number;
  remaining: number;
  reset_at: string;
  demo_mode?: boolean;
  providers_configured?: {
    openai?: boolean;
    anthropic?: boolean;
    gemini?: boolean;
  };
}

// ─── Review ───────────────────────────────────────────────────────────────────

export interface ReviewStats {
  pending: number;
  approved: number;
  rejected: number;
  flagged: number;
  approval_rate: number;
  total_reviewed: number;
}

// ─── Judge / Evaluation ───────────────────────────────────────────────────────

export interface DimensionScore {
  dimension: string;
  score: number;
  weight: number;
  feedback?: string;
}

export interface EvaluationResult {
  overall_score: number;
  weighted_score: number;
  dimensions: DimensionScore[];
  decision: 'excellent' | 'good' | 'acceptable' | 'poor' | 'rejected';
  feedback?: string;
}

// ─── Knowledge Base ───────────────────────────────────────────────────────────

export type KnowledgeSourceType = 'text' | 'pdf' | 'url' | 'api';

export interface KnowledgeSource {
  id: string;
  name: string;
  description?: string;
  source_type: KnowledgeSourceType;
  content?: string;
  file_path?: string;
  url?: string;
  chunk_count: number;
  is_active: boolean;
  created_at: string;
}

// ─── Chat ─────────────────────────────────────────────────────────────────────

export type MessageRole = 'user' | 'assistant' | 'system';

export interface ChatMessage {
  id?: string;
  role: MessageRole;
  content: string;
  timestamp?: string;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  context?: string;
}

export interface ChatResponse {
  message: string;
  conversation_id: string;
  tokens_used?: number;
}

// ─── Export ───────────────────────────────────────────────────────────────────

export type ExportFormat = 'json' | 'csv' | 'xlsx' | 'jsonl';

export interface ExportRequest {
  dataset_id: string;
  format: ExportFormat;
  include_metadata?: boolean;
  filter_status?: ReviewStatus;
}

export interface ExportResponse {
  download_url: string;
  file_name: string;
  record_count: number;
  file_size_bytes: number;
}

// ─── Workspace ────────────────────────────────────────────────────────────────

export type WorkspaceRole = 'owner' | 'admin' | 'editor' | 'viewer';

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  description?: string;
  owner_id: string;
  plan_id: string;
  created_at: string;
}

export interface WorkspaceMember {
  id: string;
  workspace_id: string;
  user_id: string;
  role: WorkspaceRole;
  user?: User;
  joined_at?: string;
}

// ─── Analytics ────────────────────────────────────────────────────────────────

export interface UsageMetrics {
  date: string;
  generations: number;
  tokens: number;
  cost: number;
  approved: number;
  rejected: number;
}

export interface ModelPerformance {
  model: string;
  accuracy: number;
  avg_tokens: number;
  avg_latency_ms: number;
  usage_count: number;
}

export interface QualityMetrics {
  accuracy: number;
  relevance: number;
  coherence: number;
  completeness: number;
  safety: number;
  overall: number;
}

// ─── API Key ──────────────────────────────────────────────────────────────────

export interface ApiKey {
  id: string;
  name: string;
  key_preview: string;
  created_at: string;
  last_used_at?: string;
  is_active: boolean;
}

// ─── Pagination ───────────────────────────────────────────────────────────────

export interface PaginationMeta {
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

// ─── UI Helpers ───────────────────────────────────────────────────────────────

export interface ToastOptions {
  title?: string;
  description?: string;
  variant?: 'default' | 'success' | 'warning' | 'destructive';
  duration?: number;
}

export type SortDirection = 'asc' | 'desc';

export interface FilterOptions {
  search?: string;
  status?: string;
  sortBy?: string;
  sortDir?: SortDirection;
  page?: number;
  size?: number;
}
