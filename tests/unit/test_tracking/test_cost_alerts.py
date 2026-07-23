"""Tests for cost alerts and budget enforcement."""

import pytest
from datetime import datetime
from typing import Dict, Any


@pytest.mark.unit
class TestCostAlerts:
    """Test cost alert system."""

    @pytest.mark.asyncio
    async def test_alert_initialization(self, temp_db):
        """Test cost alert initialization."""
        from src.tracking.cost_alerts import CostAlerts

        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )
        assert alerts.daily_budget == 10.0
        assert alerts.alert_threshold == 0.8

    @pytest.mark.asyncio
    async def test_check_budget(self, temp_db):
        """Test budget checking."""
        from src.tracking.cost_alerts import CostAlerts
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )

        # Track some usage
        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=5.0,  # 50% of budget
        )

        status = await alerts.check_budget()
        assert status["within_budget"] is True
        assert status["percentage_used"] == 0.5

    @pytest.mark.asyncio
    async def test_alert_threshold(self, temp_db):
        """Test alert triggering at threshold."""
        from src.tracking.cost_alerts import CostAlerts
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )

        # Exceed alert threshold
        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=8.5,  # 85% of budget
        )

        status = await alerts.check_budget()
        assert status["alert_triggered"] is True
        assert status["percentage_used"] > 0.8

    @pytest.mark.asyncio
    async def test_budget_exceeded(self, temp_db):
        """Test budget exceeded scenario."""
        from src.tracking.cost_alerts import CostAlerts
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )

        # Exceed budget
        await tracker.track_request(
            provider="test",
            model="test-model",
            input_tokens=10,
            output_tokens=20,
            cost=12.0,  # 120% of budget
        )

        status = await alerts.check_budget()
        assert status["within_budget"] is False
        assert status["budget_exceeded"] is True

    @pytest.mark.asyncio
    async def test_fallback_recommendation(self, temp_db):
        """Test fallback provider recommendation when budget exceeded."""
        from src.tracking.cost_alerts import CostAlerts
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )

        # Exceed budget
        await tracker.track_request(
            provider="anthropic",
            model="claude-3-5-sonnet-20241022",
            input_tokens=10,
            output_tokens=20,
            cost=12.0,
        )

        recommendation = await alerts.get_fallback_recommendation()
        # Should recommend free local provider
        assert recommendation["provider"] == "ollama"

    @pytest.mark.asyncio
    async def test_reset_daily_budget(self, temp_db):
        """Test daily budget reset."""
        from src.tracking.cost_alerts import CostAlerts

        alerts = CostAlerts(
            db_path=temp_db,
            daily_budget=10.0,
            alert_threshold=0.8,
        )

        # Reset should clear daily tracking
        await alerts.reset_daily()

        status = await alerts.check_budget()
        assert status["percentage_used"] == 0.0
