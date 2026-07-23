"""Usage tracking system for comprehensive monitoring."""

import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
import uuid

from .pricing import PricingDatabase, get_pricing
from .storage import UsageStorage, UsageLog


@dataclass
class RequestMetrics:
    """Metrics for a single request."""

    provider: str
    agent: str
    model: str
    input_tokens: int
    output_tokens: int
    cost: float
    response_time: float  # seconds
    success: bool
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ProviderStats:
    """Statistics for a provider."""

    total_tokens: int = 0
    total_cost: float = 0.0
    request_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    total_response_time: float = 0.0

    @property
    def avg_tokens_per_request(self) -> float:
        """Average tokens per request."""
        return self.total_tokens / self.request_count if self.request_count > 0 else 0.0

    @property
    def success_rate(self) -> float:
        """Success rate as percentage."""
        return (self.success_count / self.request_count * 100) if self.request_count > 0 else 0.0

    @property
    def avg_response_time(self) -> float:
        """Average response time in seconds."""
        return self.total_response_time / self.request_count if self.request_count > 0 else 0.0

    @property
    def avg_cost_per_request(self) -> float:
        """Average cost per request."""
        return self.total_cost / self.request_count if self.request_count > 0 else 0.0


@dataclass
class AgentStats:
    """Statistics for an agent."""

    total_tokens: int = 0
    total_cost: float = 0.0
    request_count: int = 0

    @property
    def avg_tokens_per_request(self) -> float:
        """Average tokens per request."""
        return self.total_tokens / self.request_count if self.request_count > 0 else 0.0

    @property
    def avg_cost_per_request(self) -> float:
        """Average cost per request."""
        return self.total_cost / self.request_count if self.request_count > 0 else 0.0


