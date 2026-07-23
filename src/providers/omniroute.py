"""Omniroute unified API provider with multi-model support."""

import asyncio
import json
from typing import Any, AsyncIterator, Dict, List, Optional
from datetime import datetime, timedelta
import aiohttp

from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)


class ModelInfo:
    """Information about a model available on Omniroute."""

    def __init__(self, data: dict):
        """Initialize model info from API response.

        Args:
            data: Model data from Omniroute API
        """
        self.id = data.get("id", "")
        self.name = data.get("name", "")
        self.description = data.get("description", "")
        self.context_length = data.get("context_length", 0)
        self.pricing = data.get("pricing", {})
        self.top_provider = data.get("top_provider", {})
        self.architecture = data.get("architecture", {})

        # Extract pricing info
        self.price_input = float(self.pricing.get("prompt", 0))
        self.price_output = float(self.pricing.get("completion", 0))

    def get_provider_name(self) -> str:
        """Get the provider name from model ID."""
        return self.id.split("/")[0] if "/" in self.id else "unknown"

    def get_model_name(self) -> str:
        """Get the model name without provider prefix."""
        return self.id.split("/")[1] if "/" in self.id else self.id

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "context_length": self.context_length,
            "price_input": self.price_input,
            "price_output": self.price_output,
            "provider": self.get_provider_name(),
        }


