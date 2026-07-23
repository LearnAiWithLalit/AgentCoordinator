"""Retry logic with exponential backoff for provider requests."""

import asyncio
import random
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypeVar

from .base import ProviderError, ProviderErrorType

T = TypeVar("T")


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""

    max_retries_per_provider: int = 3
    max_retries_total: int = 5
    initial_backoff_ms: int = 1000
    max_backoff_ms: int = 60000
    backoff_multiplier: float = 2.0
    jitter_factor: float = 0.2  # ±20% randomness


class RetryHandler:
    """Handle retries with exponential backoff and jitter."""

    def __init__(self, config: Optional[RetryConfig] = None):
        """Initialize retry handler.

        Args:
            config: Retry configuration
        """
        self.config = config or RetryConfig()

    def should_retry(self, error: ProviderError, attempt: int) -> bool:
        """Determine if error should be retried.

        Args:
            error: The error that occurred
            attempt: Current attempt number (0-indexed)

        Returns:
            True if should retry, False otherwise
        """
        # Check if we've exceeded max retries
        if attempt >= self.config.max_retries_per_provider:
            return False

        # Check if error is retryable
        if not error.retryable:
            return False

        # Determine based on error type
        retryable_types = {
            ProviderErrorType.NETWORK,
            ProviderErrorType.TIMEOUT,
            ProviderErrorType.RATE_LIMIT,
        }

        return error.error_type in retryable_types

    def get_backoff_time(self, attempt: int, error_type: ProviderErrorType) -> float:
        """Calculate backoff time for retry.

        Args:
            attempt: Current attempt number (0-indexed)
            error_type: Type of error

        Returns:
            Backoff time in seconds
        """
        # Base backoff with exponential increase
        backoff_ms = min(
            self.config.initial_backoff_ms
            * (self.config.backoff_multiplier ** attempt),
            self.config.max_backoff_ms,
        )

        # Add jitter to prevent thundering herd
        jitter_range = backoff_ms * self.config.jitter_factor
        jitter = random.uniform(-jitter_range, jitter_range)
        backoff_ms = max(0, backoff_ms + jitter)

        # Special handling for rate limits - longer backoff
        if error_type == ProviderErrorType.RATE_LIMIT:
            backoff_ms *= 2

        return backoff_ms / 1000.0  # Convert to seconds

    async def retry_with_backoff(
        self,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """Execute function with retry and backoff logic.

        Args:
            func: Async function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func

        Returns:
            Result from successful function execution

        Raises:
            ProviderError: If all retries fail
        """
        last_error: Optional[ProviderError] = None
        attempt = 0

        while attempt < self.config.max_retries_per_provider:
            try:
                return await func(*args, **kwargs)

            except ProviderError as e:
                last_error = e

                if not self.should_retry(e, attempt):
                    raise

                # Calculate backoff time
                backoff_time = self.get_backoff_time(attempt, e.error_type)

                # Wait before retry
                await asyncio.sleep(backoff_time)

                attempt += 1

        # All retries exhausted
        raise last_error or ProviderError(
            "All retries failed",
            error_type=ProviderErrorType.UNKNOWN,
            retryable=False,
        )


class MultiProviderRetryHandler:
    """Handle retries across multiple providers."""

    def __init__(self, config: Optional[RetryConfig] = None):
        """Initialize multi-provider retry handler.

        Args:
            config: Retry configuration
        """
        self.config = config or RetryConfig()
        self.retry_handler = RetryHandler(config)

    async def retry_across_providers(
        self,
        providers: list[str],
        func: Callable[[str], Any],
        *args: Any,
        **kwargs: Any,
    ) -> tuple[T, str]:
        """Execute function across providers with retry logic.

        Args:
            providers: List of provider names to try
            func: Async function that takes provider name and returns result
            *args: Additional positional arguments for func
            **kwargs: Additional keyword arguments for func

        Returns:
            Tuple of (result, provider_name) from successful execution

        Raises:
            ProviderError: If all providers and retries fail
        """
        total_attempts = 0
        errors: list[tuple[str, ProviderError]] = []

        for provider_name in providers:
            if total_attempts >= self.config.max_retries_total:
                break

            attempt = 0
            while attempt < self.config.max_retries_per_provider:
                if total_attempts >= self.config.max_retries_total:
                    break

                try:
                    result = await func(provider_name, *args, **kwargs)
                    return result, provider_name

                except ProviderError as e:
                    errors.append((provider_name, e))
                    total_attempts += 1

                    # Check if should retry this provider
                    if not self.retry_handler.should_retry(e, attempt):
                        break

                    # Calculate backoff
                    backoff_time = self.retry_handler.get_backoff_time(
                        attempt, e.error_type
                    )

                    # Wait before retry
                    await asyncio.sleep(backoff_time)

                    attempt += 1

        # All providers and retries failed
        error_summary = "; ".join(
            f"{provider}: {error}" for provider, error in errors
        )
        raise ProviderError(
            f"All providers failed after {total_attempts} attempts. Errors: {error_summary}",
            error_type=ProviderErrorType.UNKNOWN,
            retryable=False,
        )


def is_transient_error(error: Exception) -> bool:
    """Check if error is transient and should be retried.

    Args:
        error: The error to check

    Returns:
        True if error is transient
    """
    if isinstance(error, ProviderError):
        return error.retryable

    # Check for common transient errors
    transient_error_messages = [
        "timeout",
        "connection",
        "network",
        "temporarily unavailable",
        "service unavailable",
        "too many requests",
        "rate limit",
    ]

    error_str = str(error).lower()
    return any(msg in error_str for msg in transient_error_messages)


def get_error_type(error: Exception) -> ProviderErrorType:
    """Determine error type from exception.

    Args:
        error: The error to classify

    Returns:
        ProviderErrorType classification
    """
    if isinstance(error, ProviderError):
        return error.error_type

    error_str = str(error).lower()

    if "timeout" in error_str:
        return ProviderErrorType.TIMEOUT
    elif "connection" in error_str or "network" in error_str:
        return ProviderErrorType.NETWORK
    elif "rate limit" in error_str or "too many requests" in error_str:
        return ProviderErrorType.RATE_LIMIT
    elif "quota" in error_str or "exceeded" in error_str:
        return ProviderErrorType.QUOTA_EXCEEDED
    elif "auth" in error_str or "unauthorized" in error_str:
        return ProviderErrorType.AUTHENTICATION
    elif "not found" in error_str:
        return ProviderErrorType.MODEL_NOT_FOUND
    else:
        return ProviderErrorType.UNKNOWN