class UsageTracker:
    """Comprehensive usage tracker for all AI requests."""

    def __init__(
        self,
        session_id: Optional[str] = None,
        storage: Optional[UsageStorage] = None,
        pricing: Optional[PricingDatabase] = None,
    ):
        """Initialize usage tracker.

        Args:
            session_id: Unique session identifier
            storage: Optional storage backend
            pricing: Optional pricing database
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.storage = storage or UsageStorage()
        self.pricing = pricing or get_pricing()

        # Session-level tracking
        self._session_start = datetime.now()
        self._session_tokens = 0
        self._session_cost = 0.0
        self._session_requests = 0

        # Per-provider tracking
        self._provider_stats: Dict[str, ProviderStats] = {}

        # Per-agent tracking
        self._agent_stats: Dict[str, AgentStats] = {}

        # Lock for thread-safe operations
        self._lock = asyncio.Lock()

    async def track_request(
        self,
        provider: str,
        agent: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        response_time: float,
        success: bool = True,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> RequestMetrics:
        """Track a single request.

        Args:
            provider: Provider name
            agent: Agent name
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            response_time: Response time in seconds
            success: Whether request succeeded
            metadata: Optional additional metadata

        Returns:
            RequestMetrics object
        """
        # Calculate cost
        cost = self.pricing.calculate_cost(provider, model, input_tokens, output_tokens)

        # Create metrics
        metrics = RequestMetrics(
            provider=provider,
            agent=agent,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=cost,
            response_time=response_time,
            success=success,
        )

        # Update stats
        async with self._lock:
            # Session stats
            self._session_tokens += input_tokens + output_tokens
            self._session_cost += cost
            self._session_requests += 1

            # Provider stats
            if provider not in self._provider_stats:
                self._provider_stats[provider] = ProviderStats()

            pstats = self._provider_stats[provider]
            pstats.total_tokens += input_tokens + output_tokens
            pstats.total_cost += cost
            pstats.request_count += 1
            pstats.total_response_time += response_time

            if success:
                pstats.success_count += 1
            else:
                pstats.failure_count += 1

            # Agent stats
            if agent not in self._agent_stats:
                self._agent_stats[agent] = AgentStats()

            astats = self._agent_stats[agent]
            astats.total_tokens += input_tokens + output_tokens
            astats.total_cost += cost
            astats.request_count += 1

        # Log to storage
        log = UsageLog(
            timestamp=metrics.timestamp,
            provider=provider,
            agent=agent,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=cost,
            session_id=self.session_id,
            metadata=metadata,
        )

        await self.storage.log_usage(log)

        return metrics

    def get_session_stats(self) -> Dict[str, Any]:
        """Get current session statistics.

        Returns:
            Dictionary with session stats
        """
        duration = (datetime.now() - self._session_start).total_seconds()

        return {
            "session_id": self.session_id,
            "duration_seconds": duration,
            "total_tokens": self._session_tokens,
            "total_cost": self._session_cost,
            "total_requests": self._session_requests,
            "avg_tokens_per_request": (
                self._session_tokens / self._session_requests
                if self._session_requests > 0
                else 0.0
            ),
            "avg_cost_per_request": (
                self._session_cost / self._session_requests
                if self._session_requests > 0
                else 0.0
            ),
        }

    def get_provider_stats(self, provider: Optional[str] = None) -> Dict[str, Any]:
        """Get provider statistics.

        Args:
            provider: Optional specific provider name

        Returns:
            Dictionary with provider stats
        """
        if provider:
            if provider in self._provider_stats:
                stats = self._provider_stats[provider]
                return {
                    "provider": provider,
                    "total_tokens": stats.total_tokens,
                    "total_cost": stats.total_cost,
                    "request_count": stats.request_count,
                    "success_count": stats.success_count,
                    "failure_count": stats.failure_count,
                    "success_rate": stats.success_rate,
                    "avg_tokens_per_request": stats.avg_tokens_per_request,
                    "avg_cost_per_request": stats.avg_cost_per_request,
                    "avg_response_time": stats.avg_response_time,
                }
            return {}

        # Return all providers
        return {
            name: {
                "total_tokens": stats.total_tokens,
                "total_cost": stats.total_cost,
                "request_count": stats.request_count,
                "success_count": stats.success_count,
                "failure_count": stats.failure_count,
                "success_rate": stats.success_rate,
                "avg_tokens_per_request": stats.avg_tokens_per_request,
                "avg_cost_per_request": stats.avg_cost_per_request,
                "avg_response_time": stats.avg_response_time,
            }
            for name, stats in self._provider_stats.items()
        }

    def get_agent_stats(self, agent: Optional[str] = None) -> Dict[str, Any]:
        """Get agent statistics.

        Args:
            agent: Optional specific agent name

        Returns:
            Dictionary with agent stats
        """
        if agent:
            if agent in self._agent_stats:
                stats = self._agent_stats[agent]
                return {
                    "agent": agent,
                    "total_tokens": stats.total_tokens,
                    "total_cost": stats.total_cost,
                    "request_count": stats.request_count,
                    "avg_tokens_per_request": stats.avg_tokens_per_request,
                    "avg_cost_per_request": stats.avg_cost_per_request,
                }
            return {}

        # Return all agents
        return {
            name: {
                "total_tokens": stats.total_tokens,
                "total_cost": stats.total_cost,
                "request_count": stats.request_count,
                "avg_tokens_per_request": stats.avg_tokens_per_request,
                "avg_cost_per_request": stats.avg_cost_per_request,
            }
            for name, stats in self._agent_stats.items()
        }

    def get_all_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics.

        Returns:
            Dictionary with all statistics
        """
        return {
            "session": self.get_session_stats(),
            "providers": self.get_provider_stats(),
            "agents": self.get_agent_stats(),
        }

    def reset_session_stats(self) -> None:
        """Reset session-level statistics (not historical data)."""
        self._session_start = datetime.now()
        self._session_tokens = 0
        self._session_cost = 0.0
        self._session_requests = 0
        self._provider_stats.clear()
        self._agent_stats.clear()
