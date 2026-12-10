"""Real Groq inference via the official OpenAI Python client.

Groq exposes an OpenAI-compatible API at https://api.groq.com/openai/v1.
The API key exists only in the backend environment. There are no mock or
hardcoded AI responses anywhere in the application; if Groq is unavailable
the caller returns an honest error instead of a fabricated answer.
"""
from __future__ import annotations

from collections.abc import AsyncIterator

from config import Settings


class GroqError(Exception):
    status_code = 502
    code = "groq_unavailable"

    def __init__(self, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after


class GroqNotConfigured(GroqError):
    status_code = 503
    code = "groq_not_configured"


class GroqRateLimited(GroqError):
    status_code = 429
    code = "groq_rate_limited"


class GroqService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._client = None
        if settings.groq_api_key:
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(
                api_key=settings.groq_api_key,
                base_url=settings.groq_base_url,
                timeout=settings.groq_timeout_seconds,
                max_retries=0,  # never retry continuously; surface 429 to the user
            )

    @property
    def configured(self) -> bool:
        return self._client is not None

    def _require_client(self):
        if self._client is None:
            raise GroqNotConfigured(
                "KYROAI's AI service is not configured yet (GROQ_API_KEY is missing on the server). "
                "Your message has been preserved — please try again once the service is configured."
            )
        return self._client

    @staticmethod
    def _retry_after(exc) -> int | None:
        response = getattr(exc, "response", None)
        headers = getattr(response, "headers", {}) or {}
        value = headers.get("retry-after") or headers.get("Retry-After")
        try:
            return max(1, int(float(value))) if value else None
        except (TypeError, ValueError):
            return None

    def _map_error(self, exc: Exception) -> GroqError:
        from openai import APIConnectionError, APIStatusError, AuthenticationError, RateLimitError

        if isinstance(exc, RateLimitError):
            retry = self._retry_after(exc)
            wait = f" Please retry after about {retry} seconds." if retry else " Please retry later."
            return GroqRateLimited(
                "The AI usage limit has been reached for now." + wait
                + " Switching models may not help, as limits can be shared across models.",
                retry_after=retry,
            )
        if isinstance(exc, AuthenticationError):
            return GroqError(
                "The AI service rejected the server's credentials. The site operator needs to check GROQ_API_KEY.",
            )
        if isinstance(exc, APIConnectionError):
            return GroqError("Could not reach the AI service. Please check your connection and retry.")
        if isinstance(exc, APIStatusError):
            return GroqError(f"The AI service returned an error (HTTP {exc.status_code}). Please retry later.")
        return GroqError("The AI service is temporarily unavailable. Please retry later.")

    async def complete(self, messages: list[dict], model: str) -> str:
        client = self._require_client()
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.1,
                max_tokens=1600,
            )
        except Exception as exc:  # mapped to a safe, meaningful error
            raise self._map_error(exc) from exc
        content = (response.choices[0].message.content or "").strip() if response.choices else ""
        if not content:
            raise GroqError("The AI service returned an empty response. Please retry.")
        return content

    async def stream(self, messages: list[dict], model: str) -> AsyncIterator[str]:
        client = self._require_client()
        try:
            stream = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.1,
                max_tokens=1600,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        yield delta
        except GroqError:
            raise
        except Exception as exc:
            raise self._map_error(exc) from exc
