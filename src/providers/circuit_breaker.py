"""Enhanced circuit breaker with state machine for provider failover."""

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class CircuitState(Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, block requests
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""

    failure_threshold: int = 5  # Failures before opening
    success_threshold: int = 2  # Successes to close from half-open
    timeout_seconds: int = 60  # Time before attempting half-open
    half_open_max_requests: int = 3  # Max concurrent requests in half-open


@dataclass
class CircuitBreakerStats:
    """Statistics for circuit breaker."""

    state: CircuitState
    failure_count: int = 0
    success_count: int = 0
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    last_state_change: float = field(default_factory=time.time)
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    half_open_requests: int = 0


class EnhancedCircuitBreaker:
    """Enhanced circuit breaker with state machine and health tracking."""

    def __init__(self, config: Optional[CircuitBreakerConfig] = None):
        """Initialize circuit breaker.

        Args:
            config: Circuit breaker configuration
        """
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitState.CLOSED
        self.stats = CircuitBreakerStats(state=self.state)
        self._lock = asyncio.Lock()

    async def can_attempt(self) -> bool:
        """Check if request can be attempted.

        Returns:
            True if circuit allows request, False otherwise
        """
        async with self._lock:
            if self.state == CircuitState.CLOSED:
                return True

            if self.state == CircuitState.OPEN:
                # Check if timeout expired
                if self._should_attempt_reset():
                    self._transition_to_half_open()
                    return True
                return False

            if self.state == CircuitState.HALF_OPEN:
                # Allow limited requests in half-open state
                if self.stats.half_open_requests < self.config.half_open_max_requests:
                    self.stats.half_open_requests += 1
                    return True
                return False

            return False

    async def record_success(self) -> None:
        """Record successful request."""
        async with self._lock:
            self.stats.total_requests += 1
            self.stats.successful_requests += 1
            self.stats.success_count += 1
            self.stats.consecutive_successes += 1
            self.stats.consecutive_failures = 0
            self.stats.last_success_time = time.time()

            if self.state == CircuitState.HALF_OPEN:
                if self.stats.consecutive_successes >= self.config.success_threshold:
                    self._transition_to_closed()
            elif self.state == CircuitState.OPEN:
                # Shouldn't happen, but handle gracefully
                self._transition_to_closed()

    async def record_failure(self, error_type: Optional[str] = None) -> None:
        """Record failed request.

        Args:
            error_type: Type of error that occurred
        """
        async with self._lock:
            self.stats.total_requests += 1
            self.stats.failed_requests += 1
            self.stats.failure_count += 1
            self.stats.consecutive_failures += 1
            self.stats.consecutive_successes = 0
            self.stats.last_failure_time = time.time()

            if self.state == CircuitState.CLOSED:
                if self.stats.consecutive_failures >= self.config.failure_threshold:
                    self._transition_to_open()
            elif self.state == CircuitState.HALF_OPEN:
                # Any failure in half-open goes back to open
                self._transition_to_open()

    def get_state(self) -> CircuitState:
        """Get current circuit state.

        Returns:
            Current circuit state
        """
        return self.state

    def get_stats(self) -> CircuitBreakerStats:
        """Get circuit breaker statistics.

        Returns:
            Current statistics
        """
        return self.stats

    def get_health_score(self) -> int:
        """Calculate health score (0-100).

        Returns:
            Health score based on success rate and state
        """
        if self.stats.total_requests == 0:
            return 100  # No requests yet, assume healthy

        success_rate = self.stats.successful_requests / self.stats.total_requests
        base_score = int(success_rate * 100)

        # Adjust based on state
        if self.state == CircuitState.OPEN:
            return min(base_score, 20)  # Max 20 when open
        elif self.state == CircuitState.HALF_OPEN:
            return min(base_score, 60)  # Max 60 when half-open

        return base_score

    async def force_open(self) -> None:
        """Force circuit to open state."""
        async with self._lock:
            self._transition_to_open()

    async def force_close(self) -> None:
        """Force circuit to closed state (manual reset)."""
        async with self._lock:
            self._transition_to_closed()
            self.stats.consecutive_failures = 0

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset.

        Returns:
            True if timeout expired
        """
        if not self.stats.last_failure_time:
            return True

        elapsed = time.time() - self.stats.last_failure_time
        return elapsed >= self.config.timeout_seconds

    def _transition_to_closed(self) -> None:
        """Transition to CLOSED state."""
        self.state = CircuitState.CLOSED
        self.stats.state = CircuitState.CLOSED
        self.stats.last_state_change = time.time()
        self.stats.consecutive_failures = 0
        self.stats.half_open_requests = 0

    def _transition_to_open(self) -> None:
        """Transition to OPEN state."""
        self.state = CircuitState.OPEN
        self.stats.state = CircuitState.OPEN
        self.stats.last_state_change = time.time()
        self.stats.half_open_requests = 0

    def _transition_to_half_open(self) -> None:
        """Transition to HALF_OPEN state."""
        self.state = CircuitState.HALF_OPEN
        self.stats.state = CircuitState.HALF_OPEN
        self.stats.last_state_change = time.time()
        self.stats.consecutive_successes = 0
        self.stats.half_open_requests = 0
