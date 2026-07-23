"""Quota management and enforcement for providers."""

import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional


@dataclass
class QuotaLimits:
    """Quota limits for a provider."""

    requests_per_day: Optional[int] = None
    tokens_per_day: Optional[int] = None
    cost_per_day: Optional[float] = None
    requests_per_month: Optional[int] = None
    tokens_per_month: Optional[int] = None
    cost_per_month: Optional[float] = None


@dataclass
class QuotaUsage:
    """Current quota usage."""

    requests_today: int = 0
    tokens_today: int = 0
    cost_today: float = 0.0
    requests_this_month: int = 0
    tokens_this_month: int = 0
    cost_this_month: float = 0.0
    last_reset_daily: float = field(default_factory=time.time)
    last_reset_monthly: float = field(default_factory=time.time)


@dataclass
class QuotaStatus:
    """Quota status for a provider."""

    provider: str
    usage: QuotaUsage
    limits: QuotaLimits
    daily_remaining_requests: Optional[int] = None
    daily_remaining_tokens: Optional[int] = None
    daily_remaining_cost: Optional[float] = None
    monthly_remaining_requests: Optional[int] = None
    monthly_remaining_tokens: Optional[int] = None
    monthly_remaining_cost: Optional[float] = None
    is_quota_exceeded: bool = False
    warnings: list[str] = field(default_factory=list)


