"""User notifications for failover events."""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


class NotificationType(Enum):
    """Types of notifications."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


@dataclass
class Notification:
    """A notification message."""

    type: NotificationType
    message: str
    title: Optional[str] = None
    timestamp: float = field(default_factory=time.time)


class NotificationManager:
    """Manage and display user notifications."""

    def __init__(
        self,
        enabled: bool = True,
        throttle_seconds: int = 300,
        verbose: bool = False,
    ):
        """Initialize notification manager.

        Args:
            enabled: Whether notifications are enabled
            throttle_seconds: Seconds to wait before repeating same notification
            verbose: Whether to show verbose notifications
        """
        self.enabled = enabled
        self.throttle_seconds = throttle_seconds
        self.verbose = verbose

        # Track last notification time per message
        self._last_notification: Dict[str, float] = {}

    def notify(
        self,
        message: str,
        notification_type: NotificationType = NotificationType.INFO,
        title: Optional[str] = None,
        force: bool = False,
    ) -> None:
        """Send a notification to the user.

        Args:
            message: Notification message
            notification_type: Type of notification
            title: Optional title for notification
            force: Force notification even if throttled
        """
        if not self.enabled:
            return

        # Check throttling
        if not force and not self._should_notify(message):
            return

        # Record notification time
        self._last_notification[message] = time.time()

        # Display notification
        self._display_notification(message, notification_type, title)

    def provider_switched(
        self, from_provider: str, to_provider: str, reason: str
    ) -> None:
        """Notify that provider was switched.

        Args:
            from_provider: Previous provider
            to_provider: New provider
            reason: Reason for switch
        """
        message = f"Switched from {from_provider} to {to_provider}"
        details = f"Reason: {reason}"

        self.notify(
            f"{message}\n{details}",
            NotificationType.INFO,
            title="Provider Switched",
        )

    def provider_unhealthy(self, provider: str, health_score: int) -> None:
        """Notify that provider is unhealthy.

        Args:
            provider: Provider name
            health_score: Current health score (0-100)
        """
        message = f"Provider {provider} is unhealthy (health score: {health_score}/100)"

        self.notify(
            message,
            NotificationType.WARNING,
            title="Provider Health Warning",
        )

    def all_providers_failed(self, providers: list[str]) -> None:
        """Notify that all providers failed.

        Args:
            providers: List of provider names that failed
        """
        message = f"All providers failed: {', '.join(providers)}"
        details = "Please check provider configurations and network connectivity"

        self.notify(
            f"{message}\n{details}",
            NotificationType.ERROR,
            title="All Providers Failed",
            force=True,  # Always show critical errors
        )

    def quota_approaching(
        self,
        provider: str,
        quota_type: str,
        current: float,
        limit: float,
        percentage: float,
    ) -> None:
        """Notify that quota is approaching limit.

        Args:
            provider: Provider name
            quota_type: Type of quota (requests, tokens, cost)
            current: Current usage
            limit: Quota limit
            percentage: Percentage used
        """
        message = (
            f"Provider {provider} {quota_type} quota at {percentage:.0f}% "
            f"({current}/{limit})"
        )

        self.notify(
            message,
            NotificationType.WARNING,
            title="Quota Warning",
        )

    def quota_exceeded(self, provider: str, quota_type: str) -> None:
        """Notify that quota has been exceeded.

        Args:
            provider: Provider name
            quota_type: Type of quota exceeded
        """
        message = f"Provider {provider} {quota_type} quota exceeded"
        details = "Requests will be routed to alternative providers"

        self.notify(
            f"{message}\n{details}",
            NotificationType.WARNING,
            title="Quota Exceeded",
        )

    def cost_limit_warning(self, current_cost: float, limit: float) -> None:
        """Notify about approaching cost limit.

        Args:
            current_cost: Current total cost
            limit: Cost limit
        """
        percentage = (current_cost / limit) * 100
        message = (
            f"Cost limit at {percentage:.0f}% (${current_cost:.2f}/${limit:.2f})"
        )

        self.notify(
            message,
            NotificationType.WARNING,
            title="Cost Limit Warning",
        )

    def cost_limit_reached(self, limit: float) -> None:
        """Notify that cost limit has been reached.

        Args:
            limit: Cost limit that was reached
        """
        message = f"Cost limit of ${limit:.2f} reached"
        details = "No more requests will be processed until limit is increased or reset"

        self.notify(
            f"{message}\n{details}",
            NotificationType.ERROR,
            title="Cost Limit Reached",
            force=True,
        )

    def expensive_provider_used(
        self, provider: str, cost: float, reason: str
    ) -> None:
        """Notify that expensive provider was used.

        Args:
            provider: Provider name
            cost: Cost of request
            reason: Reason for using expensive provider
        """
        if not self.verbose:
            return

        message = f"Using {provider} (${cost:.4f})"
        details = f"Reason: {reason}"

        self.notify(
            f"{message}\n{details}",
            NotificationType.INFO,
            title="Provider Selection",
        )

    def retry_attempt(
        self, provider: str, attempt: int, max_attempts: int, wait_time: float
    ) -> None:
        """Notify about retry attempt.

        Args:
            provider: Provider name
            attempt: Current attempt number
            max_attempts: Maximum attempts
            wait_time: Wait time before retry (seconds)
        """
        if not self.verbose:
            return

        message = (
            f"Retrying {provider} (attempt {attempt}/{max_attempts}) "
            f"in {wait_time:.1f}s"
        )

        self.notify(
            message,
            NotificationType.INFO,
            title="Retry",
        )

    def circuit_breaker_opened(self, provider: str) -> None:
        """Notify that circuit breaker opened.

        Args:
            provider: Provider name
        """
        message = f"Circuit breaker opened for {provider}"
        details = "Provider temporarily disabled due to repeated failures"

        self.notify(
            f"{message}\n{details}",
            NotificationType.WARNING,
            title="Circuit Breaker",
        )

    def circuit_breaker_closed(self, provider: str) -> None:
        """Notify that circuit breaker closed.

        Args:
            provider: Provider name
        """
        if not self.verbose:
            return

        message = f"Circuit breaker closed for {provider}"
        details = "Provider recovered and is now available"

        self.notify(
            f"{message}\n{details}",
            NotificationType.SUCCESS,
            title="Circuit Breaker",
        )

    def _should_notify(self, message: str) -> bool:
        """Check if notification should be sent based on throttling.

        Args:
            message: Notification message

        Returns:
            True if should notify, False if throttled
        """
        if message not in self._last_notification:
            return True

        elapsed = time.time() - self._last_notification[message]
        return elapsed >= self.throttle_seconds

    def _display_notification(
        self,
        message: str,
        notification_type: NotificationType,
        title: Optional[str] = None,
    ) -> None:
        """Display notification to console.

        Args:
            message: Notification message
            notification_type: Type of notification
            title: Optional title
        """
        # Color scheme based on type
        colors = {
            NotificationType.INFO: "cyan",
            NotificationType.WARNING: "yellow",
            NotificationType.ERROR: "red",
            NotificationType.SUCCESS: "green",
        }

        # Icon based on type
        icons = {
            NotificationType.INFO: "ℹ",
            NotificationType.WARNING: "⚠",
            NotificationType.ERROR: "✗",
            NotificationType.SUCCESS: "✓",
        }

        color = colors.get(notification_type, "white")
        icon = icons.get(notification_type, "•")

        # Create styled text
        text = Text()
        text.append(f"{icon} ", style=f"bold {color}")
        text.append(message, style=color)

        # Display with panel if title provided
        if title:
            panel = Panel(
                text,
                title=title,
                border_style=color,
                padding=(0, 1),
            )
            console.print(panel)
        else:
            console.print(text)


# Global notification manager instance
_notification_manager: Optional[NotificationManager] = None


def get_notification_manager() -> NotificationManager:
    """Get global notification manager instance.

    Returns:
        NotificationManager instance
    """
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager()
    return _notification_manager


def set_notification_manager(manager: NotificationManager) -> None:
    """Set global notification manager instance.

    Args:
        manager: NotificationManager to use globally
    """
    global _notification_manager
    _notification_manager = manager
