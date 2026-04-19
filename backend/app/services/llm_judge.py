"""
LLM Judge Service — 5-Dimension Quality Evaluation
===================================================

Implements Stage 2 of the SynthAI Pro generation pipeline.

Evaluation Dimensions (weights match product spec / screenshot):
  1. Schema Compliance      25 %  — Is the structure correct per schema?
  2. Language Quality       25 %  — Is language correct and natural?
  3. Cultural Appropriateness 20 % — Appropriate for Thai/Asian context?
  4. Factual Consistency    15 %  — Is data consistent, non-contradictory?
  5. Task Relevance         15 %  — Does it match the defined task?

Automatic Decision Thresholds:
  ≥ 90 %  →  ✅  Auto-Approve   (อนุมัติอัตโนมัติ)
  70-89 % →  👁  HITL Review    (ส่ง Human-in-the-Loop)
  50-69 % →  ⚠   Priority Review (ตรวจสอบลำดับความสำคัญ)
  < 50 %  →  ❌  Auto-Reject    (ปฏิเสธอัตโนมัติ)

The judge sends a structured JSON prompt to an LLM and parses the scores.
A rule-based fallback is used when no LLM key is configured.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from ..config import settings
from ..core.llm_client import LLMMessage, OpenAIClient, GoogleAIClient

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Domain types
# ---------------------------------------------------------------------------

class JudgeDecision(str, Enum):
    AUTO_APPROVE    = "auto_approve"     # ≥ 90 %
    HITL_REVIEW     = "hitl_review"      # 70-89 %
    PRIORITY_REVIEW = "priority_review"  # 50-69 %
    AUTO_REJECT     = "auto_reject"      # < 50 %


@dataclass
class DimensionScore:
    """Score for one evaluation dimension."""
    name: str
    weight: float          # 0.0 – 1.0
    raw_score: float       # 0.0 – 1.0  (as given by judge)
    weighted_score: float  # raw_score × weight
    feedback: str = ""


@dataclass
class JudgeResult:
    """Complete evaluation result for one generated item."""
    # Scores
    overall_score: float              # weighted sum of all dimension scores (0-1)
    overall_pct: float                # overall_score × 100  (for display)
    dimensions: List[DimensionScore]

    # Decision
    decision: JudgeDecision
    decision_label: str               # human-readable Thai/English label

    # Context
    prompt: str
    response: str
    schema: Optional[Dict[str, Any]]

    # Meta
    judge_model: str
    evaluated_at: datetime = field(default_factory=datetime.utcnow)
    raw_judge_output: str = ""
    fallback_used: bool = False       # True when rule-based fallback was applied

    # From council (optional — passed through)
    consensus_level: Optional[str] = None
    consensus_score: Optional[float] = None


# ---------------------------------------------------------------------------
# Dimension definitions
# ---------------------------------------------------------------------------

DIMENSIONS: Dict[str, Dict[str, Any]] = {
    "schema_compliance": {
        "weight": 0.25,
        "label": "Schema Compliance",
        "description": (
            "Does the response strictly follow the required schema/format? "
            "Check field names, data types, required fields, and structure."
        ),
    },
    "language_quality": {
        "weight": 0.25,
        "label": "Language Quality",
        "description": (
            "Is the language grammatically correct, natural, and fluent? "
            "Check for coherence, readability, and appropriate register."
        ),
    },
    "cultural_appropriateness": {
        "weight": 0.20,
        "label": "Cultural Appropriateness",
        "description": (
            "Is the content culturally appropriate for Thai/Asian context? "
            "Check for cultural sensitivity, local conventions, and relevance."
        ),
    },
    "factual_consistency": {
        "weight": 0.15,
        "label": "Factual Consistency",
        "description": (
            "Is the data internally consistent and non-contradictory? "
            "Check that facts, names, dates, and figures are coherent throughout."
        ),
    },
    "task_relevance": {
        "weight": 0.15,
        "label": "Task Relevance",
        "description": (
            "Does the response directly address the task/prompt? "
            "Check alignment with the original intent and requirements."
        ),
    },
}

# Verify weights sum to 1.0
_weight_sum = sum(d["weight"] for d in DIMENSIONS.values())
assert abs(_weight_sum - 1.0) < 1e-6, f"Dimension weights must sum to 1.0, got {_weight_sum}"

# Decision thresholds (as fractions 0-1)
THRESHOLDS = {
    JudgeDecision.AUTO_APPROVE:    0.90,
    JudgeDecision.HITL_REVIEW:     0.70,
    JudgeDecision.PRIORITY_REVIEW: 0.50,
    JudgeDecision.AUTO_REJECT:     0.00,
}

DECISION_LABELS = {
    JudgeDecision.AUTO_APPROVE:    "✅ Auto-Approve (อนุมัติอัตโนมัติ)",
    JudgeDecision.HITL_REVIEW:     "👁 HITL Review (ส่งตรวจสอบโดยมนุษย์)",
    JudgeDecision.PRIORITY_REVIEW: "⚠ Priority Review (ตรวจสอบลำดับความสำคัญ)",
    JudgeDecision.AUTO_REJECT:     "❌ Auto-Reject (ปฏิเสธอัตโนมัติ)",
}


# ---------------------------------------------------------------------------
# LLMJudgeService
# ---------------------------------------------------------------------------

class LLMJudgeService:
    """
    Evaluate a generated item across 5 dimensions using an LLM judge.

    Quick example::

        judge = LLMJudgeService()
        result = await judge.evaluate(
            prompt="Generate a Thai e-commerce product description",
            response="...",
            schema={"type": "object", "properties": {...}},
        )
        print(result.decision, result.overall_pct)
    """

    def __init__(self, judge_model: Optional[str] = None):
        self._judge_model = judge_model or self._pick_judge_model()

    # ------------------------------------------------------------------ main

    async def evaluate(
        self,
        prompt: str,
        response: str,
        schema: Optional[Dict[str, Any]] = None,
        provider: str = "",
        consensus_level: Optional[str] = None,
        consensus_score: Optional[float] = None,
        judge_config: Optional[Dict[str, Any]] = None,
    ) -> JudgeResult:
        """
        Evaluate *response* for *prompt* across all 5 dimensions.

        Returns a JudgeResult with per-dimension scores, overall score,
        and an automatic decision (approve / review / reject).
        """
        raw_output = ""
        fallback_used = False
        dimension_scores: List[DimensionScore] = []

        active_dims, active_thresholds = self._resolve_rubric(judge_config)

        # Try LLM-based evaluation first
        if self._judge_model:
            try:
                raw_output, dimension_scores = await self._llm_evaluate(
                    prompt, response, schema, active_dims
                )
            except Exception as exc:
                logger.warning("LLM judge failed (%s) — using rule-based fallback", exc)

        # Rule-based fallback
        if not dimension_scores:
            dimension_scores = self._rule_based_evaluate(prompt, response, schema, active_dims)
            fallback_used = True

        overall = sum(d.weighted_score for d in dimension_scores)
        overall = max(0.0, min(1.0, overall))
        decision = self._decide(overall, active_thresholds)

        return JudgeResult(
            overall_score=round(overall, 4),
            overall_pct=round(overall * 100, 1),
            dimensions=dimension_scores,
            decision=decision,
            decision_label=DECISION_LABELS[decision],
            prompt=prompt,
            response=response,
            schema=schema,
            judge_model=self._judge_model or "rule_based",
            raw_judge_output=raw_output,
            fallback_used=fallback_used,
            consensus_level=consensus_level,
            consensus_score=consensus_score,
        )

    async def batch_evaluate(
        self, items: List[Dict[str, Any]]
    ) -> List[JudgeResult]:
        """Evaluate multiple items concurrently."""
        import asyncio
        tasks = [
            self.evaluate(
                prompt=item.get("prompt", ""),
                response=item.get("response", ""),
                schema=item.get("schema"),
                provider=item.get("provider", ""),
                consensus_level=item.get("consensus_level"),
                consensus_score=item.get("consensus_score"),
            )
            for item in items
        ]
        return await asyncio.gather(*tasks, return_exceptions=False)

    # ------------------------------------------------------------------ LLM evaluation

    def _resolve_rubric(
        self, judge_config: Optional[Dict[str, Any]]
    ) -> tuple[Dict[str, Dict[str, Any]], Dict["JudgeDecision", float]]:
        """Resolve dataset-level rubric overrides → (dimensions, thresholds)."""
        if not judge_config or not isinstance(judge_config, dict):
            return DIMENSIONS, THRESHOLDS

        dims_in = judge_config.get("dimensions") or []
        if not dims_in:
            dims_active = DIMENSIONS
        else:
            dims_active = {}
            for d in dims_in:
                key = d.get("key")
                if not key:
                    continue
                dims_active[key] = {
                    "weight": float(d.get("weight", 0.0)),
                    "label": d.get("label", key),
                    "description": d.get("description", ""),
                }
            wsum = sum(v["weight"] for v in dims_active.values()) or 1.0
            if abs(wsum - 1.0) > 1e-3:
                for v in dims_active.values():
                    v["weight"] = v["weight"] / wsum

        t_in = judge_config.get("thresholds") or {}
        thresholds = {
            JudgeDecision.AUTO_APPROVE:    float(t_in.get("auto_approve", THRESHOLDS[JudgeDecision.AUTO_APPROVE])),
            JudgeDecision.HITL_REVIEW:     float(t_in.get("hitl_review", THRESHOLDS[JudgeDecision.HITL_REVIEW])),
            JudgeDecision.PRIORITY_REVIEW: float(t_in.get("priority_review", THRESHOLDS[JudgeDecision.PRIORITY_REVIEW])),
            JudgeDecision.AUTO_REJECT:     0.0,
        }
        return dims_active, thresholds

    async def _llm_evaluate(
        self,
        prompt: str,
        response: str,
        schema: Optional[Dict[str, Any]],
        dimensions: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> tuple[str, List[DimensionScore]]:
        """Send evaluation prompt to judge LLM; parse JSON response."""
        dims = dimensions or DIMENSIONS
        judge_prompt = self._build_judge_prompt(prompt, response, schema, dims)
        messages = [LLMMessage(role="user", content=judge_prompt)]

        # Try OpenAI first, then Gemini
        raw = ""
        if settings.openai_api_key:
            client = OpenAIClient(model=self._judge_model)
            resp = await client.generate(messages, temperature=0.0, max_tokens=1024)
            raw = resp.content
        elif settings.google_ai_api_key:
            client = GoogleAIClient(model=self._judge_model)
            resp = await client.generate(messages, temperature=0.0, max_tokens=1024)
            raw = resp.content
        else:
            raise RuntimeError("No LLM provider available for judging")

        dimension_scores = self._parse_judge_response(raw, dims)
        return raw, dimension_scores

    def _build_judge_prompt(
        self,
        prompt: str,
        response: str,
        schema: Optional[Dict[str, Any]],
        dimensions: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> str:
        dims = dimensions or DIMENSIONS
        schema_block = ""
        if schema:
            schema_block = (
                f"\nRequired Schema:\n```json\n{json.dumps(schema, ensure_ascii=False, indent=2)}\n```\n"
            )

        dim_lines = "\n".join(
            f'  "{key}": {{"score": <0-100>, "feedback": "<brief reason>"}}'
            for key in dims
        )

        guide_lines = "\n".join(
            f"  {key:<24s} — {meta.get('description', meta.get('label', key))} "
            f"(weight {int(round(meta['weight']*100))}%)"
            for key, meta in dims.items()
        )

        return (
            f"You are a strict quality evaluator for AI-generated synthetic training data.\n"
            f"\n"
            f"ORIGINAL PROMPT:\n{prompt}\n"
            f"{schema_block}"
            f"\nGENERATED RESPONSE:\n{response}\n"
            f"\nEvaluate the response on EXACTLY these {len(dims)} dimensions. "
            f"Return ONLY valid JSON:\n"
            f"{{\n{dim_lines}\n}}\n"
            f"\nScoring guide:\n"
            f"{guide_lines}\n"
            f"\nEach score is 0-100. Be strict. Output ONLY the JSON object."
        )

    def _parse_judge_response(
        self,
        raw: str,
        dimensions: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[DimensionScore]:
        """Parse the judge LLM's JSON response into DimensionScore list."""
        # Strip markdown code fences
        cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`")

        # Extract JSON object
        json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not json_match:
            raise ValueError(f"No JSON found in judge response: {raw[:200]}")

        data: Dict[str, Any] = json.loads(json_match.group())
        scores: List[DimensionScore] = []

        dims = dimensions or DIMENSIONS
        for key, meta in dims.items():
            if key not in data:
                logger.warning("Judge missing dimension %s — defaulting to 0.5", key)
                raw_score = 0.5
                feedback = ""
            else:
                entry = data[key]
                if isinstance(entry, dict):
                    raw_score = float(entry.get("score", 50)) / 100
                    feedback = str(entry.get("feedback", ""))
                else:
                    raw_score = float(entry) / 100
                    feedback = ""

            raw_score = max(0.0, min(1.0, raw_score))
            scores.append(DimensionScore(
                name=meta["label"],
                weight=meta["weight"],
                raw_score=raw_score,
                weighted_score=raw_score * meta["weight"],
                feedback=feedback,
            ))

        return scores

    # ------------------------------------------------------------------ Rule-based fallback

    def _rule_based_evaluate(
        self,
        prompt: str,
        response: str,
        schema: Optional[Dict[str, Any]],
        dimensions: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[DimensionScore]:
        """
        Heuristic evaluation when no LLM judge is available.
        Scores are conservative (never exceed 0.75 to reflect uncertainty).
        """
        scores: List[DimensionScore] = []

        resp_len = len(response.strip())
        word_count = len(response.split())

        # 1. Schema compliance — check if JSON when schema provided
        if schema:
            try:
                parsed = json.loads(response) if response.strip().startswith("{") else None
                schema_score = 0.70 if parsed else 0.30
                schema_feedback = "Response is valid JSON" if parsed else "Response does not appear to be valid JSON"
            except json.JSONDecodeError:
                schema_score = 0.25
                schema_feedback = "JSON parse failed"
        else:
            # No schema to check — give benefit of the doubt
            schema_score = 0.65
            schema_feedback = "No schema provided — assumed compliant"

        scores.append(DimensionScore(
            name=DIMENSIONS["schema_compliance"]["label"],
            weight=DIMENSIONS["schema_compliance"]["weight"],
            raw_score=schema_score,
            weighted_score=schema_score * DIMENSIONS["schema_compliance"]["weight"],
            feedback=schema_feedback,
        ))

        # 2. Language quality — based on length and basic structure
        if word_count < 5:
            lang_score = 0.20
            lang_feedback = "Response is too short"
        elif word_count > 10:
            lang_score = 0.65
            lang_feedback = "Adequate length response"
        else:
            lang_score = 0.50
            lang_feedback = "Short response"

        scores.append(DimensionScore(
            name=DIMENSIONS["language_quality"]["label"],
            weight=DIMENSIONS["language_quality"]["weight"],
            raw_score=lang_score,
            weighted_score=lang_score * DIMENSIONS["language_quality"]["weight"],
            feedback=lang_feedback,
        ))

        # 3. Cultural appropriateness — neutral default (can't check without LLM)
        cultural_score = 0.60
        scores.append(DimensionScore(
            name=DIMENSIONS["cultural_appropriateness"]["label"],
            weight=DIMENSIONS["cultural_appropriateness"]["weight"],
            raw_score=cultural_score,
            weighted_score=cultural_score * DIMENSIONS["cultural_appropriateness"]["weight"],
            feedback="Rule-based: cultural check not available without LLM",
        ))

        # 4. Factual consistency — check for obvious contradictions (very basic)
        # Look for contradicting sentiment signals
        positive_words = sum(1 for w in ["good", "great", "excellent", "yes", "correct"]
                             if w in response.lower())
        negative_words = sum(1 for w in ["bad", "wrong", "no", "incorrect", "error"]
                             if w in response.lower())
        if positive_words > 0 and negative_words > 0:
            factual_score = 0.55
            factual_feedback = "Mixed positive/negative signals detected"
        else:
            factual_score = 0.65
            factual_feedback = "No obvious contradictions detected"

        scores.append(DimensionScore(
            name=DIMENSIONS["factual_consistency"]["label"],
            weight=DIMENSIONS["factual_consistency"]["weight"],
            raw_score=factual_score,
            weighted_score=factual_score * DIMENSIONS["factual_consistency"]["weight"],
            feedback=factual_feedback,
        ))

        # 5. Task relevance — check if prompt keywords appear in response
        prompt_keywords = set(re.findall(r"\b\w{4,}\b", prompt.lower()))
        response_words = set(re.findall(r"\b\w{4,}\b", response.lower()))
        overlap = prompt_keywords & response_words
        if prompt_keywords:
            relevance_ratio = len(overlap) / len(prompt_keywords)
            relevance_score = min(0.40 + relevance_ratio * 0.35, 0.75)
        else:
            relevance_score = 0.60
        relevance_feedback = (
            f"{len(overlap)}/{len(prompt_keywords)} prompt keywords found in response"
        )

        scores.append(DimensionScore(
            name=DIMENSIONS["task_relevance"]["label"],
            weight=DIMENSIONS["task_relevance"]["weight"],
            raw_score=relevance_score,
            weighted_score=relevance_score * DIMENSIONS["task_relevance"]["weight"],
            feedback=relevance_feedback,
        ))

        # If a custom rubric is in effect, the built-in 5 scores above use the
        # default weights; remap any custom dimensions onto a neutral 0.6 score
        # so totals still align with the new rubric weights.
        if dimensions and dimensions is not DIMENSIONS:
            default_score = 0.60
            scores = [
                DimensionScore(
                    name=meta["label"],
                    weight=meta["weight"],
                    raw_score=default_score,
                    weighted_score=default_score * meta["weight"],
                    feedback="Rule-based: no custom-dimension heuristic available without LLM",
                )
                for meta in dimensions.values()
            ]

        return scores

    # ------------------------------------------------------------------ Decision

    @staticmethod
    def _decide(
        overall_score: float,
        thresholds: Optional[Dict["JudgeDecision", float]] = None,
    ) -> JudgeDecision:
        """Map overall score (0-1) to a JudgeDecision."""
        t = thresholds or THRESHOLDS
        if overall_score >= t[JudgeDecision.AUTO_APPROVE]:
            return JudgeDecision.AUTO_APPROVE
        elif overall_score >= t[JudgeDecision.HITL_REVIEW]:
            return JudgeDecision.HITL_REVIEW
        elif overall_score >= t[JudgeDecision.PRIORITY_REVIEW]:
            return JudgeDecision.PRIORITY_REVIEW
        else:
            return JudgeDecision.AUTO_REJECT

    # ------------------------------------------------------------------ Helpers

    @staticmethod
    def _pick_judge_model() -> str:
        """Pick the best available model for judging."""
        if settings.openai_api_key:
            return settings.openai_default_model
        if settings.google_ai_api_key:
            return settings.google_ai_default_model
        return ""
