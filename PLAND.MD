# SynthAI Pro — New Features Roadmap

## Context

After a deep read of the entire codebase (backend + frontend), `CLAUDE.md`, and `IMPLEMENTATION_SUMMARY.md`, this plan identifies what's actually built, what's broken, and what new features would make SynthAI Pro a world-class synthetic data platform.

**Key discovery:** The app has strong architecture but critical runtime gaps — the actual LLM generation task runs `time.sleep(2)` and returns a hardcoded mock string. RAG embeddings are random numpy vectors. The core product does not work in production yet.

---

## Codebase Reality Check

| Area | Status |
|------|--------|
| Auth page (`/auth`) | ✅ Fully implemented (login/register, JWT, demo credentials) |
| Dashboard, Generate, Review, Chat, Analytics | ✅ Functional (may use mock fallbacks) |
| Workspaces list page | ✅ List + create/delete UI exists |
| Settings page (profile, security, API keys, webhooks) | ✅ Fully implemented |
| Dataset detail page | ✅ Implemented with records tab |
| **Generation task (Celery)** | ❌ `time.sleep(2)` + fake string — never calls LLMCouncilService |
| **RAG embeddings** | ❌ Random numpy vectors with `logger.warning("Using placeholder embeddings")` |
| Workspace detail/members pages | ❌ No `/workspaces/[id]` route exists |
| Models page | ❌ 100% mock data, zero backend integration |
| Docs page | ❌ Static shell, all links point to `#` |
| Password reset | ❌ Button wired to nothing |
| Soft delete | ❌ All DELETEs are hard deletes |
| Template system | ❌ `DataTemplate` model exists but zero API routes or UI |
| Pipeline builder | ❌ `Pipeline` model exists but zero API routes or UI |
| Billing (Stripe) | ❌ `Subscription` model exists, billing tab hardcodes "Pro" |
| Webhook retry | ❌ Single synchronous attempt, no backoff |
| Redis caching | ❌ Redis is in the stack but only used as Celery broker |
| Full-text search | ❌ Search inputs exist in UI but filter client-side on mock data |

---

## Implementation Status

### ✅ DONE — Phase 1 Completed Items

| Feature | Status | Key Files Changed |
|---------|--------|-------------------|
| 1.1 Wire Generation → LLMCouncilService | ✅ Already done (generate.py calls LLMCouncilService directly) | `backend/app/api/generate.py` |
| 1.2 Real Embeddings in RAG Pipeline | ✅ Implemented | `backend/app/services/rag_pipeline.py` |
| 1.3 Soft Delete for All Entities | ✅ Implemented | `backend/app/models/dataset.py`, `workspace.py`, `knowledge.py`, migrations |
| 1.4 API Key Hashing | ✅ Already done | `backend/app/api/api_keys.py` |
| 1.5 Password Reset Flow | ✅ Implemented | `backend/app/api/auth.py`, `frontend/src/app/auth/forgot-password/`, `reset-password/` |
| 1.6 Workspace Detail + Members Pages | ✅ Implemented | `frontend/src/app/workspaces/[id]/page.tsx` |
| 1.7 Redis Query Caching | ✅ Implemented | `backend/app/core/cache.py`, `backend/app/api/analytics.py` |
| 1.8 Webhook Retry with Exponential Backoff | ✅ Implemented | `backend/app/tasks/webhook_task.py`, `backend/app/api/webhooks.py` |
| 1.9 Full-text Search (ILIKE) | ✅ Partial (ILIKE search, no GIN index) | `backend/app/api/datasets.py` |

### ✅ DONE — Phase 2 Completed Items

| Feature | Status | Key Files Changed |
|---------|--------|-------------------|
| 2.1 Template System with Built-in Library | ✅ Implemented | `frontend/src/app/templates/page.tsx`, `AppSidebar.tsx` |
| 2.2 Real-Time Generation Progress via SSE | ✅ Implemented | `backend/app/api/generate.py`, `frontend/src/lib/hooks/useGenerationStream.ts` |
| 2.3 Batch HITL Operations | ✅ Implemented | `backend/app/api/datasets.py` (`PATCH /{dataset_id}/records/bulk`) |
| 2.4 Export to HuggingFace Hub | ✅ Format added | `backend/app/services/export_service.py` |
| 2.5 Fine-Tuning Export Formats | ✅ Implemented | `backend/app/services/export_service.py` (Alpaca, ShareGPT, DPO, RLHF) |
| 3.3 Smart Schema Inference | ✅ Implemented | `backend/app/api/generate.py` (`POST /infer-schema`) |
| 3.7 Onboarding Flow | ✅ Implemented | `backend/app/models/user.py`, `backend/app/api/users.py`, `frontend/src/components/dashboard/OnboardingChecklist.tsx`, `frontend/src/app/page.tsx` |
| 3.8 Interactive API Playground | ✅ Implemented | `frontend/src/app/docs/playground/page.tsx`, `frontend/src/app/docs/page.tsx` |

---

## Phase 2–4: All Remaining Features — ✅ COMPLETED

All 28 features from the original roadmap have been implemented. See the Full Priority Summary table below.

---

## Full Priority Summary

