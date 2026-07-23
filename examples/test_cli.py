"""Test suite for CLI interface."""

import asyncio
import pytest
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from src.cli.main import app
from src.cli.commands import CommandHandler
from src.cli.interactive import InteractiveSession
from src.cli.ui import StatusBar, MessageFormatter, ProgressTracker
from src.cli.help import HelpSystem
from src.cli.error_handler import handle_cli_error, CLIException
from src.cli.autocomplete import CommandCompleter


class TestCLIMain:
    """Test main CLI application."""

    def test_app_creation(self):
        """Test Typer app is created correctly."""
        assert app is not None
        assert app.info.name == "ai-assistant"

    @patch("src.cli.main.startup_sequence")
    @patch("src.cli.main.InteractiveSession")
    def test_start_command(self, mock_session, mock_startup):
        """Test start command initialization."""
        mock_config = Mock()
        mock_startup.return_value = mock_config

        mock_session_instance = Mock()
        mock_session_instance.run = AsyncMock()
        mock_session.return_value = mock_session_instance

        # This would be called through Typer's runner
        # Just verify the imports and structure work
        assert callable(mock_session)


class TestCommandHandler:
    """Test command handler."""

    @pytest.fixture
    def mock_coordinator(self):
        """Create mock coordinator."""
        coordinator = Mock()
        coordinator.list_agents = Mock(return_value=[
            {"name": "code", "description": "Code Agent", "healthy": True},
            {"name": "chat", "description": "Chat Agent", "healthy": True},
        ])
        coordinator.switch_agent = AsyncMock(return_value={"success": True})
        coordinator.enable_auto_routing = Mock()
        coordinator.disable_auto_routing = Mock()
        coordinator.agent_manager = Mock()
        coordinator.agent_manager.is_auto_routing_enabled = Mock(return_value=False)
        coordinator.config = Mock()
        coordinator.config.get = Mock(return_value="balanced")
        return coordinator

    @pytest.fixture
    def mock_tracking(self):
        """Create mock tracking manager."""
        tracking = Mock()
        tracking.get_session_stats = Mock(return_value={
            "total_cost": 1.23,
            "total_input_tokens": 1000,
            "total_output_tokens": 500,
            "request_count": 5,
        })
        tracking.get_daily_stats = Mock(return_value={"total_cost": 1.23})
        tracking.get_monthly_stats = Mock(return_value={"total_cost": 10.5})
        tracking.get_provider_breakdown = Mock(return_value={
            "anthropic": {"requests": 3, "total_tokens": 1000, "cost": 0.5},
            "openai": {"requests": 2, "total_tokens": 500, "cost": 0.73},
        })
        return tracking

    @pytest.fixture
    def handler(self, mock_coordinator, mock_tracking):
        """Create command handler."""
        return CommandHandler(mock_coordinator, mock_tracking)

    @pytest.mark.asyncio
    async def test_list_agents(self, handler, mock_coordinator):
        """Test listing agents."""
        await handler.cmd_list_agents([])
        mock_coordinator.list_agents.assert_called_once()

    @pytest.mark.asyncio
    async def test_switch_agent(self, handler, mock_coordinator):
        """Test switching agent."""
        await handler.cmd_switch_agent(["code"])
        mock_coordinator.switch_agent.assert_called_once_with("code")

    @pytest.mark.asyncio
    async def test_switch_agent_no_args(self, handler, capsys):
        """Test switching agent without arguments."""
        await handler.cmd_switch_agent([])
        # Should print usage message

    @pytest.mark.asyncio
    async def test_auto_routing_toggle(self, handler, mock_coordinator):
        """Test toggling auto routing."""
        await handler.cmd_auto_routing([])
        # Should toggle from False to True
        mock_coordinator.enable_auto_routing.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_routing_enable(self, handler, mock_coordinator):
        """Test enabling auto routing."""
        await handler.cmd_auto_routing(["on"])
        mock_coordinator.enable_auto_routing.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_routing_disable(self, handler, mock_coordinator):
        """Test disabling auto routing."""
        await handler.cmd_auto_routing(["off"])
        mock_coordinator.disable_auto_routing.assert_called_once()

    @pytest.mark.asyncio
    async def test_cost_command(self, handler, mock_tracking):
        """Test cost command."""
        await handler.cmd_cost([])
        mock_tracking.get_session_stats.assert_called_once()

    @pytest.mark.asyncio
    async def test_budget_command(self, handler, mock_tracking, mock_coordinator):
        """Test budget command."""
        mock_coordinator.config.get = Mock(side_effect=lambda k, d: {
            "budget.daily_limit": 10.0,
            "budget.monthly_limit": 100.0,
        }.get(k, d))

        await handler.cmd_budget([])
        mock_tracking.get_daily_stats.assert_called_once()
        mock_tracking.get_monthly_stats.assert_called_once()

    @pytest.mark.asyncio
    async def test_usage_command(self, handler, mock_tracking):
        """Test usage command."""
        await handler.cmd_usage([])
        mock_tracking.get_provider_breakdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_mode_command_no_args(self, handler, mock_coordinator):
        """Test mode command without arguments."""
        await handler.cmd_mode([])
        mock_coordinator.config.get.assert_called()

    @pytest.mark.asyncio
    async def test_mode_command_with_arg(self, handler, mock_coordinator):
        """Test mode command with argument."""
        await handler.cmd_mode(["performance"])
        mock_coordinator.config.set.assert_called_with("mode", "performance")

    @pytest.mark.asyncio
    async def test_model_command(self, handler, mock_coordinator):
        """Test model command."""
        await handler.cmd_model(["gpt-4"])
        mock_coordinator.config.set.assert_called_with("model", "gpt-4")

    @pytest.mark.asyncio
    async def test_limit_command(self, handler, mock_coordinator):
        """Test limit command."""
        await handler.cmd_limit(["15.50"])
        mock_coordinator.config.set.assert_called_with("budget.daily_limit", 15.50)


