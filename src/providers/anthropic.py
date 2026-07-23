"""Anthropic Claude provider."""

from typing import Any, AsyncIterator, Optional

import anthropic

from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)


class AnthropicProvider(BaseProvider):
    """Provider for Anthropic Claude API."""

    # Pricing per million tokens (as of 2026)
    PRICING = {
        "claude-opus-4-20250514": {"input": 15.0, "output": 75.0},
        "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
        "claude-3-5-haiku-20241022": {"input": 1.0, "output": 5.0},
        # Fallback pricing for unknown models
        "default": {"input": 3.0, "output": 15.0},
    }

    def __init__(self, config: dict[str, Any]):
        """Initialize Anthropic provider.

        Args:
            config: Configuration with 'api_key' and optional 'default_model'
        """
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Anthropic API key is required")

        self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        self.default_model = config.get("default_model", "claude-3-5-sonnet-20241022")
        self.max_tokens_default = config.get("max_tokens", 4096)

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send chat completion request to Claude.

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
        max_tokens = kwargs.get("max_tokens", self.max_tokens_default)

        # Prepare request parameters
        request_params = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        if "temperature" in kwargs:
            request_params["temperature"] = kwargs["temperature"]
        if "top_p" in kwargs:
            request_params["top_p"] = kwargs["top_p"]
        if "system" in kwargs:
            request_params["system"] = kwargs["system"]

        try:
            response = await self.client.messages.create(**request_params)

            # Extract content
            content = ""
            if response.content:
                content = response.content[0].text if hasattr(response.content[0], 'text') else str(response.content[0])

            # Calculate tokens and cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens

            cost = self._calculate_cost_internal(input_tokens, output_tokens, model)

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
                    "stop_reason": response.stop_reason,
                },
                finish_reason=response.stop_reason,
            )

        except anthropic.APIConnectionError as e:
            self.record_failure()
            raise ProviderError(
                f"Failed to connect to Anthropic API: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except anthropic.RateLimitError as e:
            self.record_failure()
            raise ProviderError(
                f"Anthropic rate limit exceeded: {str(e)}",
                error_type=ProviderErrorType.RATE_LIMIT,
                retryable=True,
                original_error=e,
            )
        except anthropic.AuthenticationError as e:
            self.record_failure()
            raise ProviderError(
                f"Anthropic authentication failed: {str(e)}",
                error_type=ProviderErrorType.AUTHENTICATION,
                retryable=False,
                original_error=e,
            )
        except anthropic.BadRequestError as e:
            self.record_failure()
            raise ProviderError(
                f"Invalid request to Anthropic: {str(e)}",
                error_type=ProviderErrorType.INVALID_REQUEST,
                retryable=False,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Unexpected error calling Anthropic: {str(e)}",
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
        """Stream chat completion from Claude.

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

        request_params = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        if "temperature" in kwargs:
            request_params["temperature"] = kwargs["temperature"]
        if "system" in kwargs:
            request_params["system"] = kwargs["system"]

        try:
            async with self.client.messages.stream(**request_params) as stream:
                async for text in stream.text_stream:
                    yield StreamChunk(content=text)

                # Get final message for metadata
                message = await stream.get_final_message()

                input_tokens = message.usage.input_tokens
                output_tokens = message.usage.output_tokens
                total_tokens = input_tokens + output_tokens
                cost = self._calculate_cost_internal(input_tokens, output_tokens, model)

                self.record_success()
                self._total_tokens += total_tokens
                self._total_cost += cost

                yield StreamChunk(
                    content="",
                    finish_reason=message.stop_reason,
                    metadata={
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": total_tokens,
                        "cost": cost,
                    },
                )

        except anthropic.APIConnectionError as e:
            self.record_failure()
            raise ProviderError(
                f"Failed to connect to Anthropic API: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Error streaming from Anthropic: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
                original_error=e,
            )

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Count tokens using Anthropic's token counting.

        Args:
            messages: List of message dicts
            model: Model identifier

        Returns:
            Estimated token count
        """
        model = model or self.default_model

        try:
            # Use Anthropic's count_tokens method
            count = await self.client.messages.count_tokens(
                model=model,
                messages=messages,
            )
            return count.input_tokens
        except Exception:
            # Fallback to rough estimation
            total_chars = sum(len(msg.get("content", "")) for msg in messages)
            return total_chars // 4

    async def get_models(self) -> list[str]:
        """Get list of available Claude models.

        Returns:
            List of model identifiers
        """
        # Anthropic doesn't have a models endpoint, return known models
        return [
            "claude-opus-4-20250514",
            "claude-3-5-sonnet-20241022",
            "claude-3-5-haiku-20241022",
        ]

    async def health_check(self) -> bool:
        """Check if Anthropic API is accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            # Simple test request with minimal tokens
            await self.client.messages.create(
                model=self.default_model,
                max_tokens=1,
                messages=[{"role": "user", "content": "Hi"}],
            )
            self._healthy = True
            return True
        except Exception:
            self._healthy = False
            return False

    def _calculate_cost_internal(self, input_tokens: int, output_tokens: int, model: str) -> float:
        """Calculate cost for token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model identifier

        Returns:
            Cost in USD
        """
        pricing = self.PRICING.get(model, self.PRICING["default"])
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        return input_cost + output_cost

    def calculate_cost(self, tokens: int, model: str) -> float:
        """Calculate cost for token usage.

        Note: This assumes all tokens are output tokens for simplicity.
        Use _calculate_cost_internal for accurate input/output split.

        Args:
            tokens: Number of tokens used
            model: Model identifier

        Returns:
            Cost in USD
        """
        pricing = self.PRICING.get(model, self.PRICING["default"])
        return (tokens / 1_000_000) * pricing["output"]
