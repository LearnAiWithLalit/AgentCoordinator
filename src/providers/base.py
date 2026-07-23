"""Abstract base class for AI providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncIterator, Optional


class ProviderErrorType(Enum):
    """Types of provider errors for proper handling."""

    NETWORK = "network"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    QUOTA_EXCEEDED = "quota_exceeded"
    INVALID_REQUEST = "invalid_request"
    MODEL_NOT_FOUND = "model_not_found"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


class ProviderError(Exception):
    """Base exception for provider errors."""

    def __init__(
        self,
        message: str,
        error_type: ProviderErrorType = ProviderErrorType.UNKNOWN,
        retryable: bool = False,
        original_error: Optional[Exception] = None,
    ):
        super().__init__(message)
        self.error_type = error_type
        self.retryable = retryable
        self.original_error = original_error


@dataclass
class ProviderResponse:
    """Standardized response format across all providers."""

    content: str
    model: str
    provider: str
    tokens_used: int
    cost: float
    metadata: dict[str, Any]
    finish_reason: Optional[str] = None


@dataclass
class StreamChunk:
    """Chunk from streaming response."""

    content: str
    finish_reason: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


class BaseProvider(ABC):
    """Abstract base class for AI providers."""

    def __init__(self, config: dict[str, Any]):
        """Initialize provider with configuration.

        Args:
            config: Provider-specific configuration
        """
        self.config = config
        self.name = self.__class__.__name__.replace("Provider", "").lower()
        self._healthy = True
        self._failure_count = 0
        self._total_cost = 0.0
        self._total_tokens = 0

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Send chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Optional model override
            **kwargs: Additional provider-specific parameters

        Returns:
            ProviderResponse with standardized format

        Raises:
            ProviderError: If request fails
        """
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Stream chat completion response.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Optional model override
            **kwargs: Additional provider-specific parameters

        Yields:
            StreamChunk objects as they arrive

        Raises:
            ProviderError: If request fails
        """
        pass

    @abstractmethod
    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Count tokens in messages for a specific model.

        Args:
            messages: List of message dicts
            model: Model to count tokens for

        Returns:
            Estimated token count
        """
        pass

    @abstractmethod
    async def get_models(self) -> list[str]:
        """Get list of available models.

        Returns:
            List of model identifiers
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if provider is healthy and available.

        Returns:
            True if provider is healthy, False otherwise
        """
        pass

    def calculate_cost(self, tokens: int, model: str) -> float:
        """Calculate cost for token usage.

        Args:
            tokens: Number of tokens used
            model: Model identifier

        Returns:
            Cost in USD
        """
        # Override in subclasses with actual pricing
        return 0.0

    def record_success(self) -> None:
        """Record successful request."""
        self._failure_count = 0
        self._healthy = True

    def record_failure(self) -> None:
        """Record failed request."""
        self._failure_count += 1
        if self._failure_count >= self.config.get("max_failures", 3):
            self._healthy = False

    def is_healthy(self) -> bool:
        """Check if provider is currently healthy.

        Returns:
            True if healthy, False otherwise
        """
        return self._healthy

    def get_stats(self) -> dict[str, Any]:
        """Get provider statistics.

        Returns:
            Dictionary with usage statistics
        """
        return {
            "provider": self.name,
            "healthy": self._healthy,
            "failure_count": self._failure_count,
            "total_cost": self._total_cost,
            "total_tokens": self._total_tokens,
        }
