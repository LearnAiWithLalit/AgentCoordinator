"""Ollama provider for local LLM inference."""

import asyncio
from typing import Any, AsyncIterator, Optional

import aiohttp

from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)


class OllamaProvider(BaseProvider):
    """Provider for Ollama local LLM service."""

    def __init__(self, config: dict[str, Any]):
        """Initialize Ollama provider.

        Args:
            config: Configuration with 'endpoint' and optional 'default_model'
        """
        super().__init__(config)
        self.endpoint = config.get("endpoint", "http://localhost:11434")
        self.default_model = config.get("default_model", "llama3.1")
        self.timeout = config.get("timeout", 120)

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send chat completion request to Ollama.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Optional model override
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            ProviderResponse with standardized format

        Raises:
            ProviderError: If request fails
        """
        model = model or self.default_model

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {},
        }

        # Map common parameters to Ollama options
        if "temperature" in kwargs:
            payload["options"]["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["options"]["num_predict"] = kwargs["max_tokens"]
        if "top_p" in kwargs:
            payload["options"]["top_p"] = kwargs["top_p"]

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.endpoint}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise ProviderError(
                            f"Ollama request failed: {error_text}",
                            error_type=ProviderErrorType.INVALID_REQUEST,
                            retryable=False,
                        )

                    data = await response.json()

                    content = data.get("message", {}).get("content", "")
                    tokens_used = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)

                    self.record_success()
                    self._total_tokens += tokens_used

                    return ProviderResponse(
                        content=content,
                        model=model,
                        provider=self.name,
                        tokens_used=tokens_used,
                        cost=0.0,  # Ollama is free (local)
                        metadata={
                            "total_duration": data.get("total_duration"),
                            "load_duration": data.get("load_duration"),
                            "eval_count": data.get("eval_count"),
                            "prompt_eval_count": data.get("prompt_eval_count"),
                        },
                        finish_reason=data.get("done_reason"),
                    )

        except aiohttp.ClientConnectorError as e:
            self.record_failure()
            raise ProviderError(
                f"Cannot connect to Ollama at {self.endpoint}. Is Ollama running?",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except asyncio.TimeoutError as e:
            self.record_failure()
            raise ProviderError(
                f"Ollama request timed out after {self.timeout}s",
                error_type=ProviderErrorType.TIMEOUT,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Unexpected error calling Ollama: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
                original_error=e,
            )

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Stream chat completion from Ollama.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Optional model override
            **kwargs: Additional parameters

        Yields:
            StreamChunk objects as they arrive

        Raises:
            ProviderError: If request fails
        """
        model = model or self.default_model

        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {},
        }

        if "temperature" in kwargs:
            payload["options"]["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["options"]["num_predict"] = kwargs["max_tokens"]

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.endpoint}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise ProviderError(
                            f"Ollama stream request failed: {error_text}",
                            error_type=ProviderErrorType.INVALID_REQUEST,
                            retryable=False,
                        )

                    async for line in response.content:
                        if line:
                            import json
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            done = data.get("done", False)

                            yield StreamChunk(
                                content=content,
                                finish_reason="stop" if done else None,
                                metadata=data if done else None,
                            )

                            if done:
                                self.record_success()
                                break

        except aiohttp.ClientConnectorError as e:
            self.record_failure()
            raise ProviderError(
                f"Cannot connect to Ollama at {self.endpoint}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Error streaming from Ollama: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
                original_error=e,
            )

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Estimate token count for messages.

        Ollama doesn't have a tokenization endpoint, so we estimate
        based on character count (~4 chars per token).

        Args:
            messages: List of message dicts
            model: Model identifier (unused for Ollama)

        Returns:
            Estimated token count
        """
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        return total_chars // 4

    async def get_models(self) -> list[str]:
        """Get list of available models from Ollama.

        Returns:
            List of model identifiers

        Raises:
            ProviderError: If request fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.endpoint}/api/tags",
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status != 200:
                        raise ProviderError(
                            "Failed to fetch Ollama models",
                            error_type=ProviderErrorType.NETWORK,
                        )

                    data = await response.json()
                    return [model["name"] for model in data.get("models", [])]

        except Exception as e:
            raise ProviderError(
                f"Error fetching Ollama models: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )

    async def health_check(self) -> bool:
        """Check if Ollama is running and accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.endpoint}/api/tags",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as response:
                    if response.status == 200:
                        self._healthy = True
                        return True
                    return False
        except Exception:
            self._healthy = False
            return False

    def calculate_cost(self, tokens: int, model: str) -> float:
        """Calculate cost for Ollama usage.

        Ollama is free (local inference), so cost is always 0.

        Args:
            tokens: Number of tokens used
            model: Model identifier

        Returns:
            0.0 (free)
        """
        return 0.0
