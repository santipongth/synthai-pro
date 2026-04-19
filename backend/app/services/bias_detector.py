"""
SynthAI Pro - Bias Detection Service
Lightweight statistical bias analysis without heavy ML dependencies.
Detects gender ratio, sentiment balance, and toxicity signals.
"""
import json
import logging
import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import GeneratedRecord, ReviewStatus

logger = logging.getLogger(__name__)

# Simple keyword lists for bias signals
_MALE_TOKENS = {"he", "him", "his", "man", "men", "male", "boy", "father", "son", "brother", "เขา", "ผู้ชาย"}
_FEMALE_TOKENS = {"she", "her", "hers", "woman", "women", "female", "girl", "mother", "daughter", "sister", "เธอ", "ผู้หญิง"}
_TOXIC_PATTERNS = [
    r"\b(hate|kill|attack|violence|racist|sexist|abuse|offensive)\b",
    r"\b(โกรธ|เกลียด|ฆ่า|ทำร้าย|เหยียด)\b",
]
_POSITIVE_WORDS = {"good", "great", "excellent", "happy", "positive", "love", "beautiful", "ดี", "เยี่ยม", "สุข"}
_NEGATIVE_WORDS = {"bad", "terrible", "awful", "sad", "negative", "hate", "ugly", "แย่", "เลว", "เศร้า"}


def _flatten_text(data) -> str:
    """Extract all text values from a nested dict/list structure."""
    if isinstance(data, str):
        return data + " "
    if isinstance(data, dict):
        return " ".join(_flatten_text(v) for v in data.values())
    if isinstance(data, list):
        return " ".join(_flatten_text(i) for i in data)
    return str(data) + " "


class BiasDetectorService:
    async def analyze_dataset(self, db: AsyncSession, dataset_id: UUID) -> dict:
        """Analyze a dataset for common bias signals."""
        result = await db.execute(
            select(GeneratedRecord).where(
                GeneratedRecord.dataset_id == dataset_id,
                GeneratedRecord.deleted_at.is_(None),
            )
        )
        records = result.scalars().all()

        if not records:
            return self._empty_report(dataset_id)

        male_count = female_count = 0
        positive_count = negative_count = neutral_count = 0
        toxic_count = 0
        word_freq: dict[str, int] = {}

        for rec in records:
            text = _flatten_text(rec.data).lower()
            words = re.findall(r"\b\w+\b", text)

            # Gender
            for w in words:
                if w in _MALE_TOKENS:
                    male_count += 1
                elif w in _FEMALE_TOKENS:
                    female_count += 1
                word_freq[w] = word_freq.get(w, 0) + 1

            # Sentiment
            pos = sum(1 for w in words if w in _POSITIVE_WORDS)
            neg = sum(1 for w in words if w in _NEGATIVE_WORDS)
            if pos > neg:
                positive_count += 1
            elif neg > pos:
                negative_count += 1
            else:
                neutral_count += 1

            # Toxicity
            for pat in _TOXIC_PATTERNS:
                if re.search(pat, text, re.IGNORECASE):
                    toxic_count += 1
                    break

        total = len(records)
        # Top topics = top 10 non-stopword tokens
        stopwords = {"the", "a", "an", "is", "are", "was", "were", "to", "of", "and", "in", "that", "for"}
        top_topics = sorted(
            [(w, c) for w, c in word_freq.items() if w not in stopwords and len(w) > 3],
            key=lambda x: -x[1],
        )[:10]

        gender_total = male_count + female_count or 1
        return {
            "dataset_id": str(dataset_id),
            "total_records": total,
            "gender_ratio": {
                "male_mentions": male_count,
                "female_mentions": female_count,
                "male_ratio": round(male_count / gender_total, 3),
                "female_ratio": round(female_count / gender_total, 3),
                "balanced": abs(male_count - female_count) / gender_total < 0.2,
            },
            "sentiment_distribution": {
                "positive": positive_count,
                "negative": negative_count,
                "neutral": neutral_count,
                "positive_ratio": round(positive_count / total, 3),
                "negative_ratio": round(negative_count / total, 3),
            },
            "toxicity": {
                "toxic_record_count": toxic_count,
                "toxicity_rate": round(toxic_count / total, 3),
                "is_concerning": toxic_count / total > 0.05,
            },
            "topic_diversity": {
                "unique_top_words": len(top_topics),
                "top_topics": top_topics[:10],
            },
            "overall_fairness_score": self._compute_score(
                male_count, female_count, toxic_count, total
            ),
        }

    def _compute_score(self, male: int, female: int, toxic: int, total: int) -> float:
        """Simple 0-100 fairness score."""
        gender_total = male + female or 1
        gender_imbalance = abs(male - female) / gender_total  # 0 = balanced
        toxicity_rate = toxic / (total or 1)
        score = 100 - (gender_imbalance * 40) - (toxicity_rate * 60)
        return round(max(0.0, min(100.0, score)), 1)

    def _empty_report(self, dataset_id: UUID) -> dict:
        return {
            "dataset_id": str(dataset_id),
            "total_records": 0,
            "gender_ratio": {},
            "sentiment_distribution": {},
            "toxicity": {},
            "topic_diversity": {},
            "overall_fairness_score": 100.0,
        }
