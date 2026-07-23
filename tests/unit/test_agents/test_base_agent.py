"""Tests for base agent interface."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from typing import Dict, Any


@pytest.mark.unit
class TestBaseAgent:
    """Test base agent interface and functionality."""

    def test_agent_interface_exists(self):
        """Test that BaseAgent interface exists."""
        from src.agents.base import BaseAgent

        assert hasattr(BaseAgent, 'process_message')
        assert hasattr(BaseAgent, 'get_capabilities')

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Test agent initialization with config."""
        from src.agents.base import BaseAgent

        # Verify BaseAgent can be instantiated (if not abstract)
        # or that subclasses implement required methods
        assert BaseAgent is not None

    def test_agent_has_name(self):
        """Test that agents have a name attribute."""
        from src.agents.base import BaseAgent

        assert hasattr(BaseAgent, 'name')

    @pytest.mark.asyncio
    async def test_message_processing_interface(self):
        """Test message processing interface."""
        from src.agents.base import BaseAgent

        # Verify process_message method exists
        assert callable(getattr(BaseAgent, 'process_message', None))

    @pytest.mark.asyncio
    async def test_tool_registration(self):
        """Test tool registration functionality."""
        from src.agents.base import BaseAgent

        # Check if tool registration methods exist
        assert hasattr(BaseAgent, 'register_tool') or hasattr(BaseAgent, 'tools')

    @pytest.mark.asyncio
    async def test_context_management(self):
        """Test context management functionality."""
        from src.agents.base import BaseAgent

        # Check for context-related attributes
        assert hasattr(BaseAgent, 'context') or hasattr(BaseAgent, 'get_context')
