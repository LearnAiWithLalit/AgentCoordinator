"""Tests for Anthropic provider."""

import pytest
from unittest.mock import AsyncMock, patch
from typing import Dict, Any


@pytest.mark.unit
class TestAnthropicProvider:
    """Test Anthropic provider implementation."""

    @pytest.fixture
    def anthropic_config(self) -> Dict[str, Any]:
        """Anthropic configuration for testing."""
        return {
            "api_key": "test-api-key",
            "default_model": "claude-3-5-sonnet-20241022",
            "timeout": 30,
        }

    @pytest.mark.asyncio
    async def test_provider_initialization(self, anthropic_config):
        """Test Anthropic provider initialization."""
        from src.providers.anthropic import AnthropicProvider

        provider = AnthropicProvider(anthropic_config)
        assert provider.name == "anthropic"
        assert provider.default_model == "claude-3-5-sonnet-20241022"

    @pytest.mark.asyncio
    async def test_api_key_validation(self):
        """Test API key validation."""
        from src.providers.anthropic import AnthropicProvider

        with pytest.raises(ValueError):
            AnthropicProvider({"api_key": ""})

    @pytest.mark.asyncio
    async def test_is_available_with_valid_key(self, anthropic_config):
        """Test availability check with valid API key."""
        from src.providers.anthropic import AnthropicProvider

        provider = AnthropicProvider(anthropic_config)
        # With API key configured, should be available
        available = await provider.is_available()
        assert available is True

    @pytest.mark.asyncio
    async def test_chat_completion(self, anthropic_config, mock_anthropic_response):
        """Test chat completion."""
        from src.providers.anthropic import AnthropicProvider

        with patch('anthropic.AsyncAnthropic') as mock_client:
            mock_messages = AsyncMock()
            mock_messages.create.return_value = mock_anthropic_response
            mock_client.return_value.messages = mock_messages

            provider = AnthropicProvider(anthropic_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-3-5-sonnet-20241022"
            )

            assert "content" in response
            assert "tokens" in response
            assert "cost" in response
            assert response["cost"] > 0  # Anthropic has cost

    @pytest.mark.asyncio
    async def test_token_counting(self, anthropic_config, mock_anthropic_response):
        """Test token counting from Anthropic response."""
        from src.providers.anthropic import AnthropicProvider

        with patch('anthropic.AsyncAnthropic') as mock_client:
            mock_messages = AsyncMock()
            mock_messages.create.return_value = mock_anthropic_response
            mock_client.return_value.messages = mock_messages

            provider = AnthropicProvider(anthropic_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-3-5-sonnet-20241022"
            )

            assert response["tokens"]["input"] == 10
            assert response["tokens"]["output"] == 20
            assert response["tokens"]["total"] == 30

    @pytest.mark.asyncio
    async def test_cost_calculation(self, anthropic_config, mock_anthropic_response):
        """Test cost calculation for Anthropic."""
        from src.providers.anthropic import AnthropicProvider

        with patch('anthropic.AsyncAnthropic') as mock_client:
            mock_messages = AsyncMock()
            mock_messages.create.return_value = mock_anthropic_response
            mock_client.return_value.messages = mock_messages

            provider = AnthropicProvider(anthropic_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-3-5-sonnet-20241022"
            )

            # Cost should be calculated based on tokens
            assert response["cost"] > 0
            assert isinstance(response["cost"], float)

    @pytest.mark.asyncio
    async def test_streaming_response(self, anthropic_config):
        """Test streaming chat completion."""
        from src.providers.anthropic import AnthropicProvider

        mock_stream = AsyncMock()
        mock_stream.__aiter__.return_value = [
            {"type": "content_block_delta", "delta": {"text": "Hello"}},
            {"type": "content_block_delta", "delta": {"text": " world"}},
            {"type": "message_stop"},
        ]

        with patch('anthropic.AsyncAnthropic') as mock_client:
            mock_messages = AsyncMock()
            mock_messages.create.return_value = mock_stream
            mock_client.return_value.messages = mock_messages

            provider = AnthropicProvider(anthropic_config)
            chunks = []

            async for chunk in provider.chat_stream(
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-3-5-sonnet-20241022"
            ):
                chunks.append(chunk)

            assert len(chunks) > 0

    @pytest.mark.asyncio
    async def test_rate_limit_handling(self, anthropic_config):
        """Test rate limit error handling."""
        from src.providers.anthropic import AnthropicProvider
        from anthropic import RateLimitError

        with patch('anthropic.AsyncAnthropic') as mock_client:
            mock_messages = AsyncMock()
            mock_messages.create.side_effect = RateLimitError("Rate limit exceeded")
            mock_client.return_value.messages = mock_messages

            provider = AnthropicProvider(anthropic_config)

            with pytest.raises(Exception):  # Should handle rate limit
                await provider.chat(
                    messages=[{"role": "user", "content": "Hello"}],
                    model="claude-3-5-sonnet-20241022"
                )

    @pytest.mark.asyncio
    async def test_model_selection(self, anthropic_config):
        """Test different model selection."""
        from src.providers.anthropic import AnthropicProvider

        provider = AnthropicProvider(anthropic_config)

        # Test different models
        models = [
            "claude-3-5-sonnet-20241022",
            "claude-3-opus-20240229",
            "claude-3-haiku-20240307",
        ]

        for model in models:
            assert provider._get_model_pricing(model) is not None
