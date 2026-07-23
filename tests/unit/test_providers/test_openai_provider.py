"""Tests for OpenAI provider."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from typing import Dict, Any


@pytest.mark.unit
class TestOpenAIProvider:
    """Test OpenAI provider implementation."""

    @pytest.fixture
    def openai_config(self) -> Dict[str, Any]:
        """OpenAI configuration for testing."""
        return {
            "api_key": "test-api-key",
            "default_model": "gpt-4",
            "timeout": 30,
        }

    @pytest.mark.asyncio
    async def test_provider_initialization(self, openai_config):
        """Test OpenAI provider initialization."""
        from src.providers.openai import OpenAIProvider

        provider = OpenAIProvider(openai_config)
        assert provider.name == "openai"
        assert provider.default_model == "gpt-4"

    @pytest.mark.asyncio
    async def test_api_key_validation(self):
        """Test API key validation."""
        from src.providers.openai import OpenAIProvider

        with pytest.raises(ValueError):
            OpenAIProvider({"api_key": ""})

    @pytest.mark.asyncio
    async def test_chat_completion(self, openai_config, mock_openai_response):
        """Test chat completion."""
        from src.providers.openai import OpenAIProvider

        with patch('openai.AsyncOpenAI') as mock_client:
            mock_completions = AsyncMock()
            mock_completions.create.return_value = MagicMock(**mock_openai_response)
            mock_client.return_value.chat = MagicMock(completions=mock_completions)

            provider = OpenAIProvider(openai_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="gpt-4"
            )

            assert "content" in response
            assert "tokens" in response
            assert "cost" in response
            assert response["cost"] > 0

    @pytest.mark.asyncio
    async def test_tiktoken_token_counting(self, openai_config):
        """Test token counting using tiktoken."""
        from src.providers.openai import OpenAIProvider

        provider = OpenAIProvider(openai_config)

        # Test token counting
        text = "Hello, how are you?"
        tokens = provider._count_tokens(text, "gpt-4")

        assert tokens > 0
        assert isinstance(tokens, int)

    @pytest.mark.asyncio
    async def test_different_models(self, openai_config):
        """Test different OpenAI models."""
        from src.providers.openai import OpenAIProvider

        provider = OpenAIProvider(openai_config)

        models = ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"]

        for model in models:
            pricing = provider._get_model_pricing(model)
            assert pricing is not None
            assert "input" in pricing
            assert "output" in pricing

    @pytest.mark.asyncio
    async def test_streaming_response(self, openai_config):
        """Test streaming chat completion."""
        from src.providers.openai import OpenAIProvider

        mock_chunks = [
            MagicMock(choices=[MagicMock(delta=MagicMock(content="Hello"))]),
            MagicMock(choices=[MagicMock(delta=MagicMock(content=" world"))]),
            MagicMock(choices=[MagicMock(delta=MagicMock(content=None))]),
        ]

        with patch('openai.AsyncOpenAI') as mock_client:
            mock_completions = AsyncMock()
            mock_stream = AsyncMock()
            mock_stream.__aiter__.return_value = mock_chunks
            mock_completions.create.return_value = mock_stream
            mock_client.return_value.chat = MagicMock(completions=mock_completions)

            provider = OpenAIProvider(openai_config)
            chunks = []

            async for chunk in provider.chat_stream(
                messages=[{"role": "user", "content": "Hello"}],
                model="gpt-4"
            ):
                chunks.append(chunk)

            assert len(chunks) > 0

    @pytest.mark.asyncio
    async def test_cost_calculation(self, openai_config, mock_openai_response):
        """Test accurate cost calculation."""
        from src.providers.openai import OpenAIProvider

        with patch('openai.AsyncOpenAI') as mock_client:
            mock_completions = AsyncMock()
            mock_completions.create.return_value = MagicMock(**mock_openai_response)
            mock_client.return_value.chat = MagicMock(completions=mock_completions)

            provider = OpenAIProvider(openai_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="gpt-4"
            )

            # Verify cost calculation
            assert response["cost"] > 0
            assert response["tokens"]["input"] == 10
            assert response["tokens"]["output"] == 20
