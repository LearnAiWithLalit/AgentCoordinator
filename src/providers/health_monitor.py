"""Provider health monitoring with active and passive checks."""

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from .base import BaseProvider


class HealthStatus(Enum):
    """Provider health status levels."""

    HEALTHY = "healthy"  # Normal operation
    DEGRADED = "degraded"  # Experiencing issues but functional
    UNHEALTHY = "unhealthy"  # Not functional


@dataclass
class ProviderHealth:
    """Health information for a provider."""

    status: HealthStatus = HealthStatus.HEALTHY
    success_rate: float = 1.0  # 0.0-1.0
    avg_response_time: float = 0.0  # milliseconds
    error_count_last_hour: int = 0
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    health_score: int = 100  # 0-100
    last_check: Optional[datetime] = None
    consecutive_failures: int = 0
    consecutive_successes: int = 0


@dataclass
class ResponseTimeTracker:
    """Track response times with rolling average."""

    times: list[float] = field(default_factory=list)
    max_samples: int = 100

    def add(self, response_time: float) -> None:
        """Add a response time sample."""
        self.times.append(response_time)
        if len(self.times) > self.max_samples:
            self.times.pop(0)

    def get_average(self) -> float:
        """Get average response time."""
        if not self.times:
            return 0.0
        return sum(self.times) / len(self.times)

    def get_percentile(self, percentile: float) -> float:
        """Get percentile response time.

        Args:
            percentile: Percentile to calculate (0.0-1.0)

        Returns:
            Response time at percentile
        """
        if not self.times:
            return 0.0
        sorted_times = sorted(self.times)
        index = int(len(sorted_times) * percentile)
        return sorted_times[min(index, len(sorted_times) - 1)]


@dataclass
class ErrorTracker:
    """Track errors with timestamps."""

    errors: list[tuple[float, str]] = field(default_factory=list)  # (timestamp, error_type)
    max_age_seconds: float = 3600.0  # 1 hour

    def add(self, error_type: str) -> None:
        """Add an error."""
        self.errors.append((time.time(), error_type))
        self._cleanup_old()

    def get_count(self) -> int:
        """Get count of recent errors."""
        self._cleanup_old()
        return len(self.errors)

    def _cleanup_old(self) -> None:
        """Remove errors older than max_age."""
        cutoff = time.time() - self.max_age_seconds
        self.errors = [(ts, et) for ts, et in self.errors if ts >= cutoff]


