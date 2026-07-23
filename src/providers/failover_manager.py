"""Intelligent failover manager with multi-factor decision making."""

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .analytics import FailoverAnalytics
from .base import BaseProvider, ProviderError, ProviderErrorType
from .circuit_breaker import CircuitState, EnhancedCircuitBreaker
from .health_monitor import HealthMonitor, HealthStatus
from .notifications import NotificationManager
from .quota_manager import QuotaManager
from .retry_handler import RetryConfig, RetryHandler


class FailoverStrategy(Enum):
    """Failover strategy for provider selection."""

    PRIORITY = "priority"  # Try providers in configured order
    COST_OPTIMIZED = "cost"  # Choose cheapest available
    SPEED_OPTIMIZED = "speed"  # Choose fastest responding
    QUALITY_OPTIMIZED = "quality"  # Choose most capable
    BALANCED = "balanced"  # Balance cost, speed, and quality


@dataclass
class ProviderScore:
    """Score for provider selection."""

    provider: str
    total_score: float
    health_score: float
    cost_score: float
    speed_score: float
    quality_score: float
    available: bool
    reason: str = ""


@dataclass
class FailoverConfig:
    """Configuration for failover manager."""

    strategy: FailoverStrategy = FailoverStrategy.BALANCED
    cost_weight: float = 0.3
    speed_weight: float = 0.3
    quality_weight: float = 0.4
    enable_quota_management: bool = True
    enable_health_monitoring: bool = True
    enable_analytics: bool = True
    enable_notifications: bool = True


