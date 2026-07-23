"""Comprehensive test suite for failover logic."""

import asyncio
import time
from typing import Any, AsyncIterator, Optional

import pytest

# Add parent directory to path for imports
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from providers.analytics import FailoverAnalytics
from providers.base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)
from providers.circuit_breaker import CircuitState, EnhancedCircuitBreaker
from providers.failover_manager import FailoverConfig, FailoverManager, FailoverStrategy
from providers.health_monitor import HealthMonitor, HealthStatus
from providers.notifications import NotificationManager
from providers.quota_manager import QuotaLimits, QuotaManager
from providers.retry_handler import RetryConfig, RetryHandler


# ============================================================================
# Mock Provider for Testing
# ============================================================================


class MockProvider(BaseProvider):
    """Mock provider for testing."""

    def __init__(self, name: str, should_fail: bool = False, delay: float = 0.0):
        """Initialize mock provider.

        Args:
            name: Provider name
            should_fail: Whether to fail requests
            delay: Simulated response delay
        """
        config = {"name": name}
        super().__init__(config)
        self.name = name
        self.should_fail = should_fail
        self.delay = delay
        self.call_count = 0

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> ProviderResponse:
        """Mock chat implementation."""
        self.call_count += 1

        if self.delay > 0:
            await asyncio.sleep(self.delay)

        if self.should_fail:
            raise ProviderError(
                f"{self.name} failed",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
            )

        return ProviderResponse(
            content=f"Response from {self.name}",
            model=model or "test-model",
            provider=self.name,
            tokens_used=100,
            cost=0.01,
            metadata={},
        )

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Mock streaming implementation."""
        if self.should_fail:
            raise ProviderError(
                f"{self.name} failed",
                error_type=ProviderErrorType.NETWORK,
                retryable=True,
            )

        for i in range(3):
            yield StreamChunk(content=f"Chunk {i} from {self.name}")

    async def count_tokens(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
    ) -> int:
        """Mock token counting."""
        return sum(len(msg.get("content", "")) for msg in messages) // 4

    async def get_models(self) -> list[str]:
        """Mock model listing."""
        return ["test-model"]

    async def health_check(self) -> bool:
        """Mock health check."""
        return not self.should_fail


# ============================================================================
# Circuit Breaker Tests
# ============================================================================


@pytest.mark.asyncio
async def test_circuit_breaker_closed_to_open():
    """Test circuit breaker opens after threshold failures."""
    breaker = EnhancedCircuitBreaker()

    assert breaker.get_state() == CircuitState.CLOSED
    assert await breaker.can_attempt()

    # Record failures up to threshold
    for _ in range(5):
        await breaker.record_failure()

    assert breaker.get_state() == CircuitState.OPEN
    assert not await breaker.can_attempt()


@pytest.mark.asyncio
async def test_circuit_breaker_half_open():
    """Test circuit breaker transitions to half-open after timeout."""
    breaker = EnhancedCircuitBreaker()

    # Open the circuit
    for _ in range(5):
        await breaker.record_failure()

    assert breaker.get_state() == CircuitState.OPEN

    # Manually set last failure time to past
    breaker.stats.last_failure_time = time.time() - 61

    # Should allow attempt (half-open)
    assert await breaker.can_attempt()
    assert breaker.get_state() == CircuitState.HALF_OPEN


@pytest.mark.asyncio
async def test_circuit_breaker_half_open_to_closed():
    """Test circuit breaker closes after successful requests in half-open."""
    breaker = EnhancedCircuitBreaker()

    # Open the circuit
    for _ in range(5):
        await breaker.record_failure()

    # Transition to half-open
    breaker._transition_to_half_open()

    # Record successes
    await breaker.record_success()
    await breaker.record_success()

    assert breaker.get_state() == CircuitState.CLOSED


@pytest.mark.asyncio
async def test_circuit_breaker_health_score():
    """Test health score calculation."""
    breaker = EnhancedCircuitBreaker()

    # All successful requests
    for _ in range(10):
        breaker.stats.total_requests += 1
        breaker.stats.successful_requests += 1

    score = breaker.get_health_score()
    assert score == 100

    # Some failures
    for _ in range(5):
        breaker.stats.total_requests += 1
        breaker.stats.failed_requests += 1

    score = breaker.get_health_score()
    assert 0 < score < 100


# ============================================================================
# Health Monitor Tests
# ============================================================================


@pytest.mark.asyncio
async def test_health_monitor_success_tracking():
    """Test health monitor tracks successful requests."""
    providers = [MockProvider("test-provider")]
    monitor = HealthMonitor(providers, enable_active_checks=False)

    await monitor.start()

    start_time = await monitor.record_request_start("test-provider")
    await asyncio.sleep(0.1)
    await monitor.record_request_success("test-provider", start_time)

    health = monitor.get_health("test-provider")
    assert health is not None
    assert health.success_rate == 1.0
    assert health.status == HealthStatus.HEALTHY

    await monitor.stop()


@pytest.mark.asyncio
async def test_health_monitor_failure_tracking():
    """Test health monitor tracks failed requests."""
    providers = [MockProvider("test-provider")]
    monitor = HealthMonitor(providers, enable_active_checks=False)

    await monitor.start()

    # Record failures
    for _ in range(5):
        await monitor.record_request_failure("test-provider", "network")

    health = monitor.get_health("test-provider")
    assert health is not None
    assert health.success_rate < 1.0
    assert health.consecutive_failures == 5

    await monitor.stop()


@pytest.mark.asyncio
async def test_health_monitor_best_provider():
    """Test health monitor selects best provider."""
    providers = [
        MockProvider("provider-1"),
        MockProvider("provider-2"),
        MockProvider("provider-3"),
    ]
    monitor = HealthMonitor(providers, enable_active_checks=False)

    await monitor.start()

    # Make provider-2 perform best
    for _ in range(10):
        start_time = await monitor.record_request_start("provider-2")
        await monitor.record_request_success("provider-2", start_time)

    # Make provider-1 have some failures
    for _ in range(5):
        await monitor.record_request_failure("provider-1", "network")

    best = monitor.get_best_provider()
    assert best == "provider-2"

    await monitor.stop()


# ============================================================================
# Retry Handler Tests
# ============================================================================


@pytest.mark.asyncio
async def test_retry_handler_success_without_retry():
    """Test retry handler succeeds without retries."""
    handler = RetryHandler()
    provider = MockProvider("test-provider", should_fail=False)

    result = await handler.retry_with_backoff(provider.chat, [])
    assert result.provider == "test-provider"
    assert provider.call_count == 1


@pytest.mark.asyncio
async def test_retry_handler_retries_on_failure():
    """Test retry handler retries on transient failures."""
    handler = RetryHandler(RetryConfig(max_retries_per_provider=3))
    provider = MockProvider("test-provider", should_fail=True)

    with pytest.raises(ProviderError):
        await handler.retry_with_backoff(provider.chat, [])

    assert provider.call_count == 3  # Initial + 2 retries


@pytest.mark.asyncio
async def test_retry_handler_exponential_backoff():
    """Test retry handler uses exponential backoff."""
    handler = RetryHandler(
        RetryConfig(
            max_retries_per_provider=3,
            initial_backoff_ms=100,
            backoff_multiplier=2.0,
        )
    )

    backoff_times = []
    for attempt in range(3):
        backoff = handler.get_backoff_time(attempt, ProviderErrorType.NETWORK)
        backoff_times.append(backoff)

    # Each backoff should be roughly 2x the previous
    assert backoff_times[1] > backoff_times[0]
    assert backoff_times[2] > backoff_times[1]


# ============================================================================
# Quota Manager Tests
# ============================================================================


def test_quota_manager_check_quota():
    """Test quota manager checks quotas correctly."""
    manager = QuotaManager()

    limits = QuotaLimits(
        requests_per_day=100,
        tokens_per_day=10000,
        cost_per_day=1.0,
    )
    manager.set_limits("test-provider", limits)

    # Should allow requests under quota
    assert manager.check_quota("test-provider", tokens=100, cost=0.01)

    # Record usage up to limit
    for _ in range(100):
        manager.record_usage("test-provider", tokens=0, cost=0.0)

    # Should block requests over quota
    assert not manager.check_quota("test-provider", tokens=0, cost=0.0)


def test_quota_manager_warnings():
    """Test quota manager generates warnings."""
    manager = QuotaManager()

    limits = QuotaLimits(requests_per_day=100)
    manager.set_limits("test-provider", limits)

    # Use 85% of quota
    for _ in range(85):
        manager.record_usage("test-provider")

    status = manager.get_status("test-provider")
    assert len(status.warnings) > 0


def test_quota_manager_reset():
    """Test quota manager resets correctly."""
    manager = QuotaManager()

    limits = QuotaLimits(requests_per_day=100)
    manager.set_limits("test-provider", limits)

    # Use some quota
    for _ in range(50):
        manager.record_usage("test-provider")

    # Manual reset
    manager.reset_daily("test-provider")

    status = manager.get_status("test-provider")
    assert status.usage.requests_today == 0


# ============================================================================
# Failover Manager Tests
# ============================================================================


@pytest.mark.asyncio
async def test_failover_manager_successful_execution():
    """Test failover manager executes successfully."""
    providers = [MockProvider("provider-1")]
    manager = FailoverManager(providers)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert result == "Response from provider-1"
    assert provider_name == "provider-1"

    await manager.stop()


@pytest.mark.asyncio
async def test_failover_manager_automatic_failover():
    """Test failover manager fails over to next provider."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=False),
    ]
    manager = FailoverManager(providers)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert result == "Response from provider-2"
    assert provider_name == "provider-2"

    await manager.stop()