class OmnirouteProvider(BaseProvider):
    """Provider for Omniroute unified API.

    Omniroute provides access to multiple AI models through a single API.
    Supports Claude, GPT, Llama, Qwen, Nvidia, and many other models.
    """

    BASE_URL = "https://omniroute.online/api/v1"

    def __init__(self, config: dict[str, Any]):
        """Initialize Omniroute provider.

        Args:
            config: Configuration with 'api_key', optional 'default_model',
                   'site_url', 'site_name'
        """
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Omniroute API key is required")

        self.default_model = config.get("default_model", "anthropic/claude-3.5-sonnet")
        self.model_list = config.get("model_list", [self.default_model])
        if not self.model_list:
            self.model_list = [self.default_model]
        self.base_url = config.get("endpoint", self.BASE_URL).rstrip("/")
        self.auth_scheme = config.get("auth_scheme", "bearer")
        self.custom_headers = config.get("custom_headers", {})
        self.site_url = config.get("site_url", "https://github.com/your-app")
        self.site_name = config.get("site_name", "AI Assistant")
        self.max_tokens_default = config.get("max_tokens", 4096)

        # Cache for model list
        self._models_cache: Optional[List[ModelInfo]] = None
        self._models_cache_time: Optional[datetime] = None
        self._cache_ttl = timedelta(hours=1)

    def _get_headers(self) -> dict:
        """Get headers for Omniroute API requests."""
        headers = {
            "HTTP-Referer": self.site_url,
            "X-Title": self.site_name,
            "Content-Type": "application/json",
        }
        if self.auth_scheme == "x-api-key":
            headers["x-api-key"] = self.api_key
        else:
            headers["Authorization"] = f"Bearer {self.api_key}"
        headers.update(self.custom_headers)
        return headers

    async def get_available_models(self, force_refresh: bool = False) -> List[ModelInfo]:
        """Fetch list of available models from Omniroute.

        Args:
            force_refresh: Force cache refresh

        Returns:
            List of ModelInfo objects
        """
        # Check cache
        if (not force_refresh and
            self._models_cache and
            self._models_cache_time and
            datetime.now() - self._models_cache_time < self._cache_ttl):
            return self._models_cache

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/models",
                    headers=self._get_headers(),
                ) as response:
                    if response.status != 200:
                        raise ProviderError(
                            f"Failed to fetch models: {response.status}",
                            error_type=ProviderErrorType.NETWORK,
                            retryable=True,
                        )

                    raw_response = await response.text()
                    if response.content_type == "text/event-stream":
                        events = []
                        for line in raw_response.splitlines():
                            if not line.startswith("data:"):
                                continue
                            payload = line.removeprefix("data:").strip()
                            if payload and payload != "[DONE]":
                                events.append(json.loads(payload))
                        if not events:
                            raise ProviderError(
                                "OmniRoute returned an empty streaming response",
                                error_type=ProviderErrorType.INVALID_REQUEST,
                                retryable=False,
                            )
                        data = events[-1]
                        text = "".join(
                            event.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            for event in events
                        )
                        if text:
                            data.setdefault("choices", [{}])[0]["message"] = {"content": text}
                    else:
                        data = json.loads(raw_response)
                    models = [ModelInfo(model) for model in data.get("data", [])]

                    # Update cache
                    self._models_cache = models
                    self._models_cache_time = datetime.now()

                    return models

        except aiohttp.ClientError as e:
            raise ProviderError(
                f"Network error fetching models: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )

    async def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get information about a specific model.

        Args:
            model_id: Model identifier (e.g., "anthropic/claude-3.5-sonnet")

        Returns:
            ModelInfo object or None if not found
        """
        models = await self.get_available_models()
        for model in models:
            if model.id == model_id:
                return model
        return None

    async def get_model_pricing(self, model_id: str) -> Dict[str, float]:
        """Get pricing for specific model.

        Args:
            model_id: Model identifier

        Returns:
            Dictionary with 'input' and 'output' pricing per token
        """
        model = await self.get_model_info(model_id)
        if model:
            return {
                "input": model.price_input,
                "output": model.price_output,
            }
        return {"input": 0.0, "output": 0.0}

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send a request, trying configured models in priority order."""
        candidates = [model] if model else self.model_list
        last_error: Optional[ProviderError] = None
        for candidate in candidates:
            try:
                return await self._chat_once(messages, candidate, **kwargs)
            except ProviderError as error:
                last_error = error
                continue
        raise last_error or ProviderError("No OmniRoute models are configured")

    async def _chat_once(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send chat completion request via Omniroute.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Optional model override (e.g., "openai/gpt-4")
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            ProviderResponse with standardized format

        Raises:
            ProviderError: If request fails
        """
        model = model or self.default_model
        max_tokens = kwargs.get("max_tokens", self.max_tokens_default)

        # Prepare request body
        request_body = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        if "temperature" in kwargs:
            request_body["temperature"] = kwargs["temperature"]
        if "top_p" in kwargs:
            request_body["top_p"] = kwargs["top_p"]
        if "frequency_penalty" in kwargs:
            request_body["frequency_penalty"] = kwargs["frequency_penalty"]
        if "presence_penalty" in kwargs:
            request_body["presence_penalty"] = kwargs["presence_penalty"]

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._get_headers(),
                    json=request_body,
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()

                        # Parse error type
                        if response.status == 401:
                            error_type = ProviderErrorType.AUTHENTICATION
                            retryable = False
                        elif response.status == 429:
                            error_type = ProviderErrorType.RATE_LIMIT
                            retryable = True
                        elif response.status == 404:
                            error_type = ProviderErrorType.MODEL_NOT_FOUND
                            retryable = False
                        elif response.status >= 500:
                            error_type = ProviderErrorType.NETWORK
                            retryable = True
                        else:
                            error_type = ProviderErrorType.INVALID_REQUEST
                            retryable = False

                        self.record_failure()
                        raise ProviderError(
                            f"Omniroute API error: {response.status} - {error_text}",
                            error_type=error_type,
                            retryable=retryable,
                        )

                    raw_response = await response.text()
                    if response.content_type == "text/event-stream":
                        events = [
                            json.loads(line.removeprefix("data:").strip())
                            for line in raw_response.splitlines()
                            if line.startswith("data:")
                            and line.removeprefix("data:").strip() not in ("", "[DONE]")
                        ]
                        if not events:
                            raise ProviderError(
                                "OmniRoute returned an empty streaming response",
                                error_type=ProviderErrorType.INVALID_REQUEST,
                                retryable=False,
                            )
                        data = events[-1]
                        content = "".join(
                            event.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            for event in events
                        )
                        if content:
                            data["choices"][0]["message"] = {"content": content}
                    else:
                        data = json.loads(raw_response)

                    # Extract response
                    if not data.get("choices"):
                        raise ProviderError(
                            "No choices in Omniroute response",
                            error_type=ProviderErrorType.INVALID_REQUEST,
                            retryable=False,
                        )

                    choice = data["choices"][0]
                    content = choice.get("message", {}).get("content", "")
                    finish_reason = choice.get("finish_reason")

                    # Extract usage
                    usage = data.get("usage", {})
                    input_tokens = usage.get("prompt_tokens", 0)
                    output_tokens = usage.get("completion_tokens", 0)
                    total_tokens = usage.get("total_tokens", input_tokens + output_tokens)

                    # Calculate cost
                    cost = await self._calculate_cost(model, input_tokens, output_tokens)

                    self.record_success()
                    self._total_tokens += total_tokens
                    self._total_cost += cost

                    return ProviderResponse(
                        content=content,
                        model=model,
                        provider=self.name,
                        tokens_used=total_tokens,
                        cost=cost,
                        metadata={
                            "input_tokens": input_tokens,
                            "output_tokens": output_tokens,
                            "finish_reason": finish_reason,
                            "model_used": data.get("model"),  # Actual model used
                        },
                        finish_reason=finish_reason,
                    )

        except aiohttp.ClientError as e:
            self.record_failure()
            raise ProviderError(
                f"Network error calling Omniroute: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            if isinstance(e, ProviderError):
                raise
            self.record_failure()
            raise ProviderError(
                f"Unexpected error calling Omniroute: {str(e)}",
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
        """Stream chat completion from Omniroute.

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
        max_tokens = kwargs.get("max_tokens", self.max_tokens_default)

        request_body = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "stream": True,
        }

        if "temperature" in kwargs:
            request_body["temperature"] = kwargs["temperature"]

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.BASE_URL}/chat/completions",
                    headers=self._get_headers(),
                    json=request_body,
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        self.record_failure()
                        raise ProviderError(
                            f"Omniroute streaming error: {response.status} - {error_text}",
                            error_type=ProviderErrorType.NETWORK,
                            retryable=True,
                        )

                    # Track usage for cost calculation
                    input_tokens = 0
                    output_tokens = 0
                    finish_reason = None

                    async for line in response.content:
                        line = line.decode('utf-8').strip()

                        if not line or not line.startswith("data: "):
                            continue

                        data_str = line[6:]  # Remove "data: " prefix

                        if data_str == "[DONE]":
                            break

                        try:
                            import json
                            data = json.loads(data_str)

                            # Extract usage if available
                            if "usage" in data:
                                usage = data["usage"]
                                input_tokens = usage.get("prompt_tokens", input_tokens)
                                output_tokens = usage.get("completion_tokens", output_tokens)

                            if not data.get("choices"):
                                continue

                            choice = data["choices"][0]
                            delta = choice.get("delta", {})
                            content = delta.get("content", "")

                            if content:
                                yield StreamChunk(content=content)

                            if choice.get("finish_reason"):
                                finish_reason = choice["finish_reason"]

                        except json.JSONDecodeError:
                            continue

                    # Calculate final cost
                    cost = await self._calculate_cost(model, input_tokens, output_tokens)
                    total_tokens = input_tokens + output_tokens

                    self.record_success()
                    self._total_tokens += total_tokens
                    self._total_cost += cost

                    yield StreamChunk(
                        content="",
                        finish_reason=finish_reason,
                        metadata={
                            "input_tokens": input_tokens,
                            "output_tokens": output_tokens,
                            "total_tokens": total_tokens,
                            "cost": cost,
                        },
                    )

        except aiohttp.ClientError as e:
            self.record_failure()
            raise ProviderError(
                f"Network error streaming from Omniroute: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            if isinstance(e, ProviderError):
                raise
            self.record_failure()
            raise ProviderError(
                f"Error streaming from Omniroute: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
                original_error=e,
            )

    async def _calculate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """Calculate cost for token usage.

        Args:
            model: Model identifier
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD
        """
        pricing = await self.get_model_pricing(model)
        input_cost = input_tokens * pricing["input"]
        output_cost = output_tokens * pricing["output"]
        return input_cost + output_cost

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Estimate token count for messages.

        Args:
            messages: List of message dicts
            model: Model identifier (not used, kept for compatibility)

        Returns:
            Estimated token count
        """
        # Rough estimation: ~4 characters per token
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        return total_chars // 4

    async def get_models(self) -> list[str]:
        """Get list of available model IDs.

        Returns:
            List of model identifiers
        """
        models = await self.get_available_models()
        return [model.id for model in models]

    async def health_check(self) -> bool:
        """Check if Omniroute API is accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            # Fetch models list as health check
            await self.get_available_models()
            self._healthy = True
            return True
        except Exception:
            self._healthy = False
            return False

    def calculate_cost(self, tokens: int, model: str) -> float:
        """Calculate cost for token usage (synchronous wrapper).

        Note: This is a rough estimate assuming all tokens are output tokens.
        Use _calculate_cost for accurate input/output split.

        Args:
            tokens: Number of tokens used
            model: Model identifier

        Returns:
            Cost in USD
        """
        # This is a simplification - actual cost requires async call
        # Assuming average pricing of $3 per million tokens
        return (tokens / 1_000_000) * 3.0
