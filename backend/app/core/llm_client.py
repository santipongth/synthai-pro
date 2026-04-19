"""
SynthAI Pro - LLM Client Module
Unified LLM API client for OpenAI and Google AI (Gemini)
"""

import asyncio
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncGenerator, Optional

import httpx
from openai import AsyncOpenAI

from app.config import settings
from app.core.exceptions import ContentGenerationError, LLMError, LLMRateLimitError


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    GOOGLE = "google"


@dataclass
class LLMResponse:
    """Standardized LLM response."""
    content: str
    provider: LLMProvider
    model: str
    usage: dict[str, int]
    finish_reason: Optional[str] = None
    raw_response: Optional[dict] = None


@dataclass
class LLMMessage:
    """LLM message structure."""
    role: str  # system, user, assistant
    content: str


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""

    def __init__(self, model: Optional[str] = None):
        self.model = model or self.get_default_model()

    @abstractmethod
    def get_default_model(self) -> str:
        """Get default model for this provider."""
        pass

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate completion from messages."""
        pass

    @abstractmethod
    async def generate_stream(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Generate streaming completion from messages."""
        pass


class OpenAIClient(BaseLLMClient):
    """OpenAI API client."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model)
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            organization=settings.openai_organization,
            timeout=settings.openai_request_timeout,
        )

    def get_default_model(self) -> str:
        return settings.openai_default_model

    def _convert_messages(
        self, messages: list[LLMMessage]
    ) -> list[dict[str, str]]:
        """Convert internal messages to OpenAI format."""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate completion using OpenAI API."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=self._convert_messages(messages),
                temperature=temperature or settings.openai_temperature,
                max_tokens=max_tokens or settings.openai_max_tokens,
                **kwargs,
            )

            return LLMResponse(
                content=response.choices[0].message.content or "",
                provider=LLMProvider.OPENAI,
                model=self.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                },
                finish_reason=response.choices[0].finish_reason,
                raw_response=response.model_dump(),
            )

        except Exception as e:
            error_msg = str(e).lower()
            if "rate limit" in error_msg or "429" in error_msg:
                raise LLMRateLimitError(detail=str(e))
            raise LLMError(detail=f"OpenAI API error: {str(e)}")

    async def generate_stream(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Generate streaming completion using OpenAI API."""
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=self._convert_messages(messages),
                temperature=temperature or settings.openai_temperature,
                max_tokens=max_tokens or settings.openai_max_tokens,
                stream=True,
                **kwargs,
            )

            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            error_msg = str(e).lower()
            if "rate limit" in error_msg or "429" in error_msg:
                raise LLMRateLimitError(detail=str(e))
            raise LLMError(detail=f"OpenAI API streaming error: {str(e)}")


