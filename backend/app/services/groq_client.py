"""Resilient Groq LLM client with retries, rate-limit backoff, timeouts, and model fallback."""

import asyncio
import json
import logging
import random
from typing import Any, Dict, List, Optional, Tuple

from groq import APIConnectionError, APIStatusError, APITimeoutError, AsyncGroq, RateLimitError

from app.config import Settings

logger = logging.getLogger("opsmind.groq")


class GroqServiceError(Exception):
    """Raised when Groq inference fails across all models and retries."""

    def __init__(self, message: str, status_code: int = 502, details: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.details = details


def extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Parse JSON safely, handling markdown code fences or surrounding commentary."""
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise ValueError("LLM returned an empty response when JSON was expected.")

    # Strip <think>...</think> blocks emitted by reasoning models such as qwen3-32b
    if "<think>" in cleaned and "</think>" in cleaned:
        end_idx = cleaned.rfind("</think>")
        cleaned = cleaned[end_idx + len("</think>") :].strip()

    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("LLM response did not contain a valid JSON object.")


class GroqClientWrapper:
    """Async Groq client with automatic fallback from primary to fallback model."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Optional[AsyncGroq] = None

    def _get_client(self) -> AsyncGroq:
        if not self.settings.is_groq_configured():
            raise GroqServiceError(
                "GROQ_API_KEY is not configured. Set a valid Groq API key in .env to enable AI analysis.",
                status_code=503,
            )
        if self._client is None:
            self._client = AsyncGroq(
                api_key=self.settings.groq_api_key,
                timeout=self.settings.groq_timeout_seconds,
                max_retries=0,  # We manage retries + model fallback explicitly
            )
        return self._client

    def get_model_chain(self) -> List[str]:
        models = [self.settings.groq_primary_model]
        if (
            self.settings.groq_fallback_model
            and self.settings.groq_fallback_model != self.settings.groq_primary_model
        ):
            models.append(self.settings.groq_fallback_model)
        return models

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        response_format: Optional[Dict[str, str]] = None,
    ) -> Tuple[Any, str]:
        """Execute chat completion with retries, backoff, and fallback model support."""
        client = self._get_client()
        model_chain = self.get_model_chain()
        last_error: Optional[Exception] = None

        for model_name in model_chain:
            for attempt in range(self.settings.groq_max_retries + 1):
                try:
                    kwargs: Dict[str, Any] = {
                        "model": model_name,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    }
                    if tools:
                        kwargs["tools"] = tools
                        kwargs["tool_choice"] = tool_choice or "auto"
                    if response_format:
                        kwargs["response_format"] = response_format

                    response = await asyncio.wait_for(
                        client.chat.completions.create(**kwargs),
                        timeout=self.settings.groq_timeout_seconds,
                    )
                    return response, model_name

                except RateLimitError as exc:
                    last_error = exc
                    backoff = (1.5 ** attempt) + random.uniform(0.1, 0.5)
                    logger.warning(
                        "Groq rate limit on model=%s (attempt %d): %s. Retrying in %.2fs",
                        model_name,
                        attempt + 1,
                        exc,
                        backoff,
                    )
                    if attempt < self.settings.groq_max_retries:
                        await asyncio.sleep(backoff)
                        continue
                    break

                except (APITimeoutError, asyncio.TimeoutError, APIConnectionError) as exc:
                    last_error = exc
                    logger.warning(
                        "Groq timeout/connection error on model=%s (attempt %d): %s",
                        model_name,
                        attempt + 1,
                        exc,
                    )
                    if attempt < self.settings.groq_max_retries:
                        await asyncio.sleep(0.8 * (attempt + 1))
                        continue
                    break

                except APIStatusError as exc:
                    last_error = exc
                    logger.error(
                        "Groq APIStatusError status=%s on model=%s: %s",
                        exc.status_code,
                        model_name,
                        exc.message,
                    )
                    # Retry 5xx errors; for 4xx (except 429), fall back to next model immediately
                    if exc.status_code >= 500 and attempt < self.settings.groq_max_retries:
                        await asyncio.sleep(0.8 * (attempt + 1))
                        continue
                    break

                except Exception as exc:
                    last_error = exc
                    logger.exception("Unexpected Groq error on model=%s: %s", model_name, exc)
                    break

            logger.info("Falling back from model %s if fallback is available.", model_name)

        raise GroqServiceError(
            f"All configured Groq models ({', '.join(model_chain)}) failed: {last_error}",
            status_code=502,
            details=str(last_error),
        )