@pytest.mark.asyncio
async def test_failover_manager_all_providers_fail():
    """Test failover manager when all providers fail."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=True),
    ]
    manager = FailoverManager(providers)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    with pytest.raises(ProviderError) as exc_info:
        await manager.execute_with_failover(test_func)

    assert "All providers failed" in str(exc_info.value)

    await manager.stop()


@pytest.mark.asyncio
async def test_failover_manager_circuit_breaker_integration():
    """Test failover manager integrates with circuit breaker."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=False),
    ]
    manager = FailoverManager(providers)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    # Execute multiple times to trip circuit breaker
    for _ in range(6):
        try:
            await manager.execute_with_failover(test_func)
        except ProviderError:
            pass

    # Circuit breaker should be open for provider-1
    cb_state = manager.circuit_breakers["provider-1"].get_state()
    assert cb_state == CircuitState.OPEN

    await manager.stop()


# ============================================================================
# Integration Tests
# ============================================================================


@pytest.mark.asyncio
async def test_full_integration_priority_strategy():
    """Test full integration with priority strategy."""
    providers = [
        MockProvider("local-provider", delay=0.1),
        MockProvider("cloud-provider", delay=0.2),
    ]

    config = FailoverConfig(strategy=FailoverStrategy.PRIORITY)
    manager = FailoverManager(providers, config)

    # Set priorities
    manager.set_provider_priority("local-provider", 1)
    manager.set_provider_priority("cloud-provider", 2)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert provider_name == "local-provider"  # Should use higher priority

    await manager.stop()