class GoogleAIClient(BaseLLMClient):
    """Google AI (Gemini) API client."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model)
        self.api_key = settings.google_ai_api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.http_client = httpx.AsyncClient(timeout=60.0)

    def get_default_model(self) -> str:
        return settings.google_ai_default_model

    def _convert_messages(
        self, messages: list[LLMMessage]
    ) -> tuple[Optional[str], list[dict[str, Any]]]:
        """Convert messages to Gemini format.
        
        Returns:
            Tuple of (system_instruction, contents)
        """
        system_instruction = None
        contents = []

        for msg in messages:
            if msg.role == "system":
                system_instruction = msg.content
            elif msg.role == "user":
                contents.append({
                    "role": "user",
                    "parts": [{"text": msg.content}]
                })
            elif msg.role == "assistant":
                contents.append({
                    "role": "model",
                    "parts": [{"text": msg.content}]
                })

        return system_instruction, contents

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate completion using Google AI API."""
        try:
            system_instruction, contents = self._convert_messages(messages)

            url = f"{self.base_url}/models/{self.model}:generateContent"
            params = {"key": self.api_key}

            payload: dict[str, Any] = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature or settings.google_ai_temperature,
                    "maxOutputTokens": max_tokens or settings.google_ai_max_tokens,
                },
            }

            if system_instruction:
                payload["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }

            response = await self.http_client.post(
                url, params=params, json=payload
            )
            response.raise_for_status()
            data = response.json()

            # Extract content
            candidates = data.get("candidates", [])
            if not candidates:
                raise ContentGenerationError(detail="No response from Gemini API")

            content = candidates[0].get("content", {})
            text_parts = content.get("parts", [])
            generated_text = "".join(part.get("text", "") for part in text_parts)

            # Extract usage
            usage = data.get("usageMetadata", {})

            return LLMResponse(
                content=generated_text,
                provider=LLMProvider.GOOGLE,
                model=self.model,
                usage={
                    "prompt_tokens": usage.get("promptTokenCount", 0),
                    "completion_tokens": usage.get("candidatesTokenCount", 0),
                    "total_tokens": usage.get("totalTokenCount", 0),
                },
                finish_reason=candidates[0].get("finishReason"),
                raw_response=data,
            )

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise LLMRateLimitError(detail=f"Gemini rate limit: {str(e)}")
            raise LLMError(detail=f"Gemini API error: {str(e)}")
        except Exception as e:
            raise LLMError(detail=f"Gemini API error: {str(e)}")

    async def generate_stream(
        self,
        messages: list[LLMMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Generate streaming completion using Google AI API."""
        try:
            system_instruction, contents = self._convert_messages(messages)

            url = f"{self.base_url}/models/{self.model}:streamGenerateContent"
            params = {"key": self.api_key, "alt": "sse"}

            payload: dict[str, Any] = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature or settings.google_ai_temperature,
                    "maxOutputTokens": max_tokens or settings.google_ai_max_tokens,
                },
            }

            if system_instruction:
                payload["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }

            async with self.http_client.stream(
                "POST", url, params=params, json=payload
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            candidates = data.get("candidates", [])
                            if candidates:
                                content = candidates[0].get("content", {})
                                parts = content.get("parts", [])
                                for part in parts:
                                    if "text" in part:
                                        yield part["text"]
                        except json.JSONDecodeError:
                            continue

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise LLMRateLimitError(detail=f"Gemini rate limit: {str(e)}")
            raise LLMError(detail=f"Gemini streaming error: {str(e)}")
        except Exception as e:
            raise LLMError(detail=f"Gemini streaming error: {str(e)}")


class LLMClient:
    """Unified LLM client that supports multiple providers."""

    def __init__(
        self,
        provider: Optional[LLMProvider] = None,
        model: Optional[str] = None,
    ):
        self.provider = provider or LLMProvider.OPENAI
        self._client = self._create_client(model)

    def _create_client(self, model: Optional[str]) -> BaseLLMClient:
        """Create the appropriate client based on provider."""
        if self.provider == LLMProvider.OPENAI:
            return OpenAIClient(model)
        elif self.provider == LLMProvider.GOOGLE:
            return GoogleAIClient(model)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate content from a prompt.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system instructions
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Returns:
            LLMResponse: Standardized response
        """
        messages: list[LLMMessage] = []
        
        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))
        
        messages.append(LLMMessage(role="user", content=prompt))

        return await self._client.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Generate streaming content from a prompt.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system instructions
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Yields:
            str: Generated content chunks
        """
        messages: list[LLMMessage] = []
        
        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))
        
        messages.append(LLMMessage(role="user", content=prompt))

        async for chunk in self._client.generate_stream(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        ):
            yield chunk

    async def generate_with_history(
        self,
        history: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate content with conversation history.
        
        Args:
            history: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Returns:
            LLMResponse: Standardized response
        """
        messages = [
            LLMMessage(role=msg["role"], content=msg["content"])
            for msg in history
        ]

        return await self._client.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    async def close(self) -> None:
        """Close the client and release resources."""
        if isinstance(self._client, OpenAIClient):
            await self._client.client.close()
        elif isinstance(self._client, GoogleAIClient):
            await self._client.http_client.aclose()


class LLMRouter:
    """Router for LLM requests with fallback support."""

    def __init__(
        self,
        primary_provider: LLMProvider = LLMProvider.OPENAI,
        fallback_provider: Optional[LLMProvider] = LLMProvider.GOOGLE,
    ):
        self.primary = LLMClient(provider=primary_provider)
        self.fallback = (
            LLMClient(provider=fallback_provider)
            if fallback_provider
            else None
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_fallback: bool = True,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate with automatic fallback."""
        try:
            return await self.primary.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        except (LLMRateLimitError, LLMError) as e:
            if use_fallback and self.fallback:
                return await self.fallback.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs,
                )
            raise e

    async def close(self) -> None:
        """Close all clients."""
        await self.primary.close()
        if self.fallback:
            await self.fallback.close()


# Convenience functions for quick access
async def generate_text(
    prompt: str,
    provider: LLMProvider = LLMProvider.OPENAI,
    system_prompt: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> str:
    """Quick text generation function.
    
    Args:
        prompt: User prompt
        provider: LLM provider to use
        system_prompt: Optional system instructions
        temperature: Sampling temperature
        max_tokens: Maximum tokens
        
    Returns:
        str: Generated text
    """
    client = LLMClient(provider=provider)
    try:
        response = await client.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content
    finally:
        await client.close()


# ==================== Custom Provider Clients ====================

class AnthropicCustomClient:
    """Anthropic Claude client for workspace custom model providers."""

    def __init__(self, api_key: str, model: str = "claude-haiku-4-5-20251001"):
        import anthropic
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate_simple(self, prompt: str, system: str = "", max_tokens: int = 2048, temperature: float = 0.7) -> str:
        resp = await self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system or "You are a helpful assistant.",
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text if resp.content else ""


class AzureOpenAICustomClient:
    """Azure OpenAI client for workspace custom model providers."""

    def __init__(self, api_key: str, base_url: str, model: str = "gpt-4o"):
        from openai import AsyncAzureOpenAI
        self._client = AsyncAzureOpenAI(api_key=api_key, azure_endpoint=base_url, api_version="2024-02-01")
        self.model = model

    async def generate_simple(self, prompt: str, system: str = "", max_tokens: int = 2048, temperature: float = 0.7) -> str:
        msgs = [
            {"role": "system", "content": system or "You are helpful."},
            {"role": "user", "content": prompt},
        ]
        resp = await self._client.chat.completions.create(model=self.model, messages=msgs, max_tokens=max_tokens, temperature=temperature)
        return resp.choices[0].message.content or ""


class OllamaCustomClient:
    """Ollama local model client for workspace custom model providers."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate_simple(self, prompt: str, system: str = "", max_tokens: int = 2048, temperature: float = 0.7) -> str:
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": full_prompt, "stream": False},
            )
            resp.raise_for_status()
            return resp.json().get("response", "")


class TogetherAICustomClient:
    """Together AI client for workspace custom model providers."""

    def __init__(self, api_key: str, model: str = "meta-llama/Llama-3-8b-chat-hf"):
        self.api_key = api_key
        self.model = model

    async def generate_simple(self, prompt: str, system: str = "", max_tokens: int = 2048, temperature: float = 0.7) -> str:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.together.xyz/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system or "You are helpful."},
                        {"role": "user", "content": prompt},
                    ],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]


