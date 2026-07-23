"""Comprehensive test suite for token tracking and cost management."""

import asyncio
from datetime import date, datetime, timedelta
from pathlib import Path
import tempfile
import uuid

# Import tracking components
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tracking import (
    UsageTracker,
    CostAlerts,
    AlertLevel,
    Dashboard,
    CostOptimizer,
    ReportGenerator,
    PricingDatabase,
    UsageStorage,
)


def test_pricing_database():
    """Test pricing database functionality."""
    print("\n=== Testing Pricing Database ===")

    pricing = PricingDatabase()

    # Test get_pricing
    opus_pricing = pricing.get_pricing("anthropic", "claude-opus-4")
    assert opus_pricing is not None
    print(f"✓ Claude Opus-4 pricing: ${opus_pricing.input_price}/token (input)")

    # Test aliases
    sonnet_pricing = pricing.get_pricing("anthropic", "sonnet")
    assert sonnet_pricing is not None
    print(f"✓ Alias 'sonnet' resolved to pricing")

    # Test cost calculation
    cost = pricing.calculate_cost("anthropic", "claude-haiku-4", 1000, 500)
    print(f"✓ Cost calculation: 1000 input + 500 output tokens = ${cost:.4f}")

    # Test cheapest model
    cheapest = pricing.get_cheapest_model("anthropic")
    print(f"✓ Cheapest Anthropic model: {cheapest}")

    # Test cost comparison
    comparison = pricing.compare_costs(10000, 5000)
    print(f"✓ Cost comparison across {len(comparison)} providers")

    print("✓ All pricing tests passed!")


async def test_storage():
    """Test storage functionality."""
    print("\n=== Testing Storage ===")

    # Use temporary database
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = UsageStorage(db_path)

        # Test logging usage
        from tracking.storage import UsageLog

        log = UsageLog(
            timestamp=datetime.now(),
            provider="anthropic",
            agent="chat",
            model="claude-sonnet-4",
            input_tokens=1000,
            output_tokens=500,
            cost=0.0225,
            session_id="test-session",
            metadata={"test": True},
        )

        await storage.log_usage(log)
        print("✓ Usage logged successfully")

        # Test retrieving daily usage
        today = date.today()
        daily_logs = await storage.get_daily_usage(today)
        assert len(daily_logs) == 1
        print(f"✓ Retrieved {len(daily_logs)} log(s) for today")

        # Test session usage
        session_logs = await storage.get_session_usage("test-session")
        assert len(session_logs) == 1
        print(f"✓ Retrieved session logs")

        # Test daily aggregate
        await storage.update_daily_aggregate(today)
        aggregates = await storage.get_daily_aggregate(today)
        assert len(aggregates) > 0
        print(f"✓ Daily aggregates updated")

        # Test date range summary
        summary = await storage.get_date_range_summary(today, today)
        assert summary["total_cost"] == 0.0225
        print(f"✓ Date range summary: ${summary['total_cost']:.4f}")

    print("✓ All storage tests passed!")


