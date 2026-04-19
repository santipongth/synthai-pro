"""
SynthAI Pro - Semantic Deduplication Service
Uses OpenAI embeddings + cosine similarity to find near-duplicate records.
"""
import json
import logging
from typing import List
from uuid import UUID

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.dataset import GeneratedRecord, ReviewStatus

logger = logging.getLogger(__name__)


class DeduplicationService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None and settings.openai_api_key:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    async def _embed_texts(self, texts: List[str]) -> List[List[float]]:
        client = self._get_client()
        if not client:
            logger.warning("No OpenAI API key — using random embeddings for dedup")
            return [np.random.default_rng(hash(t) % (2**32)).random(512).tolist() for t in texts]

        # Batch in groups of 100
        all_embeddings: List[List[float]] = []
        for i in range(0, len(texts), 100):
            batch = [t[:8000] for t in texts[i : i + 100]]
            result = await client.embeddings.create(
                model="text-embedding-3-small",
                input=batch,
                dimensions=512,
            )
            all_embeddings.extend(r.embedding for r in result.data)
        return all_embeddings

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        na, nb = np.array(a, dtype=float), np.array(b, dtype=float)
        denom = np.linalg.norm(na) * np.linalg.norm(nb)
        return float(np.dot(na, nb) / denom) if denom > 1e-9 else 0.0

    async def find_duplicates(
        self,
        db: AsyncSession,
        dataset_id: UUID,
        threshold: float = 0.92,
    ) -> dict:
        """Find near-duplicate records using cosine similarity of embeddings."""
        result = await db.execute(
            select(GeneratedRecord).where(
                GeneratedRecord.dataset_id == dataset_id,
                GeneratedRecord.is_duplicate == False,
                GeneratedRecord.deleted_at.is_(None),
            )
        )
        records = result.scalars().all()

        if len(records) < 2:
            return {"duplicate_count": 0, "total_records": len(records), "pairs": []}

        texts = [json.dumps(r.data, ensure_ascii=False)[:2000] for r in records]
        embeddings = await self._embed_texts(texts)

        pairs = []
        for i in range(len(records)):
            for j in range(i + 1, len(records)):
                sim = self._cosine_similarity(embeddings[i], embeddings[j])
                if sim >= threshold:
                    pairs.append(
                        {
                            "id1": str(records[i].id),
                            "id2": str(records[j].id),
                            "similarity": round(sim, 4),
                        }
                    )

        return {
            "duplicate_count": len(pairs),
            "total_records": len(records),
            "pairs": pairs,
        }

    async def mark_duplicates(self, db: AsyncSession, pairs: List[dict]) -> int:
        """Mark the second record in each duplicate pair."""
        marked = 0
        for pair in pairs:
            result = await db.execute(
                select(GeneratedRecord).where(GeneratedRecord.id == UUID(pair["id2"]))
            )
            record = result.scalar_one_or_none()
            if record and not record.is_duplicate:
                record.is_duplicate = True
                record.duplicate_of_id = UUID(pair["id1"])
                marked += 1
        if marked:
            await db.commit()
        return marked

    async def remove_duplicates(self, db: AsyncSession, dataset_id: UUID) -> int:
        """Soft-delete all records flagged as is_duplicate for a dataset."""
        from datetime import datetime

        result = await db.execute(
            select(GeneratedRecord).where(
                GeneratedRecord.dataset_id == dataset_id,
                GeneratedRecord.is_duplicate == True,
                GeneratedRecord.deleted_at.is_(None),
            )
        )
        records = result.scalars().all()
        for r in records:
            r.deleted_at = datetime.utcnow()
        if records:
            await db.commit()
        return len(records)
