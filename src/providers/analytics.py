"""Failover analytics and metrics tracking."""

import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from .base import ProviderErrorType


@dataclass
class FailoverEvent:
    """A failover event record."""

    timestamp: float
    from_provider: str
    to_provider: str
    reason: str
    error_type: Optional[str] = None
    success: bool = False


@dataclass
class ProviderMetrics:
    """Metrics for a provider."""

    provider: str
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    avg_response_time: float = 0.0
    failover_count: int = 0
    circuit_breaker_trips: int = 0


@dataclass
class FailoverReport:
    """Summary report of failover activity."""

    period_start: datetime
    period_end: datetime
    total_failovers: int
    failover_events: List[FailoverEvent]
    provider_metrics: Dict[str, ProviderMetrics]
    most_reliable_provider: Optional[str] = None
    most_used_provider: Optional[str] = None
    total_cost_impact: float = 0.0
    recommendations: List[str] = field(default_factory=list)


class FailoverAnalytics:
    """Track and analyze failover events and metrics."""

    def __init__(self, storage_path: Optional[str] = None):
        """Initialize failover analytics.

        Args:
            storage_path: Path to store analytics data
        """
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = Path.home() / ".aider" / "failover_analytics.json"

        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Event tracking
        self.failover_events: List[FailoverEvent] = []
        self.provider_metrics: Dict[str, ProviderMetrics] = {}

        # Load saved data
        self._load_data()

    def record_failover(
        self,
        from_provider: str,
        to_provider: str,
        reason: str,
        error_type: Optional[ProviderErrorType] = None,
        success: bool = False,
    ) -> None:
        """Record a failover event.

        Args:
            from_provider: Provider that failed
            to_provider: Provider switched to
            reason: Reason for failover
            error_type: Type of error that caused failover
            success: Whether failover was successful
        """
        event = FailoverEvent(
            timestamp=time.time(),
            from_provider=from_provider,
            to_provider=to_provider,
            reason=reason,
            error_type=error_type.value if error_type else None,
            success=success,
        )

        self.failover_events.append(event)

        # Update metrics
        if from_provider in self.provider_metrics:
            self.provider_metrics[from_provider].failover_count += 1

        self._save_data()

    def record_request(
        self,
        provider: str,
        success: bool,
        tokens: int = 0,
        cost: float = 0.0,
        response_time: float = 0.0,
    ) -> None:
        """Record a request to a provider.

        Args:
            provider: Provider name
            success: Whether request succeeded
            tokens: Tokens used
            cost: Cost incurred
            response_time: Response time in milliseconds
        """
        if provider not in self.provider_metrics:
            self.provider_metrics[provider] = ProviderMetrics(provider=provider)

        metrics = self.provider_metrics[provider]
        metrics.total_requests += 1

        if success:
            metrics.successful_requests += 1
        else:
            metrics.failed_requests += 1

        metrics.total_tokens += tokens
        metrics.total_cost += cost

        # Update average response time
        if metrics.total_requests > 1:
            metrics.avg_response_time = (
                metrics.avg_response_time * (metrics.total_requests - 1)
                + response_time
            ) / metrics.total_requests
        else:
            metrics.avg_response_time = response_time

        self._save_data()

    def record_circuit_breaker_trip(self, provider: str) -> None:
        """Record a circuit breaker trip.

        Args:
            provider: Provider name
        """
        if provider not in self.provider_metrics:
            self.provider_metrics[provider] = ProviderMetrics(provider=provider)

        self.provider_metrics[provider].circuit_breaker_trips += 1
        self._save_data()

    def get_daily_summary(self) -> FailoverReport:
        """Get summary report for the last 24 hours.

        Returns:
            FailoverReport for the last day
        """
        cutoff = time.time() - 86400  # 24 hours ago
        return self._generate_report(cutoff)

    def get_weekly_summary(self) -> FailoverReport:
        """Get summary report for the last 7 days.

        Returns:
            FailoverReport for the last week
        """
        cutoff = time.time() - 604800  # 7 days ago
        return self._generate_report(cutoff)

    def get_metrics(self, provider: str) -> Optional[ProviderMetrics]:
        """Get metrics for a specific provider.

        Args:
            provider: Provider name

        Returns:
            ProviderMetrics or None if not found
        """
        return self.provider_metrics.get(provider)

    def get_all_metrics(self) -> Dict[str, ProviderMetrics]:
        """Get metrics for all providers.

        Returns:
            Dictionary mapping provider name to metrics
        """
        return self.provider_metrics.copy()

    def get_failover_frequency(self, provider: str, hours: int = 24) -> float:
        """Get failover frequency for a provider.

        Args:
            provider: Provider name
            hours: Time window in hours

        Returns:
            Failovers per hour
        """
        cutoff = time.time() - (hours * 3600)
        recent_failovers = [
            e for e in self.failover_events
            if e.from_provider == provider and e.timestamp >= cutoff
        ]

        if not recent_failovers:
            return 0.0

        return len(recent_failovers) / hours

    def get_success_rate(self, provider: str) -> float:
        """Get success rate for a provider.

        Args:
            provider: Provider name

        Returns:
            Success rate (0.0-1.0)
        """
        metrics = self.provider_metrics.get(provider)
        if not metrics or metrics.total_requests == 0:
            return 0.0

        return metrics.successful_requests / metrics.total_requests

    def get_cost_impact(self, hours: int = 24) -> float:
        """Calculate cost impact of failovers.

        Args:
            hours: Time window in hours

        Returns:
            Additional cost incurred due to failovers
        """
        # This is a simplified calculation
        # In practice, you'd compare actual costs with expected costs
        cutoff = time.time() - (hours * 3600)
        recent_events = [
            e for e in self.failover_events if e.timestamp >= cutoff
        ]

        # Estimate additional cost per failover (simplified)
        cost_per_failover = 0.001  # $0.001 per failover overhead
        return len(recent_events) * cost_per_failover

    def clear_old_data(self, days: int = 30) -> None:
        """Clear data older than specified days.

        Args:
            days: Number of days to keep
        """
        cutoff = time.time() - (days * 86400)

        # Keep only recent events
        self.failover_events = [
            e for e in self.failover_events if e.timestamp >= cutoff
        ]

        self._save_data()

    def _generate_report(self, cutoff_time: float) -> FailoverReport:
        """Generate a failover report for time period.

        Args:
            cutoff_time: Unix timestamp for start of period

        Returns:
            FailoverReport for the period
        """
        # Filter events in period
        period_events = [
            e for e in self.failover_events if e.timestamp >= cutoff_time
        ]

        # Find most reliable provider
        most_reliable = None
        highest_success_rate = 0.0
        for provider, metrics in self.provider_metrics.items():
            if metrics.total_requests > 0:
                success_rate = metrics.successful_requests / metrics.total_requests
                if success_rate > highest_success_rate:
                    highest_success_rate = success_rate
                    most_reliable = provider

        # Find most used provider
        most_used = None
        max_requests = 0
        for provider, metrics in self.provider_metrics.items():
            if metrics.total_requests > max_requests:
                max_requests = metrics.total_requests
                most_used = provider

        # Generate recommendations
        recommendations = self._generate_recommendations()

        return FailoverReport(
            period_start=datetime.fromtimestamp(cutoff_time),
            period_end=datetime.now(),
            total_failovers=len(period_events),
            failover_events=period_events,
            provider_metrics=self.provider_metrics.copy(),
            most_reliable_provider=most_reliable,
            most_used_provider=most_used,
            total_cost_impact=self.get_cost_impact(
                hours=int((time.time() - cutoff_time) / 3600)
            ),
            recommendations=recommendations,
        )

    def _generate_recommendations(self) -> List[str]:
        """Generate configuration recommendations based on analytics.

        Returns:
            List of recommendation strings
        """
        recommendations = []

        for provider, metrics in self.provider_metrics.items():
            if metrics.total_requests == 0:
                continue

            success_rate = metrics.successful_requests / metrics.total_requests

            # Low success rate
            if success_rate < 0.5:
                recommendations.append(
                    f"Provider {provider} has low success rate ({success_rate:.1%}). "
                    "Consider reviewing configuration or disabling."
                )

            # High failover rate
            if metrics.failover_count > 10:
                recommendations.append(
                    f"Provider {provider} has high failover count ({metrics.failover_count}). "
                    "Consider adjusting circuit breaker thresholds."
                )

            # Frequent circuit breaker trips
            if metrics.circuit_breaker_trips > 5:
                recommendations.append(
                    f"Provider {provider} circuit breaker tripped {metrics.circuit_breaker_trips} times. "
                    "Check provider health and configuration."
                )

        return recommendations

    def _save_data(self) -> None:
        """Save analytics data to disk."""
        data = {
            "failover_events": [asdict(e) for e in self.failover_events],
            "provider_metrics": {
                name: asdict(metrics)
                for name, metrics in self.provider_metrics.items()
            },
        }

        try:
            with open(self.storage_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to save analytics data: {e}")

    def _load_data(self) -> None:
        """Load analytics data from disk."""
        if not self.storage_path.exists():
            return

        try:
            with open(self.storage_path, "r") as f:
                data = json.load(f)

            # Load events
            if "failover_events" in data:
                self.failover_events = [
                    FailoverEvent(**event) for event in data["failover_events"]
                ]

            # Load metrics
            if "provider_metrics" in data:
                self.provider_metrics = {
                    name: ProviderMetrics(**metrics)
                    for name, metrics in data["provider_metrics"].items()
                }

        except Exception as e:
            print(f"Failed to load analytics data: {e}")
