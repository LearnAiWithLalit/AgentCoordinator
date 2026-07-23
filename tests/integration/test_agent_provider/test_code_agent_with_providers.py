"""Integration tests for agent-provider interactions."""

import pytest
from unittest.mock import AsyncMock, patch
from typing import Dict, Any


@pytest.mark.integration
class TestCodeAgentWithProviders:
    """Test code agent working with different providers."""

    @pytest.mark.asyncio
    async def test_code_generation_with_ollama(
        self,
        code_agent_config,
        mock_ollama_provider,
        temp_dir
    ):
        """Test code generation using Ollama provider."""
        from src.agents.code_agent import CodeAgent
        from src.providers.router import ProviderRouter

        # Setup
        router = ProviderRouter([mock_ollama_provider])
        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(code_agent_config, provider_router=router)

        # Generate code
        mock_ollama_provider.chat.return_value = {
            "content": "def hello():\n    print('Hello, World!')",
            "tokens": {"input": 20, "output": 15},
            "cost": 0.0,
        }

        result = await agent.generate_code("Create a hello function")

        assert "hello" in result["content"]
        assert result["cost"] == 0.0
        assert mock_ollama_provider.chat.called

    @pytest.mark.asyncio
    async def test_failover_during_code_generation(
        self,
        code_agent_config,
        mock_ollama_provider,
        mock_anthropic_provider,
        temp_dir
    ):
        """Test failover when primary provider fails during code generation."""
        from src.agents.code_agent import CodeAgent
        from src.providers.router import ProviderRouter

        # Ollama fails, should failover to Anthropic
        mock_ollama_provider.is_available = AsyncMock(return_value=True)
        mock_ollama_provider.chat = AsyncMock(side_effect=Exception("Connection failed"))

        mock_anthropic_provider.is_available = AsyncMock(return_value=True)
        mock_anthropic_provider.chat.return_value = {
            "content": "def hello():\n    return 'Hello from Claude'",
            "tokens": {"input": 20, "output": 15},
            "cost": 0.003,
        }

        router = ProviderRouter(
            [mock_ollama_provider, mock_anthropic_provider],
            enable_failover=True
        )
        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(code_agent_config, provider_router=router)

        result = await agent.generate_code("Create a hello function")

        # Should have used Anthropic after Ollama failed
        assert result["content"] is not None
        assert result["cost"] > 0  # Anthropic has cost
        assert mock_anthropic_provider.chat.called

    @pytest.mark.asyncio
    async def test_cost_tracking_per_operation(
        self,
        code_agent_config,
        mock_anthropic_provider,
        temp_db,
        temp_dir
    ):
        """Test cost tracking for each code operation."""
        from src.agents.code_agent import CodeAgent
        from src.providers.router import ProviderRouter
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        router = ProviderRouter([mock_anthropic_provider])

        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(
            code_agent_config,
            provider_router=router,
            usage_tracker=tracker
        )

        mock_anthropic_provider.chat.return_value = {
            "content": "def add(a, b): return a + b",
            "tokens": {"input": 15, "output": 10},
            "cost": 0.002,
        }

        # Generate code
        await agent.generate_code("Create an add function")

        # Check tracking
        stats = await tracker.get_stats()
        assert stats["total_requests"] >= 1
        assert stats["total_cost"] >= 0.002

    @pytest.mark.asyncio
    async def test_multiple_operations_cost_accumulation(
        self,
        code_agent_config,
        mock_anthropic_provider,
        temp_db,
        temp_dir
    ):
        """Test cost accumulation across multiple operations."""
        from src.agents.code_agent import CodeAgent
        from src.providers.router import ProviderRouter
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)
        router = ProviderRouter([mock_anthropic_provider])

        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(
            code_agent_config,
            provider_router=router,
            usage_tracker=tracker
        )

        mock_anthropic_provider.chat.return_value = {
            "content": "Generated code",
            "tokens": {"input": 10, "output": 10},
            "cost": 0.001,
        }

        # Perform multiple operations
        operations = 5
        for i in range(operations):
            await agent.generate_code(f"Operation {i}")

        # Check total cost
        stats = await tracker.get_stats()
        assert stats["total_requests"] == operations
        assert abs(stats["total_cost"] - (0.001 * operations)) < 0.0001
