"""
Main API Router Configuration

This module defines the main API router and includes all sub-routers
for the SynthAI Pro application.
"""

from fastapi import APIRouter

from app.api import auth, datasets, generate, judge, review, knowledge, enhance, export, analytics
from app.api import workspaces, webhooks, api_keys, users
from app.api import deduplication, augmentation, scheduled_jobs, bias, oauth, pii, notifications

# Main API router
api_router = APIRouter()

# Include all sub-routers with appropriate prefixes and tags
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["Datasets"])
api_router.include_router(generate.router, prefix="/generate", tags=["Generation"])
api_router.include_router(judge.router, prefix="/judge", tags=["Judging"])
api_router.include_router(review.router, prefix="/review", tags=["Review"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge Base"])
api_router.include_router(enhance.router, prefix="/enhance-prompt", tags=["Enhancement"])
api_router.include_router(export.router, prefix="/export", tags=["Export"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])

# User profile endpoints
api_router.include_router(users.router, prefix="/users", tags=["Users"])

# Workspace + collaboration (workspace UI is gone, but api_keys/webhooks
# are scoped to workspace_id, so the list endpoint is retained for that lookup)
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["Workspaces"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])
api_router.include_router(api_keys.router, prefix="/api-keys", tags=["API Keys"])

# Feature routers
api_router.include_router(deduplication.router, prefix="/datasets", tags=["Deduplication"])
api_router.include_router(augmentation.router, prefix="/datasets", tags=["Augmentation"])
api_router.include_router(bias.router, prefix="", tags=["Bias Detection"])
api_router.include_router(scheduled_jobs.router, prefix="/scheduled-jobs", tags=["Scheduled Jobs"])
api_router.include_router(oauth.router, prefix="/oauth", tags=["OAuth"])
api_router.include_router(pii.router, prefix="", tags=["PII Detection"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
