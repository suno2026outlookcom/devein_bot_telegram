"""LLM client abstraction. Currently wraps the OpenAI Chat Completions API."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from loguru import logger
from openai import APIError, AsyncOpenAI, RateLimitError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from bot.storage import Message


@dataclass(frozen=True, slots=True)
class LLMResponse:
    text: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None


class LLMClient(Protocol):
    async def complete(
        self,
        messages: Iterable[Message],
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
    ) -> LLMResponse: ...


class OpenAIClient:
    """Thin async wrapper around `openai.AsyncOpenAI`."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )

    @retry(
        reraise=True,
        retry=retry_if_exception_type((RateLimitError, APIError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
    )
    async def complete(
        self,
        messages: Iterable[Message],
        *,
        model: str,
        temperature: float,
        max_output_tokens: int,
    ) -> LLMResponse:
        payload = [{"role": m.role, "content": m.content} for m in messages]
        logger.debug(
            "Calling OpenAI: model={} messages={} temperature={} max_tokens={}",
            model,
            len(payload),
            temperature,
            max_output_tokens,
        )
        completion = await self._client.chat.completions.create(
            model=model,
            messages=payload,  # type: ignore[arg-type]
            temperature=temperature,
            max_tokens=max_output_tokens,
        )
        choice = completion.choices[0]
        text = (choice.message.content or "").strip()
        usage = completion.usage
        return LLMResponse(
            text=text,
            model=completion.model or model,
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
        )

    async def aclose(self) -> None:
        await self._client.close()
