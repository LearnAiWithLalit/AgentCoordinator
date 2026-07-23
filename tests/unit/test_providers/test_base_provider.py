"""Tests for base provider interface."""

import pytest
from typing import Dict, Any, List, AsyncIterator


@pytest.mark.unit
class TestBaseProvider:
    """Test base provider interface and abstract methods."""

    def test_provider_interface_exists(self):
        """Test that BaseProvider interface exists."""
        from src.providers.base import BaseProvider

        assert hasattr(BaseProvider, 'chat')
        assert hasattr(BaseProvider, 'chat_stream')
        assert hasattr(BaseProvider, 'is_available')
        assert hasattr(BaseProvider, 'get_model_info')

    def test_provider_has_required_attributes(self):
        """Test provider has required attributes."""
        from src.providers.base import BaseProvider

        # Check that BaseProvider defines the interface
        assert hasattr(BaseProvider, 'name')

    @pytest.mark.asyncio
    async def test_chat_interface(self):
        """Test chat method interface."""
        from src.providers.base import BaseProvider

        # Verify the method signature exists
        assert callable(getattr(BaseProvider, 'chat', None))

    @pytest.mark.asyncio
    async def test_stream_interface(self):
        """Test streaming interface."""
        from src.providers.base import BaseProvider

        # Verify the method signature exists
        assert callable(getattr(BaseProvider, 'chat_stream', None))

    def test_response_format(self, mock_llm_response):
        """Test expected response format."""
        response = mock_llm_response("Test response")

        # Verify response has required fields
        assert "content" in response
        assert "tokens" in response
        assert "cost" in response
        assert "model" in response

        # Verify tokens structure
        assert "input" in response["tokens"]
        assert "output" in response["tokens"]
        assert "total" in response["tokens"]

    def test_error_handling_structure(self):
        """Test that providers should handle errors properly."""
        from src.providers.base import ProviderError

        # Verify error class exists
        assert issubclass(ProviderError, Exception)
