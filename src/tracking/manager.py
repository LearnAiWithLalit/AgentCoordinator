"""Token tracking manager — high-level wrapper for usage tracking, cost optimization, and storage."""

import asyncio
from datetime import date
from typing import Any, Dict, List

from ..config.manager import ConfigManager
from .usage_tracker import UsageTracker
from .optimizer import CostOptimizer
from .storage import UsageStorage


_FALLBACK_STATS: Dict[str, Any] = {
    "total_cost": 0.0,
    "total_tokens": 0,
    "total_requests": 0,
}


def _run_async(coro):
    """Run a coroutine; returns ``None`` if an event loop is already active."""
    try:
        return asyncio.run(coro)
    except RuntimeError:
        return None


class TokenTrackingManager:
    """High-level manager for token usage tracking, cost alerts, and optimization.

    Provides a unified interface for the CLI layer, wrapping UsageTracker,
    CostOptimizer, and UsageStorage with configuration integration.
    """

    def __init__(self, config: ConfigManager) -> None:
        """Initialize token tracking manager.

        Args:
            config: Application configuration manager
        """
        self.config = config
        self.storage = UsageStorage()
        self.tracker = UsageTracker(storage=self.storage)
        self.optimizer = CostOptimizer()

    # ------------------------------------------------------------------
    # Session stats
    # ------------------------------------------------------------------

    def get_session_stats(self) -> Dict[str, Any]:
        """Return current session statistics, normalising keys for CLI consumers.

        The returned dict includes both the original ``UsageTracker`` keys and
        the keys expected by ``commands.py`` / ``status_dashboard.py``.
        """
        raw = self.tracker.get_session_stats()
        return {
            **raw,
            "total_input_tokens": raw.get("total_tokens", 0),
            "total_output_tokens": 0,
            "request_count": raw.get("total_requests", 0),
            "message_count": raw.get("total_requests", 0),
            "duration": f"{raw.get('duration_seconds', 0):.0f}s",
        }

    def get_daily_stats(self) -> Dict[str, Any]:
        """Return today's cost and usage summary."""
        summary = _run_async(
            self.storage.get_date_range_summary(date.today(), date.today())
        )
        return summary if summary else dict(_FALLBACK_STATS)

    def get_monthly_stats(self) -> Dict[str, Any]:
        """Return current month's cost and usage summary."""
        today = date.today()
        start = today.replace(day=1)
        summary = _run_async(self.storage.get_date_range_summary(start, today))
        return summary if summary else dict(_FALLBACK_STATS)

    def get_provider_breakdown(self) -> Dict[str, Dict[str, Any]]:
        """Return per-provider usage breakdown for the session."""
        raw = self.tracker.get_provider_stats()
        breakdown: Dict[str, Dict[str, Any]] = {}
        for provider, stats in raw.items():
            breakdown[provider] = {
                "requests": stats["request_count"],
                "total_tokens": stats["total_tokens"],
                "cost": stats["total_cost"],
            }
        return breakdown

    # ------------------------------------------------------------------
    # Optimization
    # ------------------------------------------------------------------

    def get_optimization_suggestions(self) -> List[str]:
        """Return human-readable cost optimisation suggestions."""
        provider_stats = self.tracker.get_provider_stats()
        suggestions = self.optimizer.analyze_usage_patterns(provider_stats)
        return [
            f"[{s.priority}] {s.title}: {s.description} "
            f"(savings ~${s.potential_savings:.2f})"
            for s in suggestions
        ]
