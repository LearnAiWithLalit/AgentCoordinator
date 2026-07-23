"""Enhanced provider router with comprehensive failover integration."""

import asyncio
import time
from enum import Enum
from typing import Any, AsyncIterator, Optional

from rich.console import Console

from .analytics import FailoverAnalytics
from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)
from .circuit_breaker import CircuitBreakerConfig, EnhancedCircuitBreaker
from .failover_manager import FailoverConfig, FailoverManager, FailoverStrategy
from .health_monitor import HealthMonitor
from .notifications import NotificationManager
from .quota_manager import QuotaLimits, QuotaManager
from .retry_handler import RetryConfig

console = Console()


class RoutingMode(Enum):
    """Routing mode for provider selection."""

    AUTO = "auto"  # local → cloud failover
    LOCAL_ONLY = "local_only"  # only use local providers
    CLOUD_ONLY = "cloud_only"  # only use cloud providers


class EnhancedProviderRouter:
    """Enhanced router with comprehensive failover management."""

    def __init__(
        self,
        providers: list[BaseProvider],
        mode: RoutingMode = RoutingMode.AUTO,
        failover_strategy: FailoverStrategy = FailoverStrategy.BALANCED,
        cost_limit: Optional[float] = None,
        config: Optional[dict] = None,
    ):
        """Initialize enhanced provider router.

        Args:
            providers: List of provider instances
            mode: Routing mode
            failover_strategy: Strategy for provider selection
            cost_limit: Maximum total cost allowed (USD)
            config: Additional configuration from YAML
        """
        self.providers = providers
        self.mode = mode
        self.cost_limit = cost_limit
        self.config = config or {}

        # Initialize failover configuration
        failover_config = FailoverConfig(
            strategy=failover_strategy,
            cost_weight=self.config.get("failover", {})
            .get("weights", {})
            .get("cost", 0.3),
            speed_weight=self.config.get("failover", {})
            .get("weights", {})
            .get("speed", 0.3),
            quality_weight=self.config.get("failover", {})
            .get("weights", {})
            .get("quality", 0.4),
            enable_quota_management=self.config.get("failover", {})
            .get("quota", {})
            .get("enabled", True),
            enable_health_monitoring=self.config.get("failover", {})
            .get("health_check", {})
            .get("enabled", True),
            enable_analytics=self.config.get("failover", {})
            .get("analytics", {})
            .get("enabled", True),
            enable_notifications=self.config.get("failover", {})
            .get("notifications", {})
            .get("enabled", True),
        )

        # Initialize retry configuration
        retry_config = RetryConfig(
            max_retries_per_provider=self.config.get("failover", {})
            .get("retry", {})
            .get("max_retries_per_provider", 3),
            max_retries_total=self.config.get("failover", {})
            .get("retry", {})
            .get("max_retries_total", 5),
            initial_backoff_ms=self.config.get("failover", {})
            .get("retry", {})
            .get("initial_backoff_ms", 1000),
            max_backoff_ms=self.config.get("failover", {})
            .get("retry", {})
            .get("max_backoff_ms", 60000),
            backoff_multiplier=self.config.get("failover", {})
            .get("retry", {})
            .get("backoff_multiplier", 2.0),
        )

        # Initialize failover manager
        self.failover_manager = FailoverManager(
            providers, failover_config, retry_config
        )

        # Set provider priorities from config
        priorities = self.config.get("failover", {}).get("priorities", {})
        for provider_name, priority in priorities.items():
            self.failover_manager.set_provider_priority(provider_name, priority)

        # Initialize quota manager with limits
        if self.failover_manager.quota_manager:
            self._setup_quota_limits()

        # Categorize providers
        self.local_providers = [p for p in providers if p.name == "ollama"]
        self.cloud_providers = [
            p for p in providers if p.name in ["anthropic", "openai"]
        ]

        self._total_cost = 0.0
        self._started = False

    async def start(self) -> None:
        """Start the router and all monitoring components."""
        if self._started:
            return

        await self.failover_manager.start()
        self._started = True

    async def stop(self) -> None:
        """Stop the router and all monitoring components."""
        if not self._started:
            return

        await self.failover_manager.stop()
        self._started = False

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Route chat request with intelligent failover.

        Args:
            messages: List of message dicts
            model: Optional model override
            **kwargs: Additional parameters

        Returns:
            ProviderResponse from successful provider

        Raises:
            ProviderError: If all providers fail
        """
        # Check global cost limit
        if self.cost_limit and self._total_cost >= self.cost_limit:
            if self.failover_manager.notifications:
                self.failover_manager.notifications.cost_limit_reached(
                    self.cost_limit
                )
            raise ProviderError(
                f"Cost limit of ${self.cost_limit:.2f} exceeded",
                error_type=ProviderErrorType.QUOTA_EXCEEDED,
                retryable=False,
            )

        # Filter providers by mode
        available_providers = self._get_providers_for_mode()

        # Execute with failover
        async def execute_request(provider: BaseProvider) -> ProviderResponse:
            return await provider.chat(messages, model, **kwargs)

        try:
            result, provider_name = await self.failover_manager.execute_with_failover(
                execute_request
            )

            # Update total cost
            self._total_cost += result.cost

            # Check cost limit warning
            if self.cost_limit and self._total_cost >= self.cost_limit * 0.8:
                if self.failover_manager.notifications:
                    self.failover_manager.notifications.cost_limit_warning(
                        self._total_cost, self.cost_limit
                    )

            # Record usage in analytics
            if self.failover_manager.analytics:
                self.failover_manager.analytics.record_request(
                    provider_name,
                    success=True,
                    tokens=result.tokens_used,
                    cost=result.cost,
                )

            # Record quota usage
            if self.failover_manager.quota_manager:
                self.failover_manager.quota_manager.record_usage(
                    provider_name, tokens=result.tokens_used, cost=result.cost
                )

                # Check for quota warnings
                status = self.failover_manager.quota_manager.get_status(provider_name)
                for warning in status.warnings:
                    if self.failover_manager.notifications:
                        self.failover_manager.notifications.notify(
                            warning, notification_type="warning"
                        )

            console.print(
                f"[green]✓ {provider_name} succeeded "
                f"(tokens: {result.tokens_used}, cost: ${result.cost:.4f})[/green]"
            )

            return result

        except ProviderError as e:
            # Record failure in analytics
            if self.failover_manager.analytics:
                for provider in available_providers:
                    self.failover_manager.analytics.record_request(
                        provider.name, success=False
                    )
            raise

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Route streaming chat request with intelligent failover.

        Args:
            messages: List of message dicts
            model: Optional model override
            **kwargs: Additional parameters

        Yields:
            StreamChunk objects from successful provider

        Raises:
            ProviderError: If all providers fail
        """
        # Check global cost limit
        if self.cost_limit and self._total_cost >= self.cost_limit:
            if self.failover_manager.notifications:
                self.failover_manager.notifications.cost_limit_reached(
                    self.cost_limit
                )
            raise ProviderError(
                f"Cost limit of ${self.cost_limit:.2f} exceeded",
                error_type=ProviderErrorType.QUOTA_EXCEEDED,
                retryable=False,
            )

        # For streaming, we try providers in order
        providers_to_try = await self.failover_manager._select_providers()
        providers_to_try = [
            p for p in providers_to_try if self._get_provider_by_name(p)
        ]

        for provider_name in providers_to_try:
            provider = self._get_provider_by_name(provider_name)
            if not provider:
                continue

            try:
                console.print(f"[cyan]Streaming from {provider_name}...[/cyan]")

                total_tokens = 0
                total_cost = 0.0

                async for chunk in provider.stream_chat(messages, model, **kwargs):
                    yield chunk

                    # Extract metadata from final chunk
                    if chunk.metadata:
                        total_tokens = chunk.metadata.get("tokens_used", 0)
                        total_cost = chunk.metadata.get("cost", 0.0)

                # Update costs and quota
                self._total_cost += total_cost

                if self.failover_manager.quota_manager:
                    self.failover_manager.quota_manager.record_usage(
                        provider_name, tokens=total_tokens, cost=total_cost
                    )

                if self.failover_manager.analytics:
                    self.failover_manager.analytics.record_request(
                        provider_name, success=True, tokens=total_tokens, cost=total_cost
                    )

                return

            except ProviderError as e:
                console.print(f"[red]✗ {provider_name} failed: {str(e)}[/red]")

                if self.failover_manager.analytics:
                    self.failover_manager.analytics.record_request(
                        provider_name, success=False
                    )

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
        """Count tokens using best available provider.

        Args:
            messages: List of message dicts
            model: Optional model identifier

        Returns:
            Token count
        """
        best_provider_name = await self.failover_manager.get_best_provider()
        if best_provider_name:
            provider = self._get_provider_by_name(best_provider_name)
            if provider:
                return await provider.count_tokens(messages, model)

        # Fallback estimation
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        return total_chars // 4

    async def health_check_all(self) -> dict[str, bool]:
        """Check health of all providers.

        Returns:
            Dictionary mapping provider name to health status
        """
        if self.failover_manager.health_monitor:
            health_status = self.failover_manager.health_monitor.get_all_health()
            return {
                name: health.status.value == "healthy"
                for name, health in health_status.items()
            }

        # Fallback to basic health check
        results = {}
        for provider in self.providers:
            try:
                is_healthy = await provider.health_check()
                results[provider.name] = is_healthy
            except Exception:
                results[provider.name] = False
        return results

    def get_stats(self) -> dict[str, Any]:
        """Get comprehensive statistics.

        Returns:
            Dictionary with provider stats and totals
        """
        stats = {
            "total_cost": self._total_cost,
            "mode": self.mode.value,
            "cost_limit": self.cost_limit,
            "providers": [p.get_stats() for p in self.providers],
        }

        # Add failover statistics
        if self.failover_manager.analytics:
            all_metrics = self.failover_manager.analytics.get_all_metrics()
            stats["analytics"] = {
                name: {
                    "total_requests": m.total_requests,
                    "success_rate": (
                        m.successful_requests / m.total_requests
                        if m.total_requests > 0
                        else 0.0
                    ),
                    "failover_count": m.failover_count,
                }
                for name, m in all_metrics.items()
            }

        # Add quota status
        if self.failover_manager.quota_manager:
            quota_status = self.failover_manager.quota_manager.get_all_status()
            stats["quotas"] = {
                name: {
                    "requests_today": status.usage.requests_today,
                    "tokens_today": status.usage.tokens_today,
                    "cost_today": status.usage.cost_today,
                    "is_exceeded": status.is_quota_exceeded,
                }
                for name, status in quota_status.items()
            }

        return stats

    def _get_providers_for_mode(self) -> list[BaseProvider]:
        """Get filtered list of providers based on routing mode.

        Returns:
            List of providers to use
        """
        if self.mode == RoutingMode.LOCAL_ONLY:
            return self.local_providers

        if self.mode == RoutingMode.CLOUD_ONLY:
            return self.cloud_providers

        # AUTO mode: use all providers
        return self.providers

    def _get_provider_by_name(self, name: str) -> Optional[BaseProvider]:
        """Get provider instance by name.

        Args:
            name: Provider name

        Returns:
            Provider instance or None
        """
        for provider in self.providers:
            if provider.name == name:
                return provider
        return None

    def _setup_quota_limits(self) -> None:
        """Setup quota limits from configuration."""
        if not self.failover_manager.quota_manager:
            return

        quota_config = self.config.get("failover", {}).get("quota", {})
        providers_config = quota_config.get("providers", {})

        for provider_name, limits in providers_config.items():
            quota_limits = QuotaLimits(
                requests_per_day=limits.get("requests_per_day"),
                tokens_per_day=limits.get("tokens_per_day"),
                cost_per_day=limits.get("cost_per_day"),
                requests_per_month=limits.get("requests_per_month"),
                tokens_per_month=limits.get("tokens_per_month"),
                cost_per_month=limits.get("cost_per_month"),
            )
            self.failover_manager.quota_manager.set_limits(
                provider_name, quota_limits
            )


# Maintain backward compatibility with old router name
ProviderRouter = EnhancedProviderRouter