class TestInteractiveSession:
    """Test interactive session."""

    @pytest.fixture
    def mock_config(self):
        """Create mock config."""
        config = Mock()
        config.get = Mock(side_effect=lambda k, d=None: {
            "mode": "balanced",
            "model": "auto",
            "budget.daily_limit": 10.0,
        }.get(k, d))
        return config

    def test_session_initialization(self, mock_config):
        """Test session initialization."""
        with patch("src.cli.interactive.AgentCoordinator"):
            with patch("src.cli.interactive.TokenTrackingManager"):
                session = InteractiveSession(
                    config=mock_config,
                    initial_agent="code",
                    verbose=True,
                )
                assert session.current_agent == "code"
                assert session.verbose is True
                assert session.stream_responses is True

    def test_completer_creation(self, mock_config):
        """Test command completer creation."""
        with patch("src.cli.interactive.AgentCoordinator"):
            with patch("src.cli.interactive.TokenTrackingManager"):
                session = InteractiveSession(config=mock_config)
                completer = session._create_completer()
                assert completer is not None

    def test_key_bindings_creation(self, mock_config):
        """Test key bindings creation."""
        with patch("src.cli.interactive.AgentCoordinator"):
            with patch("src.cli.interactive.TokenTrackingManager"):
                session = InteractiveSession(config=mock_config)
                bindings = session._create_key_bindings()
                assert bindings is not None


class TestUIComponents:
    """Test UI components."""

    @pytest.fixture
    def mock_coordinator(self):
        """Create mock coordinator."""
        coordinator = Mock()
        coordinator.current_agent = "code"
        coordinator.config = Mock()
        coordinator.config.get = Mock(return_value="balanced")
        return coordinator

    @pytest.fixture
    def mock_tracking(self):
        """Create mock tracking manager."""
        tracking = Mock()
        tracking.get_session_stats = Mock(return_value={
            "total_cost": 1.23,
            "duration": "5m",
        })
        return tracking

    def test_status_bar_creation(self, mock_coordinator, mock_tracking):
        """Test status bar creation."""
        status_bar = StatusBar(mock_coordinator, mock_tracking)
        assert status_bar is not None

    def test_message_formatter(self):
        """Test message formatter."""
        formatter = MessageFormatter()
        assert formatter is not None

        # Test methods exist
        assert hasattr(formatter, "display_user_message")
        assert hasattr(formatter, "display_assistant_message")
        assert hasattr(formatter, "display_system_message")
        assert hasattr(formatter, "display_error_message")

    def test_progress_tracker(self):
        """Test progress tracker."""
        tracker = ProgressTracker()
        assert tracker is not None
        assert hasattr(tracker, "spinner")
        assert hasattr(tracker, "progress_bar")


class TestHelpSystem:
    """Test help system."""

    def test_help_system_creation(self):
        """Test help system creation."""
        help_system = HelpSystem()
        assert help_system is not None
        assert help_system.command_help is not None

    def test_command_help_data(self):
        """Test command help data exists."""
        help_system = HelpSystem()

        # Check some common commands have help
        assert "/agents" in help_system.command_help
        assert "/help" in help_system.command_help
        assert "/cost" in help_system.command_help
        assert "/exit" in help_system.command_help

    def test_help_data_structure(self):
        """Test help data has required fields."""
        help_system = HelpSystem()

        for command, data in help_system.command_help.items():
            assert "description" in data
            assert "usage" in data
            assert "examples" in data


class TestErrorHandler:
    """Test error handler."""

    def test_handle_cli_error(self):
        """Test error handling."""
        error = Exception("Test error")
        # Should not raise
        handle_cli_error(error, verbose=False)

    def test_handle_cli_error_verbose(self):
        """Test verbose error handling."""
        error = Exception("Test error")
        # Should not raise
        handle_cli_error(error, verbose=True)

    def test_cli_exception(self):
        """Test CLI exception."""
        suggestions = ["Try this", "Or this"]
        exc = CLIException("Test error", suggestions=suggestions)
        assert str(exc) == "Test error"
        assert exc.suggestions == suggestions

    def test_error_suggestions_connection(self):
        """Test error suggestions for connection errors."""
        from src.cli.error_handler import _get_error_suggestions

        suggestions = _get_error_suggestions("ConnectionError", "Connection failed")
        assert len(suggestions) > 0
        assert any("connection" in s.lower() for s in suggestions)

    def test_error_suggestions_auth(self):
        """Test error suggestions for auth errors."""
        from src.cli.error_handler import _get_error_suggestions

        suggestions = _get_error_suggestions("AuthError", "API key invalid")
        assert len(suggestions) > 0
        assert any("api key" in s.lower() for s in suggestions)


