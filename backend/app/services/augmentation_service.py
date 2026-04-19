"""
SynthAI Pro - Data Augmentation Service
Generate paraphrased / formality-shifted / back-translated variants of approved records.
"""
import json
import logging
import re
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.dataset import GeneratedRecord, ReviewStatus

logger = logging.getLogger(__name__)

AUGMENTATION_PROMPTS = {
    "paraphrase": (
        "Rewrite the following JSON record by paraphrasing the text values while keeping "
        "the exact same JSON structure and meaning. Return ONLY valid JSON, no explanation."
    ),
    "formality_formal": (
        "Rewrite the text values in this JSON record in a formal / professional tone. "
        "Preserve the JSON structure exactly. Return ONLY valid JSON."
    ),
    "formality_informal": (
        "Rewrite the text values in this JSON record in a casual / conversational tone. "
        "Preserve the JSON structure exactly. Return ONLY valid JSON."
    ),
    "backtranslation": (
        "Translate all text values in this JSON record to English, then back to Thai "
        "(or vice-versa if already English), introducing natural variation. "
        "Preserve the JSON structure. Return ONLY valid JSON."
    ),
}


class AugmentationService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None and settings.openai_api_key:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    async def _augment_one(self, data: dict, method: str) -> Optional[dict]:
        client = self._get_client()
        if not client:
            return data  # no-op fallback

        system_prompt = AUGMENTATION_PROMPTS.get(method, AUGMENTATION_PROMPTS["paraphrase"])
        try:
            resp = await client.chat.completions.create(
                model=settings.openai_default_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
                ],
                temperature=0.8,
                max_tokens=2048,
            )
            raw = (resp.choices[0].message.content or "").strip()
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                return json.loads(match.group())
        except Exception as exc:
            logger.warning(f"Augmentation LLM call failed: {exc}")
        return None

    async def augment_dataset(
        self,
        db: AsyncSession,
        dataset_id: UUID,
        method: str,
        factor: int = 2,
        quality_threshold: float = 0.7,
    ) -> int:
        """
        Create (factor-1) augmented copies of each approved record that meets
        the quality threshold.
        """
        result = await db.execute(
            select(GeneratedRecord).where(
                GeneratedRecord.dataset_id == dataset_id,
                GeneratedRecord.review_status == ReviewStatus.APPROVED,
                GeneratedRecord.quality_score >= quality_threshold,
                GeneratedRecord.is_duplicate == False,
                GeneratedRecord.deleted_at.is_(None),
            )
        )
        sources = result.scalars().all()

        created = 0
        for src in sources:
            for _ in range(factor - 1):
                aug_data = await self._augment_one(src.data, method)
                if aug_data is None:
                    continue
                new_rec = GeneratedRecord(
                    dataset_id=dataset_id,
                    data=aug_data,
                    raw_output=f"[AUGMENTED via {method}]",
                    quality_score=(src.quality_score or 0.75) * 0.9,
                    review_status=ReviewStatus.PENDING,
                    parent_record_id=src.id,
                    version=1,
                )
                db.add(new_rec)
                created += 1

        if created:
            await db.commit()
        return created
