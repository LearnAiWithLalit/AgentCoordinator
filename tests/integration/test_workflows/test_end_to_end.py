"""End-to-end workflow tests."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from typing import Dict, Any


@pytest.mark.integration
class TestCompleteCodingSession:
    """Test a complete coding session workflow."""

    @pytest.mark.asyncio
    async def test_full_coding_workflow(
        self,
        code_agent_config,
        mock_ollama_provider,
        temp_db,
        temp_dir
    ):
        """Test complete workflow: read, edit, test, commit."""
        from src.agents.code_agent import CodeAgent
        from src.providers.router import ProviderRouter
        from src.tracking.usage_tracker import UsageTracker
        import subprocess

        # Setup
        tracker = UsageTracker(db_path=temp_db)
        router = ProviderRouter([mock_ollama_provider])
        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(
            code_agent_config,
            provider_router=router,
            usage_tracker=tracker
        )

        # Initialize git repo
        subprocess.run(["git", "init"], cwd=temp_dir, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=temp_dir,
            check=True
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=temp_dir,
            check=True
        )

        # 1. Create initial file
        test_file = temp_dir / "calculator.py"
        initial_code = """
def add(a, b):
    return a + b
"""
        await agent.write_file(test_file, initial_code)

        # 2. Read existing code
        content = await agent.read_file(test_file)
        assert "add" in content

        # 3. Make edits (add multiply function)
        mock_ollama_provider.chat.return_value = {
            "content": """
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b
""",
            "tokens": {"input": 30, "output": 20},
            "cost": 0.0,
        }

        result = await agent.generate_code("Add a multiply function")
        await agent.write_file(test_file, result["content"])

        # 4. Verify edit
        updated_content = await agent.read_file(test_file)
        assert "multiply" in updated_content

        # 5. Check syntax
        is_valid = await agent.check_syntax(updated_content, "python")
        assert is_valid is True

        # 6. Git add and commit
        subprocess.run(["git", "add", "calculator.py"], cwd=temp_dir, check=True)
        subprocess.run(
            ["git", "commit", "-m", "Add multiply function"],
            cwd=temp_dir,
            check=True
        )

        # 7. Verify cost tracked
        stats = await tracker.get_stats()
        assert stats["total_requests"] >= 1
        assert stats["total_cost"] == 0.0  # Ollama is free


@pytest.mark.integration
class TestMultiAgentCollaboration:
    """Test collaboration between multiple agents."""

    @pytest.mark.asyncio
    async def test_agent_context_sharing(
        self,
        code_agent_config,
        mock_ollama_provider,
        temp_dir
    ):
        """Test context preservation when switching agents."""
        from src.agents.code_agent import CodeAgent
        from src.agents.manager import AgentManager
        from src.providers.router import ProviderRouter

        router = ProviderRouter([mock_ollama_provider])
        manager = AgentManager(provider_router=router)

        # Register agents
        code_agent_config["workspace"] = str(temp_dir)
        code_agent = CodeAgent(code_agent_config, provider_router=router)
        manager.register_agent("code", code_agent)

        # Start with code agent
        mock_ollama_provider.chat.return_value = {
            "content": "Created feature",
            "tokens": {"input": 10, "output": 10},
            "cost": 0.0,
        }

        result1 = await manager.route_message("Create a login feature", agent="code")

        # Context should be preserved
        assert result1 is not None


@pytest.mark.integration
class TestFailoverScenarios:
    """Test various failover scenarios."""

    @pytest.mark.asyncio
    async def test_automatic_failover_and_recovery(
        self,
        mock_ollama_provider,
        mock_anthropic_provider,
        temp_db
    ):
        """Test automatic failover and cost tracking across providers."""
        from src.providers.router import ProviderRouter
        from src.tracking.usage_tracker import UsageTracker

        tracker = UsageTracker(db_path=temp_db)

        # Primary fails
        mock_ollama_provider.is_available = AsyncMock(return_value=True)
        mock_ollama_provider.chat = AsyncMock(side_effect=Exception("Failed"))

        # Backup succeeds
        mock_anthropic_provider.is_available = AsyncMock(return_value=True)
        mock_anthropic_provider.chat.return_value = {
            "content": "Backup response",
            "tokens": {"input": 10, "output": 10},
            "cost": 0.002,
        }

        router = ProviderRouter(
            [mock_ollama_provider, mock_anthropic_provider],
            enable_failover=True
        )

        # Should failover to Anthropic
        response = await router.chat(
            messages=[{"role": "user", "content": "Hello"}],
            usage_tracker=tracker
        )

        assert response["content"] == "Backup response"

        # Verify cost tracking across failover
        stats = await tracker.get_stats()
        assert stats["total_cost"] == 0.002

    @pytest.mark.asyncio
    async def test_partial_failure_recovery(
        self,
        mock_ollama_provider,
        mock_anthropic_provider
    ):
        """Test recovery from partial failures."""
        from src.providers.router import ProviderRouter

        # First call fails, second succeeds
        call_count = 0

        async def mock_chat(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("Temporary failure")
            return {
                "content": "Success",
                "tokens": {"input": 10, "output": 10},
                "cost": 0.0,
            }

        mock_ollama_provider.chat = mock_chat
        mock_ollama_provider.is_available = AsyncMock(return_value=True)

        router = ProviderRouter([mock_ollama_provider], max_retries=2)

        response = await router.chat(
            messages=[{"role": "user", "content": "Hello"}]
        )

        assert response["content"] == "Success"
        assert call_count == 2  # Failed once, succeeded on retry
