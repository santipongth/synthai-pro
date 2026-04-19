"""
SynthAI Pro - Webhook Delivery Task
Celery task for reliable webhook delivery with exponential backoff retry.
"""

import json
import logging
import hmac
import hashlib
from datetime import datetime
from typing import Dict, Any

from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name="app.tasks.webhook_task.deliver_webhook",
    max_retries=5,
    default_retry_delay=60,
    queue="default",
)
def deliver_webhook(
    self,
    webhook_id: str,
    event: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Deliver a webhook with exponential backoff retry.

    Retry schedule: 1min -> 2min -> 4min -> 8min -> 16min
    Max attempts: 6 (initial + 5 retries)
    """
    import asyncio

    async def _deliver():
        import httpx
        from sqlalchemy import select
        from app.db.session import AsyncSessionLocal
        from app.models.workspace import Webhook, WebhookDelivery

        async with AsyncSessionLocal() as db:
            # Load webhook
            result = await db.execute(select(Webhook).where(Webhook.id == webhook_id))
            webhook = result.scalar_one_or_none()

            if not webhook or not webhook.is_active:
                logger.info("Webhook %s not found or inactive, skipping", webhook_id)
                return {"status": "skipped", "reason": "webhook_not_found_or_inactive"}

            # Create delivery record
            delivery = WebhookDelivery(
                webhook_id=webhook.id,
                event=event,
                payload=payload,
                status="pending",
            )
            db.add(delivery)
            await db.commit()
            await db.refresh(delivery)

            # Build signature
            payload_bytes = json.dumps(payload, sort_keys=True, default=str).encode()
            signature = hmac.new(
                webhook.secret.encode(),
                payload_bytes,
                hashlib.sha256
            ).hexdigest()

            headers = {
                "Content-Type": "application/json",
                "X-SynthAI-Signature": f"sha256={signature}",
                "X-SynthAI-Event": event,
                "X-SynthAI-Delivery": str(delivery.id),
            }

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        webhook.url,
                        content=payload_bytes,
                        headers=headers,
                    )

                delivery.status = "success" if response.status_code < 400 else "failed"
                delivery.status_code = response.status_code
                delivery.response_body = response.text[:1000]
                delivery.completed_at = datetime.utcnow()

                webhook.last_triggered_at = datetime.utcnow()
                await db.commit()

                if response.status_code >= 400:
                    raise Exception(f"Webhook returned HTTP {response.status_code}")

                logger.info(
                    "Webhook %s delivered successfully (HTTP %d)",
                    webhook_id,
                    response.status_code,
                )
                return {"status": "success", "http_status": response.status_code}

            except Exception as exc:
                delivery.status = "failed"
                delivery.error_message = str(exc)[:500]
                delivery.completed_at = datetime.utcnow()
                await db.commit()
                raise

    try:
        return asyncio.run(_deliver())

    except Exception as exc:
        retry_num = self.request.retries
        if retry_num < self.max_retries:
            # Exponential backoff: 60s, 120s, 240s, 480s, 960s
            countdown = 60 * (2 ** retry_num)
            logger.warning(
                "Webhook %s delivery failed (attempt %d/%d), retrying in %ds: %s",
                webhook_id,
                retry_num + 1,
                self.max_retries + 1,
                countdown,
                exc,
            )
            raise self.retry(exc=exc, countdown=countdown)
        else:
            logger.error(
                "Webhook %s delivery failed after all retries: %s", webhook_id, exc
            )
            raise MaxRetriesExceededError(
                f"Webhook delivery failed after {self.max_retries + 1} attempts"
            )


def trigger_webhook_event(workspace_id: str, event: str, payload: Dict[str, Any]) -> None:
    """
    Helper to trigger webhook delivery for all active webhooks in a workspace.
    Call this from API endpoints after generation/review completion.
    """
    import asyncio

    async def _find_and_trigger():
        from sqlalchemy import select
        from app.db.session import AsyncSessionLocal
        from app.models.workspace import Webhook

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Webhook).where(
                    Webhook.workspace_id == workspace_id,
                    Webhook.is_active == True,
                    Webhook.events.contains([event]),
                )
            )
            webhooks = result.scalars().all()

            for webhook in webhooks:
                deliver_webhook.delay(
                    webhook_id=str(webhook.id),
                    event=event,
                    payload=payload,
                )

    asyncio.run(_find_and_trigger())
