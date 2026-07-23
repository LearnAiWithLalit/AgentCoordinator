"""Simple test runner for failover logic (no pytest required)."""

import asyncio
import sys
import time
from pathlib import Path
from typing import Any, AsyncIterator, Optional

# Add parent directory to path for imports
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
        """Initialize mock provider."""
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
# Test Runner
# ============================================================================


class TestRunner:
    """Simple test runner."""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    async def run_test(self, name: str, test_func):
        """Run a single test."""
        try:
            await test_func()
            self.passed += 1
            print(f"✓ {name}")
        except AssertionError as e:
            self.failed += 1
            self.errors.append((name, str(e)))
            print(f"✗ {name}: {e}")
        except Exception as e:
            self.failed += 1
            self.errors.append((name, str(e)))
            print(f"✗ {name}: {type(e).__name__}: {e}")

    def run_test_sync(self, name: str, test_func):
        """Run a synchronous test."""
        try:
            test_func()
            self.passed += 1
            print(f"✓ {name}")
        except AssertionError as e:
            self.failed += 1
            self.errors.append((name, str(e)))
            print(f"✗ {name}: {e}")
        except Exception as e:
            self.failed += 1
            self.errors.append((name, str(e)))
            print(f"✗ {name}: {type(e).__name__}: {e}")

    def summary(self):
        """Print test summary."""
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"Tests: {total} | Passed: {self.passed} | Failed: {self.failed}")
        print(f"{'='*60}")

        if self.errors:
            print("\nFailed tests:")
            for name, error in self.errors:
                print(f"  - {name}: {error}")

        return self.failed == 0


# ============================================================================
# Test Functions
# ============================================================================


async def test_circuit_breaker_opens():
    """Test circuit breaker opens after failures."""
    breaker = EnhancedCircuitBreaker()
    assert breaker.get_state() == CircuitState.CLOSED

    for _ in range(5):
        await breaker.record_failure()

    assert breaker.get_state() == CircuitState.OPEN


async def test_circuit_breaker_half_open():
    """Test circuit breaker transitions to half-open."""
    breaker = EnhancedCircuitBreaker()

    for _ in range(5):
        await breaker.record_failure()

    breaker.stats.last_failure_time = time.time() - 61
    assert await breaker.can_attempt()


async def test_health_monitor_tracking():
    """Test health monitor tracks requests."""
    providers = [MockProvider("test-provider")]
    monitor = HealthMonitor(providers, enable_active_checks=False)

    await monitor.start()

    start_time = await monitor.record_request_start("test-provider")
    await asyncio.sleep(0.01)
    await monitor.record_request_success("test-provider", start_time)

    health = monitor.get_health("test-provider")
    assert health is not None
    assert health.success_rate == 1.0

    await monitor.stop()


async def test_retry_handler_retries():
    """Test retry handler retries on failures."""
    handler = RetryHandler(RetryConfig(max_retries_per_provider=3))
    provider = MockProvider("test", should_fail=True)

    try:
        await handler.retry_with_backoff(provider.chat, [])
        assert False, "Should have raised error"
    except ProviderError:
        pass

    assert provider.call_count == 3


def test_quota_manager_enforcement():
    """Test quota manager enforces limits."""
    manager = QuotaManager()
    limits = QuotaLimits(requests_per_day=2)
    manager.set_limits("test", limits)

    assert manager.check_quota("test")
    manager.record_usage("test")
    assert manager.check_quota("test")
    manager.record_usage("test")
    assert not manager.check_quota("test")


async def test_failover_success():
    """Test failover manager executes successfully."""
    providers = [MockProvider("provider-1")]
    manager = FailoverManager(providers, FailoverConfig(enable_notifications=False))

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert "provider-1" in result
    assert provider_name == "provider-1"

    await manager.stop()


async def test_automatic_failover():
    """Test automatic failover to backup provider."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=False),
    ]
    manager = FailoverManager(providers, FailoverConfig(enable_notifications=False))

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert "provider-2" in result
    assert provider_name == "provider-2"

    await manager.stop()


async def test_all_providers_fail():
    """Test behavior when all providers fail."""
    providers = [
        MockProvider("provider-1", should_fail=True),
        MockProvider("provider-2", should_fail=True),
    ]
    manager = FailoverManager(providers, FailoverConfig(enable_notifications=False))

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    try:
        await manager.execute_with_failover(test_func)
        assert False, "Should have raised error"
    except ProviderError as e:
        assert "All providers failed" in str(e)

    await manager.stop()


async def test_priority_strategy():
    """Test priority-based strategy."""
    providers = [
        MockProvider("low-priority", delay=0.01),
        MockProvider("high-priority", delay=0.02),
    ]

    config = FailoverConfig(
        strategy=FailoverStrategy.PRIORITY,
        enable_notifications=False,
    )
    manager = FailoverManager(providers, config)

    manager.set_provider_priority("high-priority", 1)
    manager.set_provider_priority("low-priority", 2)

    await manager.start()

    async def test_func(provider: BaseProvider) -> str:
        response = await provider.chat([])
        return response.content

    result, provider_name = await manager.execute_with_failover(test_func)
    assert provider_name == "high-priority"

    await manager.stop()


# ============================================================================
# Main Test Runner
# ============================================================================


async def main():
    """Run all tests."""
    print("="*60)
    print("Failover System Test Suite")
    print("="*60)

    runner = TestRunner()

    print("\n=== Circuit Breaker Tests ===")
    await runner.run_test("Circuit breaker opens after failures", test_circuit_breaker_opens)
    await runner.run_test("Circuit breaker transitions to half-open", test_circuit_breaker_half_open)

    print("\n=== Health Monitor Tests ===")
    await runner.run_test("Health monitor tracks requests", test_health_monitor_tracking)

    print("\n=== Retry Handler Tests ===")
    await runner.run_test("Retry handler retries on failures", test_retry_handler_retries)

    print("\n=== Quota Manager Tests ===")
    runner.run_test_sync("Quota manager enforces limits", test_quota_manager_enforcement)

    print("\n=== Failover Manager Tests ===")
    await runner.run_test("Failover manager executes successfully", test_failover_success)
    await runner.run_test("Automatic failover to backup", test_automatic_failover)
    await runner.run_test("All providers fail handling", test_all_providers_fail)

    print("\n=== Integration Tests ===")
    await runner.run_test("Priority strategy selection", test_priority_strategy)

    success = runner.summary()

    if success:
        print("\n✅ All tests passed!")
        return 0
    else:
        print("\n❌ Some tests failed!")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
