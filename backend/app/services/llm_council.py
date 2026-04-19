"""
LLM Council Service — Distributed Multi-Agent Consensus System
==============================================================

Implements a two-stage peer-review pipeline:

Stage 1 – Generation Round
  • N council members (different LLMs / different temperatures) each independently
    generate a response to the same prompt.

Stage 2 – Peer Review Round  (optional, enabled by default)
  • Each agent is shown the other agents' responses and asked:
      - What key facts/claims does THIS response get right?
      - What is missing or incorrect?
      - What overall agreement score (0-100) do you give it?
  • Votes are aggregated into a Consensus Score.

Consensus levels (matching product spec):
  HIGH    ≥ 70%  – models agree → high confidence, proceed to LLM Judge
  PARTIAL 40-69% – some agreement → flag for review
  NONE    < 40%  – no consensus → route to manual human review

Consensus Engine selects the "centroid" response — the one with highest
average agreement across all peer votes — as the canonical output, then
optionally asks a designated "speaker" model to synthesize a final answer.

Multi-provider support: OpenAI, Anthropic (Claude), Google (Gemini), Ollama.
Providers with no API key configured are automatically skipped.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..core.llm_client import LLMMessage, OpenAIClient, GoogleAIClient

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Domain types
# ---------------------------------------------------------------------------

class ConsensusLevel(str, Enum):
    HIGH = "high"        # ≥ 70 % — high confidence
    PARTIAL = "partial"  # 40-69 % — should review
    NONE = "none"        # < 40 % — manual review required


@dataclass
class AgentConfig:
    """Identifies one council member."""
    provider: str           # "openai" | "anthropic" | "gemini" | "ollama"
    model: str
    temperature: float = 0.7
    label: str = ""         # human-readable name, auto-set if empty

    def __post_init__(self):
        if not self.label:
            self.label = f"{self.provider}/{self.model}"


@dataclass
class AgentResponse:
    """Raw output from a single council member."""
    agent: AgentConfig
    content: str
    tokens_used: int = 0
    latency_ms: float = 0.0
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.content)


@dataclass
class PeerVote:
    """One agent's review of another agent's response."""
    reviewer: str          # agent label
    target: str            # agent label being reviewed
    agreement_score: float  # 0.0 – 1.0
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)


@dataclass
class ConsensusResult:
    """Output of the Consensus Engine."""
    level: ConsensusLevel
    score: float                   # 0.0 – 1.0
    selected_response: str         # the centroid / synthesized answer
    selected_agent: str            # which agent produced / synthesized it
    all_responses: List[AgentResponse]
    peer_votes: List[PeerVote]
    key_points: List[str]          # extracted key claims
    synthesis_used: bool = False   # True if a speaker synthesized the answer
    metadata: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Helper: lightweight provider calls
# ---------------------------------------------------------------------------

async def _call_openai(
    model: str, messages: List[LLMMessage], temperature: float, max_tokens: int
) -> Tuple[str, int, float]:
    """Return (content, total_tokens, latency_ms)."""
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY not configured")
    client = OpenAIClient(model=model)
    t0 = time.monotonic()
    resp = await client.generate(messages, temperature=temperature, max_tokens=max_tokens)
    latency = (time.monotonic() - t0) * 1000
    return resp.content, resp.usage.get("total_tokens", 0), latency


async def _call_gemini(
    model: str, messages: List[LLMMessage], temperature: float, max_tokens: int
) -> Tuple[str, int, float]:
    if not settings.google_ai_api_key:
        raise ValueError("GOOGLE_AI_API_KEY not configured")
    client = GoogleAIClient(model=model)
    t0 = time.monotonic()
    resp = await client.generate(messages, temperature=temperature, max_tokens=max_tokens)
    latency = (time.monotonic() - t0) * 1000
    return resp.content, resp.usage.get("total_tokens", 0), latency


async def _call_anthropic(
    model: str, messages: List[LLMMessage], temperature: float, max_tokens: int
) -> Tuple[str, int, float]:
    """Call Anthropic Claude via httpx (avoids adding anthropic package dependency)."""
    import httpx
    api_key = getattr(settings, "anthropic_api_key", None)
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not configured")

    system_content = next(
        (m.content for m in messages if m.role == "system"), None
    )
    user_messages = [
        {"role": m.role, "content": m.content}
        for m in messages if m.role != "system"
    ]

    payload: Dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": user_messages,
    }
    if system_content:
        payload["system"] = system_content

    t0 = time.monotonic()
    async with httpx.AsyncClient(timeout=120.0) as http:
        response = await http.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    latency = (time.monotonic() - t0) * 1000
    content = data["content"][0]["text"]
    tokens = data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0)
    return content, tokens, latency


async def _call_ollama(
    model: str, messages: List[LLMMessage], temperature: float, max_tokens: int
) -> Tuple[str, int, float]:
    import httpx
    base_url = getattr(settings, "ollama_base_url", "http://localhost:11434")
    payload = {
        "model": model,
        "messages": [{"role": m.role, "content": m.content} for m in messages],
        "options": {"temperature": temperature, "num_predict": max_tokens},
        "stream": False,
    }
    t0 = time.monotonic()
    async with httpx.AsyncClient(timeout=180.0) as http:
        response = await http.post(f"{base_url}/api/chat", json=payload)
        response.raise_for_status()
        data = response.json()
    latency = (time.monotonic() - t0) * 1000
    content = data.get("message", {}).get("content", "")
    tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
    return content, tokens, latency


async def _call_stub(
    model: str, messages: List[LLMMessage], temperature: float, max_tokens: int
) -> Tuple[str, int, float]:
    """
    Deterministic offline LLM stub used when no real provider keys are
    configured. Produces a JSON-shaped synthetic record so the wizard
    completes end-to-end in demo mode.
    """
    t0 = time.monotonic()
    user_prompt = next(
        (m.content for m in reversed(messages) if m.role == "user"),
        "synthetic example",
    )
    seed = int(hashlib.md5(f"{model}:{temperature}:{user_prompt}".encode()).hexdigest(), 16)
    variant = seed % 3

    summary = (user_prompt or "synthetic example").strip().splitlines()[0][:160]
    record = {
        "instruction": summary or "อธิบายหัวข้อที่กำหนด",
        "input": "",
        "output": (
            f"[demo {variant + 1}] นี่คือตัวอย่างข้อมูลสังเคราะห์ที่สร้างจาก stub provider "
            f"เนื่องจากยังไม่ได้ตั้งค่า LLM API key. Prompt: \"{summary}\"."
        ),
        "metadata": {
            "model": model,
            "stub": True,
            "variant": variant,
            "temperature": temperature,
        },
    }
    content = json.dumps(record, ensure_ascii=False, indent=2)
    # Simulate a tiny bit of latency so the UI animation doesn't flash
    await asyncio.sleep(0.05)
    latency = (time.monotonic() - t0) * 1000
    tokens = max(1, len(content) // 4)
    return content, tokens, latency


_PROVIDER_DISPATCH = {
    "openai": _call_openai,
    "anthropic": _call_anthropic,
    "gemini": _call_gemini,
    "ollama": _call_ollama,
    "stub": _call_stub,
}


def _has_any_real_provider() -> bool:
    """True if at least one real LLM provider is configured."""
    return bool(
        settings.openai_api_key
        or getattr(settings, "anthropic_api_key", None)
        or settings.google_ai_api_key
    )


# ---------------------------------------------------------------------------
# Consensus helpers
# ---------------------------------------------------------------------------

def _jaccard_with_stopwords(text1: str, text2: str) -> float:
    """Enhanced Jaccard similarity — removes common stopwords, uses bigrams."""
    _STOP = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "shall", "can",
        "to", "of", "in", "on", "at", "for", "with", "as", "by",
        "from", "that", "this", "it", "its", "and", "or", "but",
    }

    def tokens(text: str):
        words = [w for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP]
        bigrams = {f"{words[i]}_{words[i+1]}" for i in range(len(words) - 1)}
        return set(words) | bigrams

    s1, s2 = tokens(text1), tokens(text2)
    if not s1 and not s2:
        return 1.0
    if not s1 or not s2:
        return 0.0
    return len(s1 & s2) / len(s1 | s2)


def _parse_agreement_score(text: str) -> float:
    """Extract numeric agreement score (0-100) from LLM peer-review text."""
    # Try JSON first
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            for key in ("agreement_score", "score", "agreement", "rating"):
                if key in data:
                    val = float(data[key])
                    return val / 100 if val > 1 else val
    except (json.JSONDecodeError, ValueError, TypeError):
        pass

    # Regex fallback
    patterns = [
        r"agreement[_\s]*score[:\s]+(\d+(?:\.\d+)?)",
        r"score[:\s]+(\d+(?:\.\d+)?)\s*/\s*100",
        r"(\d+(?:\.\d+)?)\s*(?:%|percent|out of 100)",
        r"\b(\d{1,3})\b",  # last resort — first bare integer
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            val = float(m.group(1))
            return min(val / 100, 1.0) if val > 1 else min(val, 1.0)
    return 0.5  # neutral default


def _parse_strengths_weaknesses(text: str) -> Tuple[List[str], List[str]]:
    """Extract bullet-point strengths and weaknesses from peer review text."""
    strengths: List[str] = []
    weaknesses: List[str] = []

    try:
        data = json.loads(text)
        if isinstance(data, dict):
            strengths = data.get("strengths", [])
            weaknesses = data.get("weaknesses", [])
            return strengths, weaknesses
    except (json.JSONDecodeError, TypeError):
        pass

    in_strengths = False
    in_weaknesses = False
    for line in text.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if "strength" in lower or "positive" in lower or "✓" in lower or "✅" in lower:
            in_strengths, in_weaknesses = True, False
            continue
        if "weakness" in lower or "issue" in lower or "missing" in lower or "✗" in lower or "❌" in lower:
            in_strengths, in_weaknesses = False, True
            continue
        if stripped.startswith(("-", "•", "*", "–", "→")) and len(stripped) > 3:
            item = stripped.lstrip("-•*–→ ").strip()
            if in_strengths:
                strengths.append(item)
            elif in_weaknesses:
                weaknesses.append(item)

    return strengths, weaknesses


# ---------------------------------------------------------------------------
# LLMCouncilService
# ---------------------------------------------------------------------------

class LLMCouncilService:
    """
    Distributed Multi-Agent Consensus System for synthetic data generation.

    Usage::

        service = LLMCouncilService()
        result = await service.run(
            prompt="Generate a Thai customer support dialog about a lost parcel",
            council=[
                AgentConfig("openai",    "gpt-4o-mini",       temperature=0.8),
                AgentConfig("anthropic", "claude-haiku-4-5-20251001", temperature=0.8),
                AgentConfig("gemini",    "gemini-1.5-flash",  temperature=0.8),
            ],
            speaker=AgentConfig("openai", "gpt-4o", temperature=0.3),
            peer_review=True,
        )
        print(result.level, result.score, result.selected_response)
    """

    # Consensus thresholds (matches product spec / screenshots)
    HIGH_THRESHOLD: float = 0.70
    PARTIAL_THRESHOLD: float = 0.40

    # ------------------------------------------------------------------ init

    def __init__(
        self,
        default_council: Optional[List[AgentConfig]] = None,
        default_speaker: Optional[AgentConfig] = None,
    ):
        self.default_council = default_council or self._auto_council()
        self.default_speaker = default_speaker or self._auto_speaker()
        logger.info(
            "LLMCouncilService initialized with %d default members",
            len(self.default_council),
        )

    @staticmethod
    def _auto_council() -> List[AgentConfig]:
        """Build a council from whichever providers are configured."""
        members: List[AgentConfig] = []
        if settings.openai_api_key:
            members.append(AgentConfig(
                "openai", settings.openai_default_model, temperature=0.8,
            ))
        if getattr(settings, "anthropic_api_key", None):
            members.append(AgentConfig(
                "anthropic", "claude-haiku-4-5-20251001", temperature=0.8,
            ))
        if settings.google_ai_api_key:
            members.append(AgentConfig(
                "gemini", settings.google_ai_default_model, temperature=0.8,
            ))
        # Fallback: duplicate OpenAI with higher temperature for diversity
        if len(members) == 1 and settings.openai_api_key:
            members.append(AgentConfig(
                "openai", settings.openai_default_model, temperature=1.0,
                label="openai/creative",
            ))
        if not members:
            logger.warning(
                "No LLM providers configured — falling back to offline stub council. "
                "Set OPENAI_API_KEY / ANTHROPIC_API_KEY / GOOGLE_AI_API_KEY to enable real generation."
            )
            members.extend([
                AgentConfig("stub", "demo-balanced", temperature=0.7, label="demo/balanced"),
                AgentConfig("stub", "demo-creative", temperature=1.0, label="demo/creative"),
            ])
        return members

    @staticmethod
    def _auto_speaker() -> Optional[AgentConfig]:
        """Pick the best available model as speaker/synthesizer."""
        if settings.openai_api_key:
            return AgentConfig("openai", settings.openai_default_model, temperature=0.3,
                               label="speaker/openai")
        if getattr(settings, "anthropic_api_key", None):
            return AgentConfig("anthropic", "claude-haiku-4-5-20251001", temperature=0.3,
                               label="speaker/anthropic")
        if settings.google_ai_api_key:
            return AgentConfig("gemini", settings.google_ai_default_model, temperature=0.3,
                               label="speaker/gemini")
        # No real speaker — synthesis disabled in stub mode
        return None

    # ------------------------------------------------------------------ main

    async def run(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        council: Optional[List[AgentConfig]] = None,
        speaker: Optional[AgentConfig] = None,
        max_tokens: int = 2048,
        peer_review: bool = True,
        synthesize: bool = True,
        rag_context: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> ConsensusResult:
        """
        Full Council pipeline.

        Steps
        -----
        1. Build augmented prompt (+ RAG context if provided).
        2. Round 1 — all council members generate independently in parallel.
        3. (optional) Round 2 — peer review: each member scores the others.
        4. Consensus Engine aggregates votes → ConsensusLevel + score.
        5. (optional) Speaker synthesis when consensus ≥ PARTIAL.
        6. Return ConsensusResult.
        """
        council = council or self.default_council
        speaker = speaker or self.default_speaker

        if not council:
            raise ValueError("Council is empty — configure at least one LLM provider.")

        gen_id = hashlib.md5(
            f"{prompt}:{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:12]
        logger.info("[Council %s] Starting — %d members, peer_review=%s",
                    gen_id, len(council), peer_review)

        # 1. Build prompt
        full_prompt = self._build_prompt(prompt, system_prompt, rag_context)

        # 2. Round 1: parallel generation
        responses = await self._generation_round(council, full_prompt, max_tokens)
        successful = [r for r in responses if r.ok]

        if not successful:
            raise RuntimeError(
                f"[Council {gen_id}] All {len(council)} agents failed — no responses."
            )

        logger.info("[Council %s] Round 1 complete: %d/%d succeeded",
                    gen_id, len(successful), len(council))

        # 3. Round 2: peer review
        peer_votes: List[PeerVote] = []
        if peer_review and len(successful) >= 2:
            peer_votes = await self._peer_review_round(successful, prompt, max_tokens)
            logger.info("[Council %s] Round 2 complete: %d votes collected",
                        gen_id, len(peer_votes))

        # 4. Consensus Engine
        level, score, centroid = self._consensus_engine(successful, peer_votes)
        key_points = self._extract_key_points_simple(centroid.content)

        logger.info("[Council %s] Consensus: %s (%.1f%%) — centroid: %s",
                    gen_id, level.value, score * 100, centroid.agent.label)

        # 5. Speaker synthesis (only when we have reasonable consensus)
        synthesis_used = False
        final_content = centroid.content
        final_agent_label = centroid.agent.label

        if synthesize and speaker and level != ConsensusLevel.NONE and len(successful) >= 2:
            try:
                final_content = await self._synthesize(
                    speaker, prompt, successful, peer_votes, max_tokens
                )
                final_agent_label = speaker.label
                synthesis_used = True
                logger.info("[Council %s] Speaker synthesis completed by %s",
                            gen_id, speaker.label)
            except Exception as exc:
                logger.warning("[Council %s] Speaker synthesis failed: %s — using centroid",
                               gen_id, exc)

        result = ConsensusResult(
            level=level,
            score=score,
            selected_response=final_content,
            selected_agent=final_agent_label,
            all_responses=responses,
            peer_votes=peer_votes,
            key_points=key_points,
            synthesis_used=synthesis_used,
            metadata={
                "generation_id": gen_id,
                "council_size": len(council),
                "successful_agents": len(successful),
                "failed_agents": len(responses) - len(successful),
                "peer_review_votes": len(peer_votes),
            },
        )

        if db:
            await self._persist(db, result, prompt)

        return result

    # Convenience wrapper matching the old API signature
    async def generate(
        self,
        prompt: str,
        user_id: str = "anonymous",
        use_rag: bool = False,
        db: Optional[AsyncSession] = None,
        providers: Optional[List[str]] = None,
        models: Optional[List[str]] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
    ) -> ConsensusResult:
        """Backward-compatible wrapper around run()."""
        council: Optional[List[AgentConfig]] = None

        def _provider_available(provider: str) -> bool:
            if provider == "openai":
                return bool(settings.openai_api_key)
            if provider == "anthropic":
                return bool(getattr(settings, "anthropic_api_key", None))
            if provider == "gemini":
                return bool(settings.google_ai_api_key)
            # ollama assumed reachable; stub always works
            return True

        if models:
            council = []
            for m in models:
                if m.startswith(("gpt-", "o1-", "o3-", "o4-", "gpt4", "text-")):
                    provider = "openai"
                elif m.startswith(("claude",)):
                    provider = "anthropic"
                elif m.startswith(("gemini", "models/gemini")):
                    provider = "gemini"
                elif m in ("stub", "demo", "demo-balanced", "demo-creative"):
                    provider = "stub"
                else:
                    # Treat as Ollama (handles llama3.1:70b, mistral, etc.)
                    provider = "ollama"
                if not _provider_available(provider):
                    logger.warning(
                        "Requested model %s requires %s which is not configured — "
                        "substituting stub agent.", m, provider,
                    )
                    council.append(AgentConfig(
                        "stub", f"demo-{m}", temperature, label=f"demo/{m}",
                    ))
                else:
                    council.append(AgentConfig(provider, m, temperature))
            # If every requested model degraded to stub, add a second stub for diversity
            if council and all(a.provider == "stub" for a in council) and len(council) == 1:
                council.append(AgentConfig(
                    "stub", "demo-creative", min(council[0].temperature + 0.3, 1.5),
                    label="demo/creative",
                ))
        elif providers:
            council = []
            for p in providers:
                if p == "openai" and settings.openai_api_key:
                    council.append(AgentConfig("openai", settings.openai_default_model, temperature))
                elif p == "anthropic" and getattr(settings, "anthropic_api_key", None):
                    council.append(AgentConfig("anthropic", "claude-haiku-4-5-20251001", temperature))
                elif p == "gemini" and settings.google_ai_api_key:
                    council.append(AgentConfig("gemini", settings.google_ai_default_model, temperature))
                else:
                    council.append(AgentConfig("stub", f"demo-{p}", temperature, label=f"demo/{p}"))
            # Avoid empty council if no requested provider had keys
            if not council:
                council = self._auto_council()

        return await self.run(
            prompt=prompt,
            system_prompt=system_prompt,
            council=council,
            max_tokens=max_tokens,
            rag_context=context,
            db=db,
        )

    # ------------------------------------------------------------------ Dialogue mode

    async def generate_dialogue(
        self,
        seed_prompt: str,
        system_prompt: Optional[str] = None,
        turns: int = 3,
        user_persona: Optional[str] = None,
        assistant_agent: Optional[AgentConfig] = None,
        user_agent: Optional[AgentConfig] = None,
        max_tokens: int = 1024,
        temperature: float = 0.8,
    ) -> Dict[str, Any]:
        """
        Generate a multi-turn conversation by alternating two LLM agents.

        One agent plays the **user** (driven by `user_persona`), the other plays
        the **assistant**. Output is ShareGPT-compatible: a list of
        `{from, value}` messages plus the same conversation in OpenAI chat
        format. Use this to seed chat fine-tunes — single Q/A export to
        ShareGPT is degenerate.

        `turns` counts assistant turns; the user agent always speaks first
        with the seed prompt. So `turns=3` produces user, assistant, user,
        assistant, user, assistant (6 messages total + system).
        """
        if turns < 1 or turns > 20:
            raise ValueError("turns must be between 1 and 20")

        # Pick agents from the configured council if not specified
        default = self.default_council or []
        if not default and not assistant_agent:
            raise ValueError("Council is empty — configure at least one LLM provider.")

        assistant_agent = assistant_agent or default[0]
        user_agent = user_agent or (default[1] if len(default) > 1 else default[0])

        # Override temperatures for dialogue (user agent should be a touch more
        # creative to drive the conversation forward)
        assistant_agent = AgentConfig(
            assistant_agent.provider, assistant_agent.model,
            temperature=temperature, label=f"assistant({assistant_agent.label})",
        )
        user_agent = AgentConfig(
            user_agent.provider, user_agent.model,
            temperature=min(1.0, temperature + 0.1),
            label=f"user({user_agent.label})",
        )

        sys_assistant = system_prompt or "You are a helpful, accurate assistant."
        persona = user_persona or (
            "You are a curious, realistic user asking follow-up questions to "
            "explore the topic in depth. Each follow-up should build naturally "
            "on the assistant's previous answer. Keep replies short (1-2 sentences)."
        )

        # ShareGPT-style record we build incrementally
        sharegpt_messages: List[Dict[str, str]] = [
            {"from": "system", "value": sys_assistant}
        ]
        # OpenAI chat format mirror
        openai_messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_assistant}
        ]

        # Turn 1: the seed prompt is the first user message
        sharegpt_messages.append({"from": "human", "value": seed_prompt})
        openai_messages.append({"role": "user", "content": seed_prompt})

        for turn_idx in range(turns):
            # ---- assistant reply ----
            assistant_messages = [
                LLMMessage(role=m["role"], content=m["content"])
                for m in openai_messages
            ]
            asst_resp = await self._call_agent(
                assistant_agent, assistant_messages, max_tokens
            )
            if not asst_resp.ok:
                logger.warning(
                    "Dialogue turn %d: assistant failed (%s) — stopping early",
                    turn_idx + 1, asst_resp.error,
                )
                break

            asst_text = asst_resp.content.strip()
            sharegpt_messages.append({"from": "gpt", "value": asst_text})
            openai_messages.append({"role": "assistant", "content": asst_text})

            # ---- user follow-up (skip after the last assistant turn) ----
            if turn_idx == turns - 1:
                break

            user_prompt_messages = [
                LLMMessage(role="system", content=persona),
                LLMMessage(
                    role="user",
                    content=(
                        "Here is the conversation so far. Continue as the user "
                        "with ONE follow-up question or message — do not write "
                        "as the assistant.\n\n"
                        + "\n\n".join(
                            f"{m['role'].upper()}: {m['content']}"
                            for m in openai_messages[1:]
                        )
                    ),
                ),
            ]
            user_resp = await self._call_agent(
                user_agent, user_prompt_messages, max(256, max_tokens // 2)
            )
            if not user_resp.ok or not user_resp.content.strip():
                break

            user_text = user_resp.content.strip()
            # strip role prefixes the model might leak
            user_text = re.sub(r"^(USER|HUMAN|ASSISTANT|GPT)\s*:\s*", "",
                               user_text, flags=re.IGNORECASE)
            sharegpt_messages.append({"from": "human", "value": user_text})
            openai_messages.append({"role": "user", "content": user_text})

        return {
            "sharegpt": {"conversations": sharegpt_messages},
            "openai_chat": {"messages": openai_messages},
            "turn_count": sum(1 for m in sharegpt_messages if m["from"] == "gpt"),
            "assistant_agent": assistant_agent.label,
            "user_agent": user_agent.label,
            "system_prompt": sys_assistant,
        }

    # ------------------------------------------------------------------ Round 1

    async def _generation_round(
        self,
        council: List[AgentConfig],
        full_prompt: str,
        max_tokens: int,
    ) -> List[AgentResponse]:
        """Call all agents in parallel (Round 1)."""
        tasks = [
            self._call_agent(agent, [LLMMessage(role="user", content=full_prompt)], max_tokens)
            for agent in council
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        responses: List[AgentResponse] = []
        for agent, result in zip(council, results):
            if isinstance(result, Exception):
                logger.error("Agent %s failed: %s", agent.label, result)
                responses.append(AgentResponse(agent=agent, content="", error=str(result)))
            else:
                responses.append(result)
        return responses

    # ------------------------------------------------------------------ Round 2 (peer review)

    async def _peer_review_round(
        self,
        responses: List[AgentResponse],
        original_prompt: str,
        max_tokens: int,
    ) -> List[PeerVote]:
        """
        Each agent reviews each OTHER agent's response.
        Asks for: agreement_score (0-100), strengths, weaknesses.
        Uses a short max_tokens budget since this is meta-evaluation.
        """
        review_max_tokens = min(max_tokens, 512)
        tasks = []
        task_meta: List[Tuple[str, str]] = []  # (reviewer_label, target_label)

        for reviewer in responses:
            for target in responses:
                if reviewer.agent.label == target.agent.label:
                    continue
                review_prompt = self._build_review_prompt(
                    original_prompt, reviewer.content, target.content
                )
                tasks.append(
                    self._call_agent(
                        reviewer.agent,
                        [LLMMessage(role="user", content=review_prompt)],
                        review_max_tokens,
                    )
                )
                task_meta.append((reviewer.agent.label, target.agent.label))

        if not tasks:
            return []

        raw_reviews = await asyncio.gather(*tasks, return_exceptions=True)
        votes: List[PeerVote] = []

        for (reviewer_label, target_label), raw in zip(task_meta, raw_reviews):
            if isinstance(raw, Exception):
                logger.debug("Peer review failed %s→%s: %s",
                             reviewer_label, target_label, raw)
                continue

            score = _parse_agreement_score(raw.content)
            strengths, weaknesses = _parse_strengths_weaknesses(raw.content)
            votes.append(PeerVote(
                reviewer=reviewer_label,
                target=target_label,
                agreement_score=score,
                strengths=strengths,
                weaknesses=weaknesses,
            ))

        return votes

    # ------------------------------------------------------------------ Consensus Engine

    def _consensus_engine(
        self,
        responses: List[AgentResponse],
        peer_votes: List[PeerVote],
    ) -> Tuple[ConsensusLevel, float, AgentResponse]:
        """
        Compute consensus level, aggregate score, and centroid response.

        If peer votes are available, score = average vote across all pairs.
        Otherwise falls back to enhanced Jaccard pairwise similarity.
        """
        if len(responses) == 1:
            return ConsensusLevel.HIGH, 1.0, responses[0]

        if peer_votes:
            score, centroid = self._aggregate_peer_votes(responses, peer_votes)
        else:
            score, centroid = self._jaccard_consensus(responses)

        if score >= self.HIGH_THRESHOLD:
            level = ConsensusLevel.HIGH
        elif score >= self.PARTIAL_THRESHOLD:
            level = ConsensusLevel.PARTIAL
        else:
            level = ConsensusLevel.NONE

        return level, round(score, 4), centroid

    def _aggregate_peer_votes(
        self,
        responses: List[AgentResponse],
        votes: List[PeerVote],
    ) -> Tuple[float, AgentResponse]:
        """Compute per-agent received scores; pick highest as centroid."""
        # Build label → received votes mapping
        received: Dict[str, List[float]] = {r.agent.label: [] for r in responses}
        for vote in votes:
            if vote.target in received:
                received[vote.target].append(vote.agreement_score)

        agent_scores: Dict[str, float] = {}
        for label, vote_list in received.items():
            agent_scores[label] = sum(vote_list) / len(vote_list) if vote_list else 0.5

        # Overall consensus = mean of all votes
        all_scores = [v.agreement_score for v in votes]
        overall = sum(all_scores) / len(all_scores) if all_scores else 0.5

        # Centroid = agent with highest average score
        best_label = max(agent_scores, key=lambda k: agent_scores[k])
        centroid = next(r for r in responses if r.agent.label == best_label)

        return overall, centroid

    def _jaccard_consensus(
        self, responses: List[AgentResponse]
    ) -> Tuple[float, AgentResponse]:
        """Fallback consensus via enhanced Jaccard pairwise similarity."""
        similarities: Dict[str, List[float]] = {r.agent.label: [] for r in responses}

        for i in range(len(responses)):
            for j in range(i + 1, len(responses)):
                sim = _jaccard_with_stopwords(
                    responses[i].content, responses[j].content
                )
                similarities[responses[i].agent.label].append(sim)
                similarities[responses[j].agent.label].append(sim)

        all_sims = [s for sims in similarities.values() for s in sims]
        overall = sum(all_sims) / len(all_sims) if all_sims else 0.5

        agent_avg = {
            label: (sum(sims) / len(sims) if sims else 0.0)
            for label, sims in similarities.items()
        }
        best_label = max(agent_avg, key=lambda k: agent_avg[k])
        centroid = next(r for r in responses if r.agent.label == best_label)

        return overall, centroid

    # ------------------------------------------------------------------ Speaker synthesis

    async def _synthesize(
        self,
        speaker: AgentConfig,
        original_prompt: str,
        responses: List[AgentResponse],
        votes: List[PeerVote],
        max_tokens: int,
    ) -> str:
        """Ask the speaker to produce a synthesized final answer."""
        # Build summary of peer feedback
        vote_lines = []
        for vote in votes[:10]:  # cap to avoid prompt bloat
            vote_lines.append(
                f"  • {vote.reviewer} reviewed {vote.target}: "
                f"agreement={int(vote.agreement_score*100)}%"
                + (f", strengths: {'; '.join(vote.strengths[:2])}" if vote.strengths else "")
                + (f", issues: {'; '.join(vote.weaknesses[:2])}" if vote.weaknesses else "")
            )

        agent_blocks = "\n\n".join(
            f"### {r.agent.label}\n{r.content}" for r in responses
        )
        vote_summary = "\n".join(vote_lines) or "  (no peer review data)"

        synthesis_prompt = (
            f"You are the designated speaker for a council of AI models.\n"
            f"The council was asked to respond to this prompt:\n"
            f"---\n{original_prompt}\n---\n\n"
            f"Here are all council responses:\n\n{agent_blocks}\n\n"
            f"Council peer-review feedback:\n{vote_summary}\n\n"
            f"Your task: produce ONE definitive, high-quality answer that:\n"
            f"1. Incorporates the best insights from all responses.\n"
            f"2. Fixes any issues raised in the peer reviews.\n"
            f"3. Is coherent, complete, and directly addresses the original prompt.\n"
            f"Do NOT reference the council process — just give the final answer."
        )

        result = await self._call_agent(
            speaker,
            [LLMMessage(role="user", content=synthesis_prompt)],
            max_tokens,
        )
        return result.content

    # ------------------------------------------------------------------ Prompts

    @staticmethod
    def _build_prompt(
        prompt: str,
        system_prompt: Optional[str],
        rag_context: Optional[str],
    ) -> str:
        parts: List[str] = []
        if system_prompt:
            parts.append(f"System instructions: {system_prompt}\n")
        if rag_context:
            parts.append(
                f"Reference context:\n---\n{rag_context}\n---\n\n"
                "Use the above context to inform your response where relevant.\n"
            )
        parts.append(prompt)
        return "\n".join(parts)

    @staticmethod
    def _build_review_prompt(
        original_prompt: str, reviewer_response: str, target_response: str
    ) -> str:
        return (
            f"You are a critical reviewer. The following response was generated for this prompt:\n"
            f"PROMPT: {original_prompt}\n\n"
            f"For context, here is YOUR own response:\n"
            f"---\n{reviewer_response}\n---\n\n"
            f"Now evaluate this OTHER response:\n"
            f"---\n{target_response}\n---\n\n"
            f"Respond in JSON with these fields:\n"
            f'{{\n'
            f'  "agreement_score": <integer 0-100, how much you agree with this response>,\n'
            f'  "strengths": ["<point>", ...],\n'
            f'  "weaknesses": ["<point>", ...]\n'
            f'}}\n'
            f"Be concise. Maximum 3 strengths and 3 weaknesses."
        )

    # ------------------------------------------------------------------ Low-level call

    async def _call_agent(
        self,
        agent: AgentConfig,
        messages: List[LLMMessage],
        max_tokens: int,
    ) -> AgentResponse:
        dispatch = _PROVIDER_DISPATCH.get(agent.provider)
        if not dispatch:
            raise ValueError(f"Unknown provider: {agent.provider}")
        content, tokens, latency = await dispatch(
            agent.model, messages, agent.temperature, max_tokens
        )
        return AgentResponse(
            agent=agent,
            content=content,
            tokens_used=tokens,
            latency_ms=latency,
        )

    # ------------------------------------------------------------------ Utilities

    @staticmethod
    def _extract_key_points_simple(text: str) -> List[str]:
        """
        Extract bullet points / numbered items from text as key points.
        Falls back to splitting on sentence boundaries.
        """
        lines = text.splitlines()
        points: List[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(("-", "•", "*", "–", "→")) and len(stripped) > 5:
                points.append(stripped.lstrip("-•*–→ ").strip())
            elif re.match(r"^\d+[\.\)]\s", stripped) and len(stripped) > 5:
                points.append(re.sub(r"^\d+[\.\)]\s+", "", stripped))

        if not points:
            # Fallback: first 5 sentences
            sentences = re.split(r"(?<=[.!?])\s+", text)
            points = [s.strip() for s in sentences[:5] if len(s.strip()) > 20]

        return points[:10]

    # ------------------------------------------------------------------ Persistence

    async def _persist(
        self, db: AsyncSession, result: ConsensusResult, prompt: str
    ) -> None:
        try:
            from ..models.generation import GenerationRecord
            record = GenerationRecord(
                prompt=prompt,
                models_used=[r.agent.label for r in result.all_responses],
                responses=[
                    {
                        "model": r.agent.label,
                        "content": r.content,
                        "tokens_used": r.tokens_used,
                        "latency_ms": r.latency_ms,
                        "status": "success" if r.ok else "error",
                        "error": r.error,
                        "is_selected": r.agent.label == result.selected_agent,
                        "consensus_score": result.score,
                        "consensus_level": result.level.value,
                    }
                    for r in result.all_responses
                ],
                status="completed",
            )
            db.add(record)
            await db.commit()
            logger.debug("Persisted council result for prompt[:40]=%s", prompt[:40])
        except Exception as exc:
            await db.rollback()
            logger.error("Failed to persist council result: %s", exc)