@pytest.mark.asyncio
async def test_full_integration_with_quota():
    """Test full integration with quota enforcement."""
    providers = [MockProvider("provider-1")]

    config = FailoverConfig(enable_quota_management=True)
    manager = FailoverManager(providers, config)

    # Set strict quota
    manager.quota_manager.set_limits(
        "provider-1", QuotaLimits(requests_per_day=2)
    )

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    # First two requests should succeed
    await manager.execute_with_failover(test_func)
    await manager.execute_with_failover(test_func)

    # Third request should fail due to quota
    with pytest.raises(ProviderError):
        await manager.execute_with_failover(test_func)

    await manager.stop()


@pytest.mark.asyncio
async def test_full_integration_analytics():
    """Test full integration with analytics tracking."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=False),
    ]

    config = FailoverConfig(enable_analytics=True)
    manager = FailoverManager(providers, config)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    # Execute with failover
    await manager.execute_with_failover(test_func)

    # Check analytics
    metrics = manager.analytics.get_all_metrics()
    assert "provider-1" in metrics
    assert "provider-2" in metrics
    assert metrics["provider-2"].successful_requests > 0

    await manager.stop()


# ============================================================================
# Run Tests
# ============================================================================


if __name__ == "__main__":
    print("Running Failover System Tests...\n")

    # Run circuit breaker tests
    print("=== Circuit Breaker Tests ===")
    asyncio.run(test_circuit_breaker_closed_to_open())
    print("✓ Circuit breaker opens after failures")

    asyncio.run(test_circuit_breaker_half_open())
    print("✓ Circuit breaker transitions to half-open")

    asyncio.run(test_circuit_breaker_half_open_to_closed())
    print("✓ Circuit breaker closes after successes")

    asyncio.run(test_circuit_breaker_health_score())
    print("✓ Circuit breaker calculates health score")

    # Run health monitor tests
    print("\n=== Health Monitor Tests ===")
    asyncio.run(test_health_monitor_success_tracking())
    print("✓ Health monitor tracks successes")

    asyncio.run(test_health_monitor_failure_tracking())
    print("✓ Health monitor tracks failures")

    asyncio.run(test_health_monitor_best_provider())
    print("✓ Health monitor selects best provider")

    # Run retry handler tests
    print("\n=== Retry Handler Tests ===")
    asyncio.run(test_retry_handler_success_without_retry())
    print("✓ Retry handler succeeds without retries")

    asyncio.run(test_retry_handler_retries_on_failure())
    print("✓ Retry handler retries on failures")

    asyncio.run(test_retry_handler_exponential_backoff())
    print("✓ Retry handler uses exponential backoff")

    # Run quota manager tests
    print("\n=== Quota Manager Tests ===")
    test_quota_manager_check_quota()
    print("✓ Quota manager checks quotas")

    test_quota_manager_warnings()
    print("✓ Quota manager generates warnings")

    test_quota_manager_reset()
    print("✓ Quota manager resets correctly")

    # Run failover manager tests
    print("\n=== Failover Manager Tests ===")
    asyncio.run(test_failover_manager_successful_execution())
    print("✓ Failover manager executes successfully")

    asyncio.run(test_failover_manager_automatic_failover())
    print("✓ Failover manager fails over automatically")

    asyncio.run(test_failover_manager_all_providers_fail())
    print("✓ Failover manager handles all failures")

    asyncio.run(test_failover_manager_circuit_breaker_integration())
    print("✓ Failover manager integrates with circuit breaker")

    # Run integration tests
    print("\n=== Integration Tests ===")
    asyncio.run(test_full_integration_priority_strategy())
    print("✓ Full integration with priority strategy")

    asyncio.run(test_full_integration_with_quota())
    print("✓ Full integration with quota enforcement")

    asyncio.run(test_full_integration_analytics())
    print("✓ Full integration with analytics")

    print("\n✅ All tests passed!")