class HealthMonitor:
    """Monitor provider health with active and passive checks."""

    def __init__(
        self,
        providers: list[BaseProvider],
        check_interval: int = 60,
        enable_active_checks: bool = True,
    ):
        """Initialize health monitor.

        Args:
            providers: List of providers to monitor
            check_interval: Seconds between active health checks
            enable_active_checks: Whether to perform active checks
        """
        self.providers = {p.name: p for p in providers}
        self.check_interval = check_interval
        self.enable_active_checks = enable_active_checks

        # Health tracking
        self.health: Dict[str, ProviderHealth] = {
            name: ProviderHealth() for name in self.providers.keys()
        }

        # Response time tracking
        self.response_times: Dict[str, ResponseTimeTracker] = {
            name: ResponseTimeTracker() for name in self.providers.keys()
        }

        # Error tracking
        self.error_trackers: Dict[str, ErrorTracker] = {
            name: ErrorTracker() for name in self.providers.keys()
        }

        # Success/failure tracking
        self.request_counts: Dict[str, Dict[str, int]] = {
            name: {"success": 0, "failure": 0} for name in self.providers.keys()
        }

        self._monitor_task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self) -> None:
        """Start health monitoring."""
        if self._running:
            return

        self._running = True
        if self.enable_active_checks:
            self._monitor_task = asyncio.create_task(self._monitor_loop())

    async def stop(self) -> None:
        """Stop health monitoring."""
        self._running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass

    async def record_request_start(self, provider_name: str) -> float:
        """Record the start of a request.

        Args:
            provider_name: Name of the provider

        Returns:
            Start timestamp
        """
        return time.time()

    async def record_request_success(
        self, provider_name: str, start_time: float
    ) -> None:
        """Record successful request.

        Args:
            provider_name: Name of the provider
            start_time: Request start timestamp
        """
        if provider_name not in self.health:
            return

        # Calculate response time
        response_time = (time.time() - start_time) * 1000  # Convert to ms
        self.response_times[provider_name].add(response_time)

        # Update counters
        self.request_counts[provider_name]["success"] += 1
        health = self.health[provider_name]
        health.last_success = datetime.now()
        health.consecutive_successes += 1
        health.consecutive_failures = 0

        # Update health metrics
        await self._update_health_metrics(provider_name)

    async def record_request_failure(
        self, provider_name: str, error_type: str = "unknown"
    ) -> None:
        """Record failed request.

        Args:
            provider_name: Name of the provider
            error_type: Type of error that occurred
        """
        if provider_name not in self.health:
            return

        # Update counters
        self.request_counts[provider_name]["failure"] += 1
        self.error_trackers[provider_name].add(error_type)

        health = self.health[provider_name]
        health.last_failure = datetime.now()
        health.consecutive_failures += 1
        health.consecutive_successes = 0

        # Update health metrics
        await self._update_health_metrics(provider_name)

    def get_health(self, provider_name: str) -> Optional[ProviderHealth]:
        """Get health status for a provider.

        Args:
            provider_name: Name of the provider

        Returns:
            ProviderHealth or None if provider not found
        """
        return self.health.get(provider_name)

    def get_all_health(self) -> Dict[str, ProviderHealth]:
        """Get health status for all providers.

        Returns:
            Dictionary mapping provider name to health
        """
        return self.health.copy()

    def get_healthy_providers(self) -> list[str]:
        """Get list of healthy provider names.

        Returns:
            List of provider names with HEALTHY status
        """
        return [
            name
            for name, health in self.health.items()
            if health.status == HealthStatus.HEALTHY
        ]

    def get_best_provider(self) -> Optional[str]:
        """Get the best provider based on health score.

        Returns:
            Provider name with highest health score, or None
        """
        if not self.health:
            return None

        return max(
            self.health.items(),
            key=lambda x: (x[1].health_score, -x[1].avg_response_time),
        )[0]

    async def _monitor_loop(self) -> None:
        """Main monitoring loop for active health checks."""
        while self._running:
            try:
                await asyncio.sleep(self.check_interval)
                await self._perform_health_checks()
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log error but continue monitoring
                print(f"Error in health monitor loop: {e}")

    async def _perform_health_checks(self) -> None:
        """Perform active health checks on all providers."""
        tasks = []
        for provider_name, provider in self.providers.items():
            task = self._check_provider_health(provider_name, provider)
            tasks.append(task)

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _check_provider_health(
        self, provider_name: str, provider: BaseProvider
    ) -> None:
        """Check health of a single provider.

        Args:
            provider_name: Name of the provider
            provider: Provider instance
        """
        start_time = time.time()
        health = self.health[provider_name]

        try:
            is_healthy = await asyncio.wait_for(
                provider.health_check(), timeout=5.0
            )

            response_time = (time.time() - start_time) * 1000
            self.response_times[provider_name].add(response_time)

            if is_healthy:
                health.consecutive_successes += 1
                health.consecutive_failures = 0
                health.last_success = datetime.now()
            else:
                health.consecutive_failures += 1
                health.consecutive_successes = 0
                health.last_failure = datetime.now()

        except asyncio.TimeoutError:
            health.consecutive_failures += 1
            health.consecutive_successes = 0
            health.last_failure = datetime.now()
            self.error_trackers[provider_name].add("timeout")

        except Exception as e:
            health.consecutive_failures += 1
            health.consecutive_successes = 0
            health.last_failure = datetime.now()
            self.error_trackers[provider_name].add(type(e).__name__)

        finally:
            health.last_check = datetime.now()
            await self._update_health_metrics(provider_name)

    async def _update_health_metrics(self, provider_name: str) -> None:
        """Update health metrics for a provider.

        Args:
            provider_name: Name of the provider
        """
        health = self.health[provider_name]
        counts = self.request_counts[provider_name]

        # Calculate success rate
        total_requests = counts["success"] + counts["failure"]
        if total_requests > 0:
            health.success_rate = counts["success"] / total_requests
        else:
            health.success_rate = 1.0

        # Update average response time
        health.avg_response_time = self.response_times[provider_name].get_average()

        # Update error count
        health.error_count_last_hour = self.error_trackers[provider_name].get_count()

        # Calculate health score (0-100)
        health.health_score = self._calculate_health_score(provider_name)

        # Determine health status
        if health.health_score >= 80:
            health.status = HealthStatus.HEALTHY
        elif health.health_score >= 50:
            health.status = HealthStatus.DEGRADED
        else:
            health.status = HealthStatus.UNHEALTHY

    def _calculate_health_score(self, provider_name: str) -> int:
        """Calculate health score for a provider.

        Args:
            provider_name: Name of the provider

        Returns:
            Health score (0-100)
        """
        health = self.health[provider_name]

        # Base score from success rate (70% weight)
        success_score = int(health.success_rate * 70)

        # Response time score (20% weight)
        # Assume 1000ms is baseline, scale accordingly
        avg_time = health.avg_response_time
        if avg_time == 0:
            response_score = 20
        else:
            response_score = int(min(1.0, 1000 / avg_time) * 20)

        # Recent errors score (10% weight)
        error_score = max(0, 10 - health.error_count_last_hour)

        total_score = success_score + response_score + error_score

        # Penalize consecutive failures
        if health.consecutive_failures > 0:
            penalty = min(50, health.consecutive_failures * 10)
            total_score = max(0, total_score - penalty)

        return min(100, total_score)
