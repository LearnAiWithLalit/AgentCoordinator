"""OpenAI GPT provider."""

from typing import Any, AsyncIterator, Optional

import tiktoken
from openai import AsyncOpenAI
from openai import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)

from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)


class OpenAIProvider(BaseProvider):
    """Provider for OpenAI GPT API."""

    # Pricing per million tokens (as of 2026)
    PRICING = {
        "gpt-4o": {"input": 2.5, "output": 10.0},
        "gpt-4o-mini": {"input": 0.15, "output": 0.6},
        "gpt-4-turbo": {"input": 10.0, "output": 30.0},
        "gpt-4": {"input": 30.0, "output": 60.0},
        "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
        # Fallback pricing
        "default": {"input": 2.5, "output": 10.0},
    }

    def __init__(self, config: dict[str, Any]):
        """Initialize OpenAI provider.

        Args:
            config: Configuration with 'api_key' and optional 'default_model'
        """
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("OpenAI API key is required")

        self.client = AsyncOpenAI(api_key=self.api_key)
        self.default_model = config.get("default_model", "gpt-4o-mini")

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send chat completion request to OpenAI.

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

        # Prepare request parameters
        request_params = {
            "model": model,
            "messages": messages,
        }

        if "temperature" in kwargs:
            request_params["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            request_params["max_tokens"] = kwargs["max_tokens"]
        if "top_p" in kwargs:
            request_params["top_p"] = kwargs["top_p"]

        try:
            response = await self.client.chat.completions.create(**request_params)

            content = response.choices[0].message.content or ""
            finish_reason = response.choices[0].finish_reason

            # Extract token usage
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            total_tokens = response.usage.total_tokens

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
                    "finish_reason": finish_reason,
                },
                finish_reason=finish_reason,
            )

        except APIConnectionError as e:
            self.record_failure()
            raise ProviderError(
                f"Failed to connect to OpenAI API: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except RateLimitError as e:
            self.record_failure()
            raise ProviderError(
                f"OpenAI rate limit exceeded: {str(e)}",
                error_type=ProviderErrorType.RATE_LIMIT,
                retryable=True,
                original_error=e,
            )
        except AuthenticationError as e:
            self.record_failure()
            raise ProviderError(
                f"OpenAI authentication failed: {str(e)}",
                error_type=ProviderErrorType.AUTHENTICATION,
                retryable=False,
                original_error=e,
            )
        except BadRequestError as e:
            self.record_failure()
            raise ProviderError(
                f"Invalid request to OpenAI: {str(e)}",
                error_type=ProviderErrorType.INVALID_REQUEST,
                retryable=False,
                original_error=e,
            )
        except APIError as e:
            self.record_failure()
            raise ProviderError(
                f"OpenAI API error: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Unexpected error calling OpenAI: {str(e)}",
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
        """Stream chat completion from OpenAI.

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

        request_params = {
            "model": model,
            "messages": messages,
            "stream": True,
        }

        if "temperature" in kwargs:
            request_params["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            request_params["max_tokens"] = kwargs["max_tokens"]

        try:
            stream = await self.client.chat.completions.create(**request_params)

            input_tokens = 0
            output_tokens = 0

            async for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    content = delta.content or ""
                    finish_reason = chunk.choices[0].finish_reason

                    # Count output tokens (rough estimate)
                    if content:
                        output_tokens += len(content.split())

                    yield StreamChunk(
                        content=content,
                        finish_reason=finish_reason,
                    )

                    if finish_reason:
                        # Estimate input tokens
                        input_tokens = await self.count_tokens(messages, model)
                        total_tokens = input_tokens + output_tokens
                        cost = self._calculate_cost_internal(input_tokens, output_tokens, model)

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

        except APIConnectionError as e:
            self.record_failure()
            raise ProviderError(
                f"Failed to connect to OpenAI API: {str(e)}",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
                original_error=e,
            )
        except Exception as e:
            self.record_failure()
            raise ProviderError(
                f"Error streaming from OpenAI: {str(e)}",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
                original_error=e,
            )

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Count tokens using tiktoken.

        Args:
            messages: List of message dicts
            model: Model identifier

        Returns:
            Exact token count
        """
        model = model or self.default_model

        try:
            encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fallback to cl100k_base for unknown models
            encoding = tiktoken.get_encoding("cl100k_base")

        # Count tokens in messages
        # Format: <|im_start|>role\ncontent<|im_end|>
        num_tokens = 0
        for message in messages:
            num_tokens += 4  # Message formatting tokens
            for key, value in message.items():
                num_tokens += len(encoding.encode(str(value)))

        num_tokens += 2  # Reply priming tokens
        return num_tokens

    async def get_models(self) -> list[str]:
        """Get list of available OpenAI models.

        Returns:
            List of model identifiers
        """
        try:
            models = await self.client.models.list()
            # Filter to chat models only
            chat_models = [
                model.id
                for model in models.data
                if "gpt" in model.id.lower()
            ]
            return sorted(chat_models)
        except Exception:
            # Fallback to known models
            return [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-4",
                "gpt-3.5-turbo",
            ]

    async def health_check(self) -> bool:
        """Check if OpenAI API is accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            # Try to list models as a health check
            await self.client.models.list()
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
        # Handle model aliases
        model_key = model
        if "gpt-4o-mini" in model:
            model_key = "gpt-4o-mini"
        elif "gpt-4o" in model:
            model_key = "gpt-4o"
        elif "gpt-4-turbo" in model:
            model_key = "gpt-4-turbo"
        elif "gpt-4" in model:
            model_key = "gpt-4"
        elif "gpt-3.5-turbo" in model:
            model_key = "gpt-3.5-turbo"

        pricing = self.PRICING.get(model_key, self.PRICING["default"])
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
        model_key = model
        if "gpt-4o-mini" in model:
            model_key = "gpt-4o-mini"
        elif "gpt-4o" in model:
            model_key = "gpt-4o"
        elif "gpt-4-turbo" in model:
            model_key = "gpt-4-turbo"
        elif "gpt-4" in model:
            model_key = "gpt-4"
        elif "gpt-3.5-turbo" in model:
            model_key = "gpt-3.5-turbo"

        pricing = self.PRICING.get(model_key, self.PRICING["default"])
        return (tokens / 1_000_000) * pricing["output"]
