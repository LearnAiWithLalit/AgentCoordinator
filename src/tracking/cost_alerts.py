"""Cost alert system for budget management."""

from enum import Enum
from dataclasses import dataclass
from typing import Optional, Callable, List
from datetime import datetime


class AlertLevel(Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Cost alert."""

    level: AlertLevel
    message: str
    timestamp: datetime
    cost: float
    limit: float
    percentage: float


class CostAlerts:
    """Alert system for cost management."""

    def __init__(
        self,
        daily_limit: Optional[float] = None,
        monthly_limit: Optional[float] = None,
        warn_at_percent: float = 80.0,
        hard_stop: bool = False,
        fallback_mode: str = "local_only",
    ):
        """Initialize cost alerts.

        Args:
            daily_limit: Daily cost limit in USD
            monthly_limit: Monthly cost limit in USD
            warn_at_percent: Percentage at which to warn (0-100)
            hard_stop: Whether to hard stop at limit
            fallback_mode: Mode to switch to when limit hit
        """
        self.daily_limit = daily_limit
        self.monthly_limit = monthly_limit
        self.warn_at_percent = warn_at_percent
        self.hard_stop = hard_stop
        self.fallback_mode = fallback_mode

        # Alert history
        self._alerts: List[Alert] = []

        # Alert callbacks
        self._callbacks: List[Callable[[Alert], None]] = []

        # State tracking
        self._daily_warned = False
        self._monthly_warned = False
        self._daily_stopped = False
        self._monthly_stopped = False

    def add_callback(self, callback: Callable[[Alert], None]) -> None:
        """Add alert callback.

        Args:
            callback: Function to call when alert is triggered
        """
        self._callbacks.append(callback)

    def check_daily_limit(self, current_cost: float) -> Optional[Alert]:
        """Check daily cost limit.

        Args:
            current_cost: Current daily cost

        Returns:
            Alert if triggered, None otherwise
        """
        if self.daily_limit is None:
            return None

        percentage = (current_cost / self.daily_limit) * 100

        # Check hard stop
        if percentage >= 100.0 and not self._daily_stopped:
            alert = Alert(
                level=AlertLevel.CRITICAL,
                message=f"Daily cost limit exceeded: ${current_cost:.2f} / ${self.daily_limit:.2f}",
                timestamp=datetime.now(),
                cost=current_cost,
                limit=self.daily_limit,
                percentage=percentage,
            )
            self._daily_stopped = True
            self._trigger_alert(alert)
            return alert

        # Check warning threshold
        if percentage >= self.warn_at_percent and not self._daily_warned:
            alert = Alert(
                level=AlertLevel.WARNING,
                message=f"Daily cost approaching limit: ${current_cost:.2f} / ${self.daily_limit:.2f} ({percentage:.1f}%)",
                timestamp=datetime.now(),
                cost=current_cost,
                limit=self.daily_limit,
                percentage=percentage,
            )
            self._daily_warned = True
            self._trigger_alert(alert)
            return alert

        return None

    def check_monthly_limit(self, current_cost: float) -> Optional[Alert]:
        """Check monthly cost limit.

        Args:
            current_cost: Current monthly cost

        Returns:
            Alert if triggered, None otherwise
        """
        if self.monthly_limit is None:
            return None

        percentage = (current_cost / self.monthly_limit) * 100

        # Check hard stop
        if percentage >= 100.0 and not self._monthly_stopped:
            alert = Alert(
                level=AlertLevel.CRITICAL,
                message=f"Monthly cost limit exceeded: ${current_cost:.2f} / ${self.monthly_limit:.2f}",
                timestamp=datetime.now(),
                cost=current_cost,
                limit=self.monthly_limit,
                percentage=percentage,
            )
            self._monthly_stopped = True
            self._trigger_alert(alert)
            return alert

        # Check warning threshold
        if percentage >= self.warn_at_percent and not self._monthly_warned:
            alert = Alert(
                level=AlertLevel.WARNING,
                message=f"Monthly cost approaching limit: ${current_cost:.2f} / ${self.monthly_limit:.2f} ({percentage:.1f}%)",
                timestamp=datetime.now(),
                cost=current_cost,
                limit=self.monthly_limit,
                percentage=percentage,
            )
            self._monthly_warned = True
            self._trigger_alert(alert)
            return alert

        return None

    def check_spike(
        self,
        current_cost: float,
        previous_avg: float,
        threshold_multiplier: float = 2.0,
    ) -> Optional[Alert]:
        """Check for unusual cost spike.

        Args:
            current_cost: Current request/period cost
            previous_avg: Previous average cost
            threshold_multiplier: Spike threshold (e.g., 2.0 = 2x average)

        Returns:
            Alert if triggered, None otherwise
        """
        if previous_avg <= 0:
            return None

        if current_cost >= previous_avg * threshold_multiplier:
            alert = Alert(
                level=AlertLevel.WARNING,
                message=f"Unusual cost spike detected: ${current_cost:.2f} (avg: ${previous_avg:.2f})",
                timestamp=datetime.now(),
                cost=current_cost,
                limit=previous_avg * threshold_multiplier,
                percentage=(current_cost / previous_avg) * 100,
            )
            self._trigger_alert(alert)
            return alert

        return None

    def should_stop(self) -> bool:
        """Check if requests should be stopped due to limits.

        Returns:
            True if hard stop is enabled and limit exceeded
        """
        if not self.hard_stop:
            return False

        return self._daily_stopped or self._monthly_stopped

    def should_fallback(self) -> bool:
        """Check if should switch to fallback mode.

        Returns:
            True if should fallback
        """
        return self._daily_warned or self._monthly_warned

    def get_suggested_mode(self) -> str:
        """Get suggested routing mode based on alerts.

        Returns:
            Routing mode string
        """
        if self.should_stop():
            return "local_only"

        if self.should_fallback():
            return self.fallback_mode

        return "auto"

    def reset_daily(self) -> None:
        """Reset daily tracking (call at midnight)."""
        self._daily_warned = False
        self._daily_stopped = False

    def reset_monthly(self) -> None:
        """Reset monthly tracking (call at month start)."""
        self._monthly_warned = False
        self._monthly_stopped = False

    def get_alerts(
        self,
        level: Optional[AlertLevel] = None,
        limit: Optional[int] = None,
    ) -> List[Alert]:
        """Get alert history.

        Args:
            level: Optional level filter
            limit: Optional max number of alerts to return

        Returns:
            List of alerts
        """
        alerts = self._alerts

        if level:
            alerts = [a for a in alerts if a.level == level]

        if limit:
            alerts = alerts[-limit:]

        return alerts

    def _trigger_alert(self, alert: Alert) -> None:
        """Trigger an alert.

        Args:
            alert: Alert to trigger
        """
        self._alerts.append(alert)

        for callback in self._callbacks:
            try:
                callback(alert)
            except Exception as e:
                print(f"Error in alert callback: {e}")
