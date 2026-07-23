"""Provider router with failover and circuit breaker."""

import asyncio
from enum import Enum
from typing import Any, AsyncIterator, Optional

from rich.console import Console

from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)

console = Console()


class RoutingMode(Enum):
    """Routing mode for provider selection."""

    AUTO = "auto"  # local → cloud failover
    LOCAL_ONLY = "local_only"  # only use local providers
    CLOUD_ONLY = "cloud_only"  # only use cloud providers


class CircuitBreaker:
    """Circuit breaker for provider failover."""

    def __init__(self, failure_threshold: int = 3, timeout: int = 60):
        """Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            timeout: Seconds to wait before trying again
        """
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.is_open = False

    def record_success(self) -> None:
        """Record successful request."""
        self.failure_count = 0
        self.is_open = False
        self.last_failure_time = None

    def record_failure(self) -> None:
        """Record failed request."""
        import time

        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.is_open = True

    def can_attempt(self) -> bool:
        """Check if request can be attempted.

        Returns:
            True if circuit is closed or timeout expired
        """
        if not self.is_open:
            return True

        import time

        if self.last_failure_time:
            elapsed = time.time() - self.last_failure_time
            if elapsed >= self.timeout:
                # Try half-open state
                self.is_open = False
                self.failure_count = 0
                return True

        return False


class ProviderRouter:
    """Router for managing multiple providers with failover."""

    def __init__(
        self,
        providers: list[BaseProvider],
        mode: RoutingMode = RoutingMode.AUTO,
        max_retries: int = 2,
        cost_limit: Optional[float] = None,
    ):
        """Initialize provider router.

        Args:
            providers: List of provider instances
            mode: Routing mode
            max_retries: Maximum retry attempts per provider
            cost_limit: Maximum total cost allowed (USD)
        """
        self.providers = providers
        self.mode = mode
        self.max_retries = max_retries
        self.cost_limit = cost_limit

        # Circuit breakers per provider
        self.circuit_breakers = {
            provider.name: CircuitBreaker() for provider in providers
        }

        # Categorize providers
        self.local_providers = [p for p in providers if p.name == "ollama"]
        self.cloud_providers = [p for p in providers if p.name in ["anthropic", "openai", "openrouter", "omniroute"]]

        self._total_cost = 0.0

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Route chat request with failover.

        Args:
            messages: List of message dicts
            model: Optional model override
            **kwargs: Additional parameters

        Returns:
            ProviderResponse from successful provider

        Raises:
            ProviderError: If all providers fail
        """
        # Check cost limit
        if self.cost_limit and self._total_cost >= self.cost_limit:
            raise ProviderError(
                f"Cost limit of ${self.cost_limit:.2f} exceeded",
                error_type=ProviderErrorType.QUOTA_EXCEEDED,
                retryable=False,
            )

        providers_to_try = self._get_providers_for_mode()

        last_error: Optional[ProviderError] = None

        for provider in providers_to_try:
            # Check circuit breaker
            if not self.circuit_breakers[provider.name].can_attempt():
                console.print(
                    f"[yellow]Skipping {provider.name} (circuit breaker open)[/yellow]"
                )
                continue

            # Try provider with retries
            for attempt in range(self.max_retries):
                try:
                    console.print(f"[cyan]Trying {provider.name}...[/cyan]")
                    response = await provider.chat(messages, model, **kwargs)

                    # Success!
                    self.circuit_breakers[provider.name].record_success()
                    self._total_cost += response.cost

                    console.print(
                        f"[green]✓ {provider.name} succeeded "
                        f"(tokens: {response.tokens_used}, "
                        f"cost: ${response.cost:.4f})[/green]"
                    )

                    return response

                except ProviderError as e:
                    last_error = e
                    self.circuit_breakers[provider.name].record_failure()

                    if not e.retryable or attempt == self.max_retries - 1:
                        console.print(
                            f"[red]✗ {provider.name} failed: {str(e)}[/red]"
                        )
                        break

                    # Exponential backoff
                    wait_time = 2 ** attempt
                    console.print(
                        f"[yellow]Retrying {provider.name} in {wait_time}s...[/yellow]"
                    )
                    await asyncio.sleep(wait_time)

        # All providers failed
        error_msg = f"All providers failed. Last error: {last_error}"
        raise ProviderError(
            error_msg,
            error_type=ProviderErrorType.UNKNOWN,
            retryable=False,
            original_error=last_error,
        )

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Route streaming chat request with failover.

        Args:
            messages: List of message dicts
            model: Optional model override
            **kwargs: Additional parameters

        Yields:
            StreamChunk objects from successful provider

        Raises:
            ProviderError: If all providers fail
        """
        # Check cost limit
        if self.cost_limit and self._total_cost >= self.cost_limit:
            raise ProviderError(
                f"Cost limit of ${self.cost_limit:.2f} exceeded",
                error_type=ProviderErrorType.QUOTA_EXCEEDED,
                retryable=False,
            )

        providers_to_try = self._get_providers_for_mode()

        for provider in providers_to_try:
            if not self.circuit_breakers[provider.name].can_attempt():
                continue

            try:
                console.print(f"[cyan]Streaming from {provider.name}...[/cyan]")

                async for chunk in provider.stream_chat(messages, model, **kwargs):
                    yield chunk

                    # Update cost from final metadata
                    if chunk.metadata and "cost" in chunk.metadata:
                        self._total_cost += chunk.metadata["cost"]

                self.circuit_breakers[provider.name].record_success()
                return

            except ProviderError as e:
                self.circuit_breakers[provider.name].record_failure()
                console.print(f"[red]✗ {provider.name} failed: {str(e)}[/red]")

                if not e.retryable:
                    continue

        raise ProviderError(
            "All providers failed for streaming",
            error_type=ProviderErrorType.UNKNOWN,
            retryable=False,
        )

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Count tokens using first available provider.

        Args:
            messages: List of message dicts
            model: Optional model identifier

        Returns:
            Token count
        """
        for provider in self.providers:
            if provider.is_healthy():
                return await provider.count_tokens(messages, model)

        # Fallback estimation
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        return total_chars // 4

    async def health_check_all(self) -> dict[str, bool]:
        """Check health of all providers.

        Returns:
            Dictionary mapping provider name to health status
        """
        results = {}
        for provider in self.providers:
            try:
                is_healthy = await provider.health_check()
                results[provider.name] = is_healthy
            except Exception:
                results[provider.name] = False
        return results

    def get_stats(self) -> dict[str, Any]:
        """Get statistics for all providers.

        Returns:
            Dictionary with provider stats and totals
        """
        provider_stats = [provider.get_stats() for provider in self.providers]

        return {
            "providers": provider_stats,
            "total_cost": self._total_cost,
            "mode": self.mode.value,
            "cost_limit": self.cost_limit,
            "circuit_breakers": {
                name: {
                    "is_open": cb.is_open,
                    "failure_count": cb.failure_count,
                }
                for name, cb in self.circuit_breakers.items()
            },
        }

    def _get_providers_for_mode(self) -> list[BaseProvider]:
        """Get ordered list of providers based on routing mode.

        Returns:
            List of providers to try in order
        """
        if self.mode == RoutingMode.LOCAL_ONLY:
            return self.local_providers

        if self.mode == RoutingMode.CLOUD_ONLY:
            return self.cloud_providers

        # AUTO mode: local first, then cloud
        return self.local_providers + self.cloud_providers