class QuotaManager:
    """Manage and enforce quotas for providers."""

    def __init__(self, storage_path: Optional[str] = None):
        """Initialize quota manager.

        Args:
            storage_path: Path to store quota data
        """
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = Path.home() / ".aider" / "quota_data.json"

        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Provider quotas
        self.limits: Dict[str, QuotaLimits] = {}
        self.usage: Dict[str, QuotaUsage] = {}

        # Load saved data
        self._load_data()

    def set_limits(self, provider: str, limits: QuotaLimits) -> None:
        """Set quota limits for a provider.

        Args:
            provider: Provider name
            limits: Quota limits
        """
        self.limits[provider] = limits
        if provider not in self.usage:
            self.usage[provider] = QuotaUsage()
        self._save_data()

    def check_quota(self, provider: str, tokens: int = 0, cost: float = 0.0) -> bool:
        """Check if request would exceed quota.

        Args:
            provider: Provider name
            tokens: Tokens that would be used
            cost: Cost that would be incurred

        Returns:
            True if quota allows request, False otherwise
        """
        if provider not in self.limits:
            return True  # No limits set

        self._check_and_reset(provider)

        usage = self.usage[provider]
        limits = self.limits[provider]

        # Check daily limits
        if limits.requests_per_day is not None:
            if usage.requests_today >= limits.requests_per_day:
                return False

        if limits.tokens_per_day is not None:
            if usage.tokens_today + tokens > limits.tokens_per_day:
                return False

        if limits.cost_per_day is not None:
            if usage.cost_today + cost > limits.cost_per_day:
                return False

        # Check monthly limits
        if limits.requests_per_month is not None:
            if usage.requests_this_month >= limits.requests_per_month:
                return False

        if limits.tokens_per_month is not None:
            if usage.tokens_this_month + tokens > limits.tokens_per_month:
                return False

        if limits.cost_per_month is not None:
            if usage.cost_this_month + cost > limits.cost_per_month:
                return False

        return True

    def record_usage(
        self, provider: str, tokens: int = 0, cost: float = 0.0
    ) -> None:
        """Record quota usage for a request.

        Args:
            provider: Provider name
            tokens: Tokens used
            cost: Cost incurred
        """
        if provider not in self.usage:
            self.usage[provider] = QuotaUsage()

        self._check_and_reset(provider)

        usage = self.usage[provider]
        usage.requests_today += 1
        usage.tokens_today += tokens
        usage.cost_today += cost
        usage.requests_this_month += 1
        usage.tokens_this_month += tokens
        usage.cost_this_month += cost

        self._save_data()

    def get_status(self, provider: str) -> QuotaStatus:
        """Get quota status for a provider.

        Args:
            provider: Provider name

        Returns:
            QuotaStatus with current usage and limits
        """
        if provider not in self.usage:
            self.usage[provider] = QuotaUsage()

        self._check_and_reset(provider)

        usage = self.usage[provider]
        limits = self.limits.get(provider, QuotaLimits())

        status = QuotaStatus(
            provider=provider,
            usage=usage,
            limits=limits,
        )

        # Calculate remaining quotas
        if limits.requests_per_day is not None:
            status.daily_remaining_requests = max(
                0, limits.requests_per_day - usage.requests_today
            )

        if limits.tokens_per_day is not None:
            status.daily_remaining_tokens = max(
                0, limits.tokens_per_day - usage.tokens_today
            )

        if limits.cost_per_day is not None:
            status.daily_remaining_cost = max(
                0, limits.cost_per_day - usage.cost_today
            )

        if limits.requests_per_month is not None:
            status.monthly_remaining_requests = max(
                0, limits.requests_per_month - usage.requests_this_month
            )

        if limits.tokens_per_month is not None:
            status.monthly_remaining_tokens = max(
                0, limits.tokens_per_month - usage.tokens_this_month
            )

        if limits.cost_per_month is not None:
            status.monthly_remaining_cost = max(
                0, limits.cost_per_month - usage.cost_this_month
            )

        # Check for quota exceeded
        status.is_quota_exceeded = not self.check_quota(provider)

        # Generate warnings
        status.warnings = self._generate_warnings(provider, usage, limits)

        return status

    def get_all_status(self) -> Dict[str, QuotaStatus]:
        """Get quota status for all providers.

        Returns:
            Dictionary mapping provider name to status
        """
        return {
            provider: self.get_status(provider)
            for provider in set(list(self.usage.keys()) + list(self.limits.keys()))
        }

    def reset_daily(self, provider: str) -> None:
        """Manually reset daily quota for a provider.

        Args:
            provider: Provider name
        """
        if provider in self.usage:
            usage = self.usage[provider]
            usage.requests_today = 0
            usage.tokens_today = 0
            usage.cost_today = 0.0
            usage.last_reset_daily = time.time()
            self._save_data()

    def reset_monthly(self, provider: str) -> None:
        """Manually reset monthly quota for a provider.

        Args:
            provider: Provider name
        """
        if provider in self.usage:
            usage = self.usage[provider]
            usage.requests_this_month = 0
            usage.tokens_this_month = 0
            usage.cost_this_month = 0.0
            usage.last_reset_monthly = time.time()
            self._save_data()

    def _check_and_reset(self, provider: str) -> None:
        """Check if quota should be reset and reset if needed.

        Args:
            provider: Provider name
        """
        if provider not in self.usage:
            return

        usage = self.usage[provider]
        now = time.time()

        # Check daily reset (24 hours)
        if now - usage.last_reset_daily >= 86400:  # 24 hours
            usage.requests_today = 0
            usage.tokens_today = 0
            usage.cost_today = 0.0
            usage.last_reset_daily = now

        # Check monthly reset (30 days)
        if now - usage.last_reset_monthly >= 2592000:  # 30 days
            usage.requests_this_month = 0
            usage.tokens_this_month = 0
            usage.cost_this_month = 0.0
            usage.last_reset_monthly = now

    def _generate_warnings(
        self, provider: str, usage: QuotaUsage, limits: QuotaLimits
    ) -> list[str]:
        """Generate warning messages for quota status.

        Args:
            provider: Provider name
            usage: Current usage
            limits: Quota limits

        Returns:
            List of warning messages
        """
        warnings = []
        threshold = 0.8  # Warn at 80%

        # Daily warnings
        if limits.requests_per_day is not None:
            if usage.requests_today >= limits.requests_per_day * threshold:
                pct = (usage.requests_today / limits.requests_per_day) * 100
                warnings.append(
                    f"Daily request quota at {pct:.0f}% "
                    f"({usage.requests_today}/{limits.requests_per_day})"
                )

        if limits.tokens_per_day is not None:
            if usage.tokens_today >= limits.tokens_per_day * threshold:
                pct = (usage.tokens_today / limits.tokens_per_day) * 100
                warnings.append(
                    f"Daily token quota at {pct:.0f}% "
                    f"({usage.tokens_today}/{limits.tokens_per_day})"
                )

        if limits.cost_per_day is not None:
            if usage.cost_today >= limits.cost_per_day * threshold:
                pct = (usage.cost_today / limits.cost_per_day) * 100
                warnings.append(
                    f"Daily cost quota at {pct:.0f}% "
                    f"(${usage.cost_today:.2f}/${limits.cost_per_day:.2f})"
                )

        # Monthly warnings
        if limits.requests_per_month is not None:
            if usage.requests_this_month >= limits.requests_per_month * threshold:
                pct = (usage.requests_this_month / limits.requests_per_month) * 100
                warnings.append(
                    f"Monthly request quota at {pct:.0f}% "
                    f"({usage.requests_this_month}/{limits.requests_per_month})"
                )

        if limits.tokens_per_month is not None:
            if usage.tokens_this_month >= limits.tokens_per_month * threshold:
                pct = (usage.tokens_this_month / limits.tokens_per_month) * 100
                warnings.append(
                    f"Monthly token quota at {pct:.0f}% "
                    f"({usage.tokens_this_month}/{limits.tokens_per_month})"
                )

        if limits.cost_per_month is not None:
            if usage.cost_this_month >= limits.cost_per_month * threshold:
                pct = (usage.cost_this_month / limits.cost_per_month) * 100
                warnings.append(
                    f"Monthly cost quota at {pct:.0f}% "
                    f"(${usage.cost_this_month:.2f}/${limits.cost_per_month:.2f})"
                )

        return warnings

    def _save_data(self) -> None:
        """Save quota data to disk."""
        data = {
            "limits": {
                provider: asdict(limits) for provider, limits in self.limits.items()
            },
            "usage": {
                provider: asdict(usage) for provider, usage in self.usage.items()
            },
        }

        try:
            with open(self.storage_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to save quota data: {e}")

    def _load_data(self) -> None:
        """Load quota data from disk."""
        if not self.storage_path.exists():
            return

        try:
            with open(self.storage_path, "r") as f:
                data = json.load(f)

            # Load limits
            if "limits" in data:
                self.limits = {
                    provider: QuotaLimits(**limits)
                    for provider, limits in data["limits"].items()
                }

            # Load usage
            if "usage" in data:
                self.usage = {
                    provider: QuotaUsage(**usage)
                    for provider, usage in data["usage"].items()
                }

        except Exception as e:
            print(f"Failed to load quota data: {e}")