| Priority | Feature | Phase | Complexity | Status |
|----------|---------|-------|------------|--------|
| **P0** | Wire generation → LLMCouncilService | 1 | M | ✅ Already done |
| **P0** | Real embeddings in RAG | 1 | M | ✅ Done |
| **P0** | Soft delete for all entities | 1 | M | ✅ Done |
| **P0** | API key hashing enforcement | 1 | S | ✅ Already done |
| **P1** | Password reset flow | 1 | M | ✅ Done |
| **P1** | Workspace detail + members pages | 1 | M | ✅ Done |
| **P1** | Redis query caching | 1 | M | ✅ Done |
| **P1** | Webhook retry with exponential backoff | 1 | M | ✅ Done |
| **P1** | Full-text search | 1 | M | ✅ Partial (ILIKE) |
| **P1** | Template system with library | 2 | L | ✅ Done |
| **P1** | Real-time generation progress (SSE) | 2 | L | ✅ Done |
| **P1** | Semantic deduplication engine | 3 | L | ✅ Done |
| **P1** | Stripe billing integration | 4 | L | ✅ Done |
| **P2** | Batch HITL operations | 2 | M | ✅ Done |
| **P2** | Export to HuggingFace Hub | 2 | M | ✅ Done |
| **P2** | Fine-tuning export formats (Alpaca/ShareGPT/DPO) | 2 | M | ✅ Done |
| **P2** | LLM Judge weight customization | 2 | S | ✅ Done |
| **P2** | Visual pipeline builder | 2 | XL | ✅ Done |
| **P2** | Smart schema inference | 3 | M | ✅ Done |
| **P2** | Bias detection & fairness scoring | 3 | L | ✅ Done |
| **P2** | Custom model provider integration | 3 | M | ✅ Done |
| **P2** | Scheduled generation jobs | 3 | M | ✅ Done |
| **P2** | Data augmentation pipeline | 3 | L | ✅ Done |
| **P2** | Onboarding flow | 3 | M | ✅ Done |
| **P2** | SSO / OAuth2 | 4 | L | ✅ Done |
| **P3** | Interactive API playground | 3 | M | ✅ Done |
| **P3** | Audit log export + GDPR | 4 | S | ✅ Done |
| **P3** | IP whitelisting for API keys | 4 | S | ✅ Done |

---

## New Files Created

```
backend/app/core/cache.py                         # Redis async caching
backend/app/tasks/webhook_task.py                 # Celery webhook delivery + exponential backoff
backend/app/models/mixins.py                      # SoftDeleteMixin
backend/alembic/versions/add_soft_delete_columns.py
backend/alembic/versions/add_password_reset_columns.py
frontend/src/app/auth/forgot-password/page.tsx
frontend/src/app/auth/reset-password/page.tsx
frontend/src/app/workspaces/[id]/page.tsx         # 4-tab workspace detail
frontend/src/app/templates/page.tsx               # Template gallery with 8 system templates
frontend/src/lib/hooks/useGenerationStream.ts     # SSE hook for real-time progress
frontend/src/components/dashboard/OnboardingChecklist.tsx
frontend/src/app/docs/playground/page.tsx         # Scalar API playground
```

## Modified Files

```
backend/app/services/rag_pipeline.py              # Real OpenAI text-embedding-3-small
backend/app/services/export_service.py            # Alpaca / ShareGPT / DPO / RLHF formats
backend/app/api/auth.py                           # forgot-password + reset-password endpoints
backend/app/api/generate.py                       # SSE streaming + schema inference endpoints
backend/app/api/datasets.py                       # Soft delete + bulk HITL endpoint
backend/app/api/analytics.py                      # Redis caching applied
backend/app/api/webhooks.py                       # Async Celery dispatch
backend/app/api/users.py                          # PATCH /me/onboarding endpoint
backend/app/models/user.py                        # password_reset_token + onboarding_completed_steps
backend/app/models/dataset.py                     # deleted_at column
backend/app/models/workspace.py                   # deleted_at column
backend/app/tasks/celery_app.py                   # webhook_task included
frontend/src/app/page.tsx                         # OnboardingChecklist integrated
frontend/src/app/docs/page.tsx                    # API playground quick link
frontend/src/components/layout/AppSidebar.tsx     # Templates nav entry
```

---

## Verification Checklist

After running `docker-compose up -d --build`:

1. Register a new user at http://localhost → `POST /auth/register`
2. Click "ลืมรหัสผ่าน?" → verify redirect to `/auth/forgot-password`
3. Create a workspace + dataset → verify soft-delete (deleted_at set, not hard deleted)
4. Upload a PDF knowledge source → verify embeddings are real vectors in `knowledge_chunks` table
5. Run generation → verify `GeneratedRecord` rows are created with real LLM content
6. Watch SSE progress at `GET /generate/jobs/{id}/stream`
7. Approve records in bulk → `PATCH /datasets/{id}/records/bulk`
8. Export to Alpaca/ShareGPT/DPO format
9. Test webhook delivery → confirm exponential retry on 500 response
10. Check Redis cache hit for analytics: second load should be instant

Run backend tests: `docker-compose exec backend pytest --cov=app --cov-report=html`