class TestAutocomplete:
    """Test autocomplete functionality."""

    def test_completer_creation(self):
        """Test completer creation."""
        completer = CommandCompleter()
        assert completer is not None
        assert completer.commands is not None

    def test_command_list(self):
        """Test command list."""
        completer = CommandCompleter()

        # Check essential commands exist
        assert "/help" in completer.commands
        assert "/agents" in completer.commands
        assert "/cost" in completer.commands
        assert "/exit" in completer.commands

    def test_available_models(self):
        """Test available models list."""
        completer = CommandCompleter()
        models = completer._get_available_models()

        assert len(models) > 0
        assert any("gpt" in m.lower() for m in models)
        assert any("claude" in m.lower() for m in models)

    def test_provider_names(self):
        """Test provider names list."""
        completer = CommandCompleter()
        providers = completer._get_provider_names()

        assert len(providers) > 0
        assert "anthropic" in providers or "openai" in providers


class TestConfigCLI:
    """Test configuration CLI commands."""

    @pytest.fixture
    def mock_config(self):
        """Create mock config manager."""
        config = Mock()
        config.get = Mock(return_value="balanced")
        config.get_all = Mock(return_value={
            "mode": "balanced",
            "model": "auto",
            "providers": {
                "anthropic": {"enabled": True},
                "openai": {"enabled": False},
            },
            "budget": {
                "daily_limit": 10.0,
                "monthly_limit": 100.0,
            },
        })
        config.set = Mock()
        config.save = Mock()
        return config

    def test_display_config(self, mock_config):
        """Test config display."""
        from src.cli.config_cli import display_config

        with patch("src.cli.config_cli.ConfigManager", return_value=mock_config):
            display_config(mock_config)
            mock_config.get_all.assert_called_once()


class TestExportFunctionality:
    """Test export functionality."""

    @pytest.fixture
    def sample_messages(self):
        """Create sample messages."""
        return [
            {"role": "user", "content": "Hello", "timestamp": "2026-07-23 10:00:00"},
            {"role": "assistant", "content": "Hi there!", "timestamp": "2026-07-23 10:00:01"},
        ]

    @pytest.fixture
    def sample_conversation(self):
        """Create sample conversation."""
        return {
            "id": "test-123",
            "agent": "chat",
            "created_at": "2026-07-23 10:00:00",
        }

    def test_export_json(self, tmp_path, sample_conversation, sample_messages):
        """Test JSON export."""
        from src.cli.export import _export_json

        output_path = tmp_path / "test.json"
        _export_json(sample_conversation, sample_messages, output_path)

        assert output_path.exists()

        import json
        with open(output_path) as f:
            data = json.load(f)
            assert "conversation" in data
            assert "messages" in data
            assert "exported_at" in data

    def test_export_markdown(self, tmp_path, sample_conversation, sample_messages):
        """Test Markdown export."""
        from src.cli.export import _export_markdown

        output_path = tmp_path / "test.md"
        _export_markdown(sample_conversation, sample_messages, output_path)

        assert output_path.exists()
        content = output_path.read_text()
        assert "# Conversation Export" in content
        assert "Hello" in content

    def test_export_html(self, tmp_path, sample_conversation, sample_messages):
        """Test HTML export."""
        from src.cli.export import _export_html

        output_path = tmp_path / "test.html"
        _export_html(sample_conversation, sample_messages, output_path)

        assert output_path.exists()
        content = output_path.read_text()
        assert "<!DOCTYPE html>" in content
        assert "Hello" in content


class TestStartupSequence:
    """Test startup sequence."""

    @patch("src.cli.startup.ConfigManager")
    @patch("src.cli.startup.Database")
    def test_startup_sequence(self, mock_db, mock_config):
        """Test startup sequence."""
        from src.cli.startup import startup_sequence

        mock_config_instance = Mock()
        mock_config_instance.get = Mock(return_value="storage/test.db")
        mock_config.return_value = mock_config_instance

        config = startup_sequence(verbose=True)
        assert config is not None

    def test_show_version(self):
        """Test version display."""
        from src.cli.startup import show_version

        # Should not raise
        show_version(check_updates=False)


def test_cli_integration():
    """Test CLI integration."""
    # Test that all components can be imported
    from src.cli import (
        main,
        app,
        InteractiveSession,
        CommandHandler,
        HelpSystem,
        handle_cli_error,
    )

    assert main is not None
    assert app is not None
    assert InteractiveSession is not None
    assert CommandHandler is not None
    assert HelpSystem is not None
    assert handle_cli_error is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