class FailoverManager:
    """Intelligent failover manager with multi-factor decision making."""

    def __init__(
        self,
        providers: List[BaseProvider],
        config: Optional[FailoverConfig] = None,
        retry_config: Optional[RetryConfig] = None,
    ):
        """Initialize failover manager.

        Args:
            providers: List of provider instances
            config: Failover configuration
            retry_config: Retry configuration
        """
        self.providers = {p.name: p for p in providers}
        self.config = config or FailoverConfig()

        # Initialize components
        self.circuit_breakers: Dict[str, EnhancedCircuitBreaker] = {
            name: EnhancedCircuitBreaker() for name in self.providers.keys()
        }

        self.health_monitor = HealthMonitor(providers) if self.config.enable_health_monitoring else None
        self.quota_manager = QuotaManager() if self.config.enable_quota_management else None
        self.analytics = FailoverAnalytics() if self.config.enable_analytics else None
        self.notifications = NotificationManager() if self.config.enable_notifications else None
        self.retry_handler = RetryHandler(retry_config)

        # Provider priorities (lower is better)
        self.priorities: Dict[str, int] = {}

        # Running state
        self._started = False

    async def start(self) -> None:
        """Start failover manager and monitoring."""
        if self._started:
            return

        if self.health_monitor:
            await self.health_monitor.start()

        self._started = True

    async def stop(self) -> None:
        """Stop failover manager and monitoring."""
        if not self._started:
            return

        if self.health_monitor:
            await self.health_monitor.stop()

        self._started = False

    def set_provider_priority(self, provider: str, priority: int) -> None:
        """Set priority for a provider.

        Args:
            provider: Provider name
            priority: Priority value (lower is better)
        """
        self.priorities[provider] = priority

    async def execute_with_failover(
        self,
        func: Callable[[BaseProvider], Any],
        **kwargs: Any,
    ) -> tuple[Any, str]:
        """Execute function with intelligent failover.

        Args:
            func: Async function to execute with provider
            **kwargs: Additional arguments

        Returns:
            Tuple of (result, provider_name)

        Raises:
            ProviderError: If all providers fail
        """
        # Get ordered list of providers to try
        providers_to_try = await self._select_providers()

        if not providers_to_try:
            if self.notifications:
                self.notifications.all_providers_failed(list(self.providers.keys()))
            raise ProviderError(
                "No available providers",
                error_type=ProviderErrorType.UNKNOWN,
                retryable=False,
            )

        last_error: Optional[ProviderError] = None
        previous_provider: Optional[str] = None

        for provider_name in providers_to_try:
            provider = self.providers[provider_name]

            # Check circuit breaker
            if not await self.circuit_breakers[provider_name].can_attempt():
                if self.notifications and self.notifications.verbose:
                    self.notifications.notify(
                        f"Skipping {provider_name} (circuit breaker open)",
                        notification_type="warning",
                    )
                continue

            # Check quota
            if self.quota_manager and not self.quota_manager.check_quota(provider_name):
                if self.notifications:
                    self.notifications.quota_exceeded(provider_name, "requests")
                continue

            # Try provider with retry logic
            try:
                # Record request start
                start_time = None
                if self.health_monitor:
                    start_time = await self.health_monitor.record_request_start(provider_name)

                # Execute function with retry
                result = await self.retry_handler.retry_with_backoff(func, provider)

                # Record success
                await self._record_success(provider_name, start_time)

                # Notify if switched providers
                if previous_provider and previous_provider != provider_name:
                    if self.notifications:
                        self.notifications.provider_switched(
                            previous_provider,
                            provider_name,
                            "Failover to available provider",
                        )

                return result, provider_name

            except ProviderError as e:
                last_error = e
                previous_provider = provider_name

                # Record failure
                await self._record_failure(provider_name, e)

                # Notify about circuit breaker if opened
                cb_state = self.circuit_breakers[provider_name].get_state()
                if cb_state == CircuitState.OPEN:
                    if self.notifications:
                        self.notifications.circuit_breaker_opened(provider_name)

                continue

        # All providers failed
        if self.notifications:
            self.notifications.all_providers_failed(list(providers_to_try))

        if self.analytics:
            self.analytics.record_failover(
                previous_provider or "none",
                "none",
                "All providers failed",
                last_error.error_type if last_error else None,
                success=False,
            )

        raise ProviderError(
            f"All providers failed. Last error: {last_error}",
            error_type=ProviderErrorType.UNKNOWN,
            retryable=False,
            original_error=last_error,
        )

    async def get_best_provider(self) -> Optional[str]:
        """Get the best provider based on current strategy.

        Returns:
            Provider name or None if no providers available
        """
        providers = await self._select_providers()
        return providers[0] if providers else None

    async def _select_providers(self) -> List[str]:
        """Select and order providers based on strategy.

        Returns:
            Ordered list of provider names to try
        """
        if self.config.strategy == FailoverStrategy.PRIORITY:
            return self._select_by_priority()
        elif self.config.strategy == FailoverStrategy.COST_OPTIMIZED:
            return await self._select_by_cost()
        elif self.config.strategy == FailoverStrategy.SPEED_OPTIMIZED:
            return await self._select_by_speed()
        elif self.config.strategy == FailoverStrategy.QUALITY_OPTIMIZED:
            return await self._select_by_quality()
        else:  # BALANCED
            return await self._select_balanced()

    def _select_by_priority(self) -> List[str]:
        """Select providers by configured priority.

        Returns:
            Providers ordered by priority
        """
        # Sort by priority, then by name for stability
        providers = list(self.providers.keys())
        providers.sort(key=lambda p: (self.priorities.get(p, 999), p))
        return [p for p in providers if self._is_provider_available(p)]

    async def _select_by_cost(self) -> List[str]:
        """Select providers optimized for cost.

        Returns:
            Providers ordered by cost (cheapest first)
        """
        scores = await self._calculate_provider_scores()
        scores.sort(key=lambda s: (-s.cost_score, s.provider))
        return [s.provider for s in scores if s.available]

    async def _select_by_speed(self) -> List[str]:
        """Select providers optimized for speed.

        Returns:
            Providers ordered by speed (fastest first)
        """
        scores = await self._calculate_provider_scores()
        scores.sort(key=lambda s: (-s.speed_score, s.provider))
        return [s.provider for s in scores if s.available]

    async def _select_by_quality(self) -> List[str]:
        """Select providers optimized for quality.

        Returns:
            Providers ordered by quality (best first)
        """
        scores = await self._calculate_provider_scores()
        scores.sort(key=lambda s: (-s.quality_score, s.provider))
        return [s.provider for s in scores if s.available]

    async def _select_balanced(self) -> List[str]:
        """Select providers with balanced scoring.

        Returns:
            Providers ordered by balanced score
        """
        scores = await self._calculate_provider_scores()
        scores.sort(key=lambda s: (-s.total_score, s.provider))
        return [s.provider for s in scores if s.available]

    async def _calculate_provider_scores(self) -> List[ProviderScore]:
        """Calculate scores for all providers.

        Returns:
            List of ProviderScore objects
        """
        scores = []

        for provider_name in self.providers.keys():
            # Check availability
            available = self._is_provider_available(provider_name)

            # Health score
            health_score = self.circuit_breakers[provider_name].get_health_score()
            if self.health_monitor:
                health = self.health_monitor.get_health(provider_name)
                if health:
                    health_score = (health_score + health.health_score) / 2

            # Cost score (simplified - local providers get higher score)
            cost_score = 100.0 if provider_name == "ollama" else 50.0

            # Speed score (from health monitor)
            speed_score = 100.0
            if self.health_monitor:
                health = self.health_monitor.get_health(provider_name)
                if health and health.avg_response_time > 0:
                    # Lower response time = higher score
                    speed_score = min(100.0, 10000 / health.avg_response_time)

            # Quality score (based on provider capability)
            quality_scores = {
                "anthropic": 100.0,
                "openai": 90.0,
                "ollama": 70.0,
            }
            quality_score = quality_scores.get(provider_name, 50.0)

            # Calculate total score
            total_score = (
                health_score * 0.3 +  # Health is always important
                cost_score * self.config.cost_weight +
                speed_score * self.config.speed_weight +
                quality_score * self.config.quality_weight
            )

            scores.append(
                ProviderScore(
                    provider=provider_name,
                    total_score=total_score,
                    health_score=health_score,
                    cost_score=cost_score,
                    speed_score=speed_score,
                    quality_score=quality_score,
                    available=available,
                )
            )

        return scores

    def _is_provider_available(self, provider_name: str) -> bool:
        """Check if provider is available for requests.

        Args:
            provider_name: Provider name

        Returns:
            True if available, False otherwise
        """
        # Check circuit breaker
        cb = self.circuit_breakers[provider_name]
        if cb.get_state() == CircuitState.OPEN:
            return False

        # Check health
        if self.health_monitor:
            health = self.health_monitor.get_health(provider_name)
            if health and health.status == HealthStatus.UNHEALTHY:
                return False

        # Check quota
        if self.quota_manager:
            if not self.quota_manager.check_quota(provider_name):
                return False

        return True

    async def _record_success(
        self, provider_name: str, start_time: Optional[float]
    ) -> None:
        """Record successful request.

        Args:
            provider_name: Provider name
            start_time: Request start time
        """
        # Update circuit breaker
        await self.circuit_breakers[provider_name].record_success()

        # Update health monitor
        if self.health_monitor and start_time:
            await self.health_monitor.record_request_success(provider_name, start_time)

        # Notify about circuit breaker closing
        if self.circuit_breakers[provider_name].get_state() == CircuitState.CLOSED:
            if self.notifications:
                self.notifications.circuit_breaker_closed(provider_name)

    async def _record_failure(self, provider_name: str, error: ProviderError) -> None:
        """Record failed request.

        Args:
            provider_name: Provider name
            error: Error that occurred
        """
        # Update circuit breaker
        await self.circuit_breakers[provider_name].record_failure(
            error.error_type.value if error.error_type else None
        )

        # Update health monitor
        if self.health_monitor:
            await self.health_monitor.record_request_failure(
                provider_name, error.error_type.value if error.error_type else "unknown"
            )

        # Check provider health
        if self.health_monitor:
            health = self.health_monitor.get_health(provider_name)
            if health and health.status != HealthStatus.HEALTHY:
                if self.notifications:
                    self.notifications.provider_unhealthy(
                        provider_name, health.health_score
                    )
