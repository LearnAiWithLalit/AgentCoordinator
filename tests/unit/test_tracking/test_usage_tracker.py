"""Tests for usage tracking."""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Any


@pytest.mark.unit
class TestUsageTracker:
    """Test usage tracking functionality."""

    @pytest.mark.asyncio
    async def test_tracker_initialization(self, temp_db):
        """Test usage tracker initialization."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        assert tracker is not None

    @pytest.mark.asyncio
    async def test_track_request(self, temp_db):
        """Test tracking a request."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=0.001,
            timestamp=datetime.utcnow(),
        )

        # Verify tracked
        stats = await tracker.get_stats()
        assert stats["total_requests"] == 1
        assert stats["total_tokens"] == 30
        assert stats["total_cost"] == 0.001

    @pytest.mark.asyncio
    async def test_get_daily_stats(self, temp_db):
        """Test getting daily statistics."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        # Track multiple requests
        for i in range(5):
            await tracker.track_request(
                provider="test",
                model="test-model",
                input_tokens=10,
                output_tokens=20,
                cost=0.001,
                timestamp=datetime.utcnow(),
            )

        stats = await tracker.get_daily_stats()
        assert stats["requests"] == 5
        assert stats["total_cost"] == 0.005

    @pytest.mark.asyncio
    async def test_get_stats_by_provider(self, temp_db):
        """Test getting stats grouped by provider."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        # Track with different providers
        await tracker.track_request(
            provider="ollama",
            model="hermes3",
            input_tokens=10,
            output_tokens=20,
            cost=0.0,
        )

        await tracker.track_request(
            provider="anthropic",
            model="claude-3-5-sonnet-20241022",
            input_tokens=10,
            output_tokens=20,
            cost=0.003,
        )

        stats = await tracker.get_stats_by_provider()
        assert "ollama" in stats
        assert "anthropic" in stats
        assert stats["ollama"]["cost"] == 0.0
        assert stats["anthropic"]["cost"] == 0.003

    @pytest.mark.asyncio
    async def test_token_counting(self, temp_db):
        """Test accurate token counting."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=100,
            output_tokens=200,
            cost=0.01,
        )

        stats = await tracker.get_stats()
        assert stats["total_input_tokens"] == 100
        assert stats["total_output_tokens"] == 200
        assert stats["total_tokens"] == 300

    @pytest.mark.asyncio
    async def test_cost_calculation(self, temp_db):
        """Test cost calculation across requests."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        costs = [0.001, 0.002, 0.003, 0.004]
        for cost in costs:
            await tracker.track_request(
                provider="test",
                model="test-model",
                input_tokens=10,
                output_tokens=20,
                cost=cost,
            )

        stats = await tracker.get_stats()
        expected_total = sum(costs)
        assert abs(stats["total_cost"] - expected_total) < 0.0001

    @pytest.mark.asyncio
    async def test_time_range_query(self, temp_db):
        """Test querying stats for a time range."""
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        # Track requests at different times
        now = datetime.utcnow()
        yesterday = now - timedelta(days=1)

        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=0.001,
            timestamp=yesterday,
        )

        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=0.002,
            timestamp=now,
        )

        # Get stats for today only
        today_stats = await tracker.get_stats(start_date=now.date())
        assert today_stats["total_cost"] == 0.002