async def test_usage_tracker():
    """Test usage tracker functionality."""
    print("\n=== Testing Usage Tracker ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = UsageStorage(db_path)
        tracker = UsageTracker(session_id="test-tracker", storage=storage)

        # Track some requests
        await tracker.track_request(
            provider="anthropic",
            agent="chat",
            model="claude-sonnet-4",
            input_tokens=1000,
            output_tokens=500,
            response_time=2.5,
            success=True,
        )
        print("✓ Request tracked")

        await tracker.track_request(
            provider="openai",
            agent="code",
            model="gpt-4o-mini",
            input_tokens=2000,
            output_tokens=1000,
            response_time=1.8,
            success=True,
        )
        print("✓ Second request tracked")

        # Get stats
        session_stats = tracker.get_session_stats()
        assert session_stats["total_requests"] == 2
        print(f"✓ Session stats: {session_stats['total_requests']} requests, ${session_stats['total_cost']:.4f}")

        provider_stats = tracker.get_provider_stats()
        assert len(provider_stats) == 2
        print(f"✓ Provider stats: {len(provider_stats)} providers")

        agent_stats = tracker.get_agent_stats()
        assert len(agent_stats) == 2
        print(f"✓ Agent stats: {len(agent_stats)} agents")

        # Get all stats
        all_stats = tracker.get_all_stats()
        assert "session" in all_stats
        assert "providers" in all_stats
        assert "agents" in all_stats
        print(f"✓ All stats retrieved")

    print("✓ All tracker tests passed!")


def test_cost_alerts():
    """Test cost alert system."""
    print("\n=== Testing Cost Alerts ===")

    alerts = CostAlerts(
        daily_limit=10.0,
        monthly_limit=100.0,
        warn_at_percent=80.0,
        hard_stop=True,
    )

    # Test warning threshold
    alert = alerts.check_daily_limit(8.5)
    assert alert is not None
    assert alert.level == AlertLevel.WARNING
    print(f"✓ Warning alert triggered at 85%")

    # Test critical threshold
    alerts.reset_daily()
    alert = alerts.check_daily_limit(10.5)
    assert alert is not None
    assert alert.level == AlertLevel.CRITICAL
    print(f"✓ Critical alert triggered at 105%")

    # Test should_stop
    assert alerts.should_stop() == True
    print(f"✓ Hard stop activated")

    # Test suggested mode
    mode = alerts.get_suggested_mode()
    assert mode == "local_only"
    print(f"✓ Suggested mode: {mode}")

    # Test spike detection
    alerts2 = CostAlerts()
    spike_alert = alerts2.check_spike(current_cost=5.0, previous_avg=2.0)
    assert spike_alert is not None
    print(f"✓ Spike alert detected (2.5x increase)")

    print("✓ All alert tests passed!")


async def test_dashboard():
    """Test dashboard display."""
    print("\n=== Testing Dashboard ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = UsageStorage(db_path)
        tracker = UsageTracker(session_id="test-dashboard", storage=storage)

        # Track some requests
        await tracker.track_request(
            provider="anthropic",
            agent="chat",
            model="claude-sonnet-4",
            input_tokens=1000,
            output_tokens=500,
            response_time=2.0,
            success=True,
        )

        dashboard = Dashboard(tracker, daily_limit=10.0, monthly_limit=100.0)

        # Test displays (visual - no assertions)
        print("\nSession Summary:")
        dashboard.show_session_summary()

        print("\nProvider Breakdown:")
        dashboard.show_provider_breakdown()

        print("\nAgent Breakdown:")
        dashboard.show_agent_breakdown()

        print("\nCompact Stats:")
        dashboard.show_compact_stats()

    print("\n✓ Dashboard tests passed!")


def test_optimizer():
    """Test cost optimizer."""
    print("\n=== Testing Cost Optimizer ===")

    optimizer = CostOptimizer()

    # Test cheapest provider suggestion
    provider, model, cost = optimizer.suggest_cheapest_provider(10000, 5000)
    print(f"✓ Cheapest option: {provider}/{model} at ${cost:.4f}")

    # Test provider recommendation
    provider, model = optimizer.recommend_provider_for_task(
        task_type="code",
        estimated_tokens=5000,
        quality_preference="balanced",
    )
    print(f"✓ Recommended for code task: {provider}/{model}")

    # Test cost estimation
    estimate = optimizer.estimate_request_cost(
        provider="anthropic",
        model="claude-opus-4",
        input_tokens=10000,
        output_tokens=5000,
    )
    print(f"✓ Cost estimate: ${estimate['estimated_cost']:.4f}")
    print(f"  Cheaper alternatives: {len(estimate['cheaper_alternatives'])}")

    # Test usage pattern analysis
    mock_stats = {
        "anthropic": {
            "total_cost": 15.0,
            "total_tokens": 100000,
            "request_count": 50,
            "avg_cost_per_request": 0.30,
        }
    }

    suggestions = optimizer.analyze_usage_patterns(mock_stats)
    print(f"✓ Generated {len(suggestions)} optimization suggestions")

    for i, suggestion in enumerate(suggestions[:3], 1):
        print(f"  {i}. {suggestion.title}")
        print(f"     Potential savings: ${suggestion.potential_savings:.2f}")

    print("✓ All optimizer tests passed!")


async def test_reports():
    """Test report generation."""
    print("\n=== Testing Report Generator ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = UsageStorage(db_path)

        # Add some test data
        from tracking.storage import UsageLog

        for i in range(5):
            log = UsageLog(
                timestamp=datetime.now() - timedelta(hours=i),
                provider="anthropic" if i % 2 == 0 else "openai",
                agent="chat",
                model="claude-sonnet-4" if i % 2 == 0 else "gpt-4o-mini",
                input_tokens=1000 + i * 100,
                output_tokens=500 + i * 50,
                cost=0.02 + i * 0.01,
                session_id=f"session-{i}",
            )
            await storage.log_usage(log)

        # Update aggregates
        await storage.update_daily_aggregate(date.today())

        # Test report generation
        reporter = ReportGenerator(storage)

        # Daily report
        daily_report = await reporter.generate_daily_report(format="text")
        assert "Daily Usage Report" in daily_report
        print("✓ Daily report generated (text)")

        # JSON format
        json_report = await reporter.generate_daily_report(format="json")
        assert "total_cost" in json_report
        print("✓ Daily report generated (json)")

        # Markdown format
        md_report = await reporter.generate_daily_report(format="markdown")
        assert "# Daily Usage Report" in md_report
        print("✓ Daily report generated (markdown)")

        # Weekly report
        weekly_report = await reporter.generate_weekly_report()
        assert "Weekly Usage Report" in weekly_report
        print("✓ Weekly report generated")

        # CSV export
        csv_path = Path(tmpdir) / "export.csv"
        await reporter.export_to_csv(date.today(), date.today(), csv_path)
        assert csv_path.exists()
        print("✓ CSV export completed")

    print("✓ All report tests passed!")


def test_token_counter():
    """Test token counting."""
    print("\n=== Testing Token Counter ===")

    from utils.token_counter import TokenCounter, get_token_counter

    counter = get_token_counter()

    test_messages = [
        {"role": "user", "content": "Hello, how are you?"},
        {"role": "assistant", "content": "I'm doing well, thank you!"},
    ]

    # Test Anthropic counting (falls back to estimation if no API key)
    anthropic_tokens = counter.count_tokens(test_messages, "anthropic", "claude-sonnet-4")
    assert anthropic_tokens > 0
    print(f"✓ Anthropic token count: {anthropic_tokens}")

    # Test OpenAI counting (uses tiktoken if available)
    openai_tokens = counter.count_tokens(test_messages, "openai", "gpt-4o-mini")
    assert openai_tokens > 0
    print(f"✓ OpenAI token count: {openai_tokens}")

    # Test Ollama counting (estimation)
    ollama_tokens = counter.count_tokens(test_messages, "ollama", "llama3.1")
    assert ollama_tokens > 0
    print(f"✓ Ollama token count: {ollama_tokens}")

    # Test text counting
    text_tokens = counter.count_text_tokens("This is a test.", "anthropic", "claude-sonnet-4")
    assert text_tokens > 0
    print(f"✓ Text token count: {text_tokens}")

    print("✓ All token counter tests passed!")


async def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("Running Token Tracking & Cost Management Test Suite")
    print("=" * 60)

    try:
        # Run synchronous tests
        test_pricing_database()
        test_cost_alerts()
        test_token_counter()

        # Run async tests
        await test_storage()
        await test_usage_tracker()
        await test_reports()
        await test_dashboard()

        # Run visual tests
        test_optimizer()

        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED!")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