def create_custom_llm_client(provider_type: str, config: dict):
    """Factory: return a simple client for workspace custom model configs."""
    api_key = config.get("api_key", "")
    base_url = config.get("base_url", "")
    model = config.get("model_name", "gpt-4o-mini")

    if provider_type == "openai":
        return OpenAIClient(model=model)
    elif provider_type == "azure_openai":
        return AzureOpenAICustomClient(api_key=api_key, base_url=base_url, model=model)
    elif provider_type == "anthropic":
        return AnthropicCustomClient(api_key=api_key, model=model)
    elif provider_type == "ollama":
        return OllamaCustomClient(base_url=base_url or "http://localhost:11434", model=model)
    elif provider_type == "together_ai":
        return TogetherAICustomClient(api_key=api_key, model=model)
    else:
        return OpenAIClient(model=model)


async def generate_stream_text(
    prompt: str,
    provider: LLMProvider = LLMProvider.OPENAI,
    system_prompt: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> AsyncGenerator[str, None]:
    """Quick streaming text generation function.
    
    Args:
        prompt: User prompt
        provider: LLM provider to use
        system_prompt: Optional system instructions
        temperature: Sampling temperature
        max_tokens: Maximum tokens
        
    Yields:
        str: Generated text chunks
    """
    client = LLMClient(provider=provider)
    try:
        async for chunk in client.generate_stream(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            yield chunk
    finally:
        await client.close()
