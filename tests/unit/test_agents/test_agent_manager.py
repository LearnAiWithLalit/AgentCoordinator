"""Tests for agent manager and routing."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from typing import Dict, Any


@pytest.mark.unit
class TestAgentManager:
    """Test agent manager functionality."""

    @pytest.mark.asyncio
    async def test_register_agent(self):
        """Test registering an agent."""
        from src.agents.manager import AgentManager

        manager = AgentManager()

        # Create mock agent
        mock_agent = MagicMock()
        mock_agent.name = "test_agent"

        manager.register_agent("test", mock_agent)
        assert "test" in manager.agents

    @pytest.mark.asyncio
    async def test_agent_selection(self):
        """Test selecting the right agent."""
        from src.agents.manager import AgentManager

        manager = AgentManager()

        # Register mock agents
        code_agent = MagicMock()
        code_agent.name = "code"
        chat_agent = MagicMock()
        chat_agent.name = "chat"

        manager.register_agent("code", code_agent)
        manager.register_agent("chat", chat_agent)

        # Select by name
        agent = manager.get_agent("code")
        assert agent.name == "code"

    @pytest.mark.asyncio
    async def test_intent_based_routing(self):
        """Test routing based on user intent."""
        from src.agents.manager import AgentManager
        from src.agents.classifier import IntentClassifier

        manager = AgentManager()
        classifier = IntentClassifier()

        # Register agents
        code_agent = MagicMock()
        code_agent.name = "code"
        manager.register_agent("code", code_agent)

        # Classify intent
        intent = await classifier.classify("Fix the bug in main.py")
        assert intent == "code"

    @pytest.mark.asyncio
    async def test_context_preservation(self):
        """Test context preservation across agent switches."""
        from src.agents.manager import AgentManager
        from src.agents.context import ConversationContext

        manager = AgentManager()
        context = ConversationContext()

        # Add context
        context.add_message("user", "Hello")
        context.add_message("assistant", "Hi there!")

        # Context should be preserved
        messages = context.get_messages()
        assert len(messages) == 2


@pytest.mark.unit
class TestAgentRouter:
    """Test agent routing logic."""

    @pytest.mark.asyncio
    async def test_route_to_code_agent(self):
        """Test routing code-related queries to code agent."""
        from src.agents.router import AgentRouter

        router = AgentRouter()

        # Code-related query
        agent_type = await router.route("Fix the authentication bug")
        assert agent_type == "code"

    @pytest.mark.asyncio
    async def test_route_to_chat_agent(self):
        """Test routing conversational queries to chat agent."""
        from src.agents.router import AgentRouter

        router = AgentRouter()

        # Conversational query
        agent_type = await router.route("How are you today?")
        assert agent_type == "chat"

    @pytest.mark.asyncio
    async def test_route_to_memory_agent(self):
        """Test routing memory-related queries to memory agent."""
        from src.agents.router import AgentRouter

        router = AgentRouter()

        # Memory query
        agent_type = await router.route("Remember this for later")
        assert agent_type == "memory"
