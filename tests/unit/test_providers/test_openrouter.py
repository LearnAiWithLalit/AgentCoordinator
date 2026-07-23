"""Unit tests for OpenRouter provider."""

import asyncio
import pytest
from unittest.mock import AsyncMock, Mock, patch
from src.providers.openrouter import OpenRouterProvider, ModelInfo


@pytest.fixture
def openrouter_config():
    """OpenRouter provider configuration."""
    return {
        "api_key": "test-api-key",
        "default_model": "anthropic/claude-3.5-sonnet",
        "site_url": "https://test.com",
        "site_name": "Test App",
    }


@pytest.fixture
def openrouter_provider(openrouter_config):
    """Create OpenRouter provider instance."""
    return OpenRouterProvider(openrouter_config)


@pytest.fixture
def sample_model_data():
    """Sample model data from API."""
    return {
        "id": "anthropic/claude-3.5-sonnet",
        "name": "Claude 3.5 Sonnet",
        "description": "Balanced model",
        "context_length": 200000,
        "pricing": {
            "prompt": "0.000003",
            "completion": "0.000015",
        },
        "top_provider": {},
        "architecture": {},
    }


class TestModelInfo:
    """Tests for ModelInfo class."""

    def test_model_info_initialization(self, sample_model_data):
        """Test ModelInfo initialization."""
        model = ModelInfo(sample_model_data)

        assert model.id == "anthropic/claude-3.5-sonnet"
        assert model.name == "Claude 3.5 Sonnet"
        assert model.context_length == 200000
        assert model.price_input == 0.000003
        assert model.price_output == 0.000015

    def test_get_provider_name(self, sample_model_data):
        """Test extracting provider name."""
        model = ModelInfo(sample_model_data)
        assert model.get_provider_name() == "anthropic"

    def test_get_model_name(self, sample_model_data):
        """Test extracting model name."""
        model = ModelInfo(sample_model_data)
        assert model.get_model_name() == "claude-3.5-sonnet"

    def test_to_dict(self, sample_model_data):
        """Test conversion to dictionary."""
        model = ModelInfo(sample_model_data)
        data = model.to_dict()

        assert data["id"] == "anthropic/claude-3.5-sonnet"
        assert data["provider"] == "anthropic"
        assert data["price_input"] == 0.000003


class TestOpenRouterProvider:
    """Tests for OpenRouterProvider."""

    def test_initialization(self, openrouter_config):
        """Test provider initialization."""
        provider = OpenRouterProvider(openrouter_config)

        assert provider.api_key == "test-api-key"
        assert provider.default_model == "anthropic/claude-3.5-sonnet"
        assert provider.name == "openrouter"

    def test_initialization_without_api_key(self):
        """Test initialization fails without API key."""
        with pytest.raises(ValueError, match="OpenRouter API key is required"):
            OpenRouterProvider({})

    def test_get_headers(self, openrouter_provider):
        """Test headers generation."""
        headers = openrouter_provider._get_headers()

        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-api-key"
        assert headers["HTTP-Referer"] == "https://test.com"
        assert headers["X-Title"] == "Test App"

    @pytest.mark.asyncio
    async def test_get_available_models(self, openrouter_provider, sample_model_data):
        """Test fetching available models."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "data": [sample_model_data]
        })

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response

            models = await openrouter_provider.get_available_models()

            assert len(models) == 1
            assert models[0].id == "anthropic/claude-3.5-sonnet"

    @pytest.mark.asyncio
    async def test_get_available_models_with_cache(self, openrouter_provider, sample_model_data):
        """Test model caching."""
        # First call
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "data": [sample_model_data]
        })

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response

            models1 = await openrouter_provider.get_available_models()

            # Second call should use cache
            models2 = await openrouter_provider.get_available_models()

            assert models1 == models2
            # Should only make one API call
            assert mock_session.call_count == 1

    @pytest.mark.asyncio
    async def test_get_model_info(self, openrouter_provider, sample_model_data):
        """Test getting specific model info."""
        openrouter_provider._models_cache = [ModelInfo(sample_model_data)]

        model = await openrouter_provider.get_model_info("anthropic/claude-3.5-sonnet")

        assert model is not None
        assert model.id == "anthropic/claude-3.5-sonnet"

    @pytest.mark.asyncio
    async def test_get_model_pricing(self, openrouter_provider, sample_model_data):
        """Test getting model pricing."""
        openrouter_provider._models_cache = [ModelInfo(sample_model_data)]

        pricing = await openrouter_provider.get_model_pricing("anthropic/claude-3.5-sonnet")

        assert pricing["input"] == 0.000003
        assert pricing["output"] == 0.000015

    @pytest.mark.asyncio
    async def test_chat(self, openrouter_provider):
        """Test chat completion."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "choices": [{
                "message": {"content": "Hello!"},
                "finish_reason": "stop",
            }],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
            },
            "model": "anthropic/claude-3.5-sonnet",
        })

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response

            messages = [{"role": "user", "content": "Hi"}]
            response = await openrouter_provider.chat(messages)

            assert response.content == "Hello!"
            assert response.tokens_used == 15
            assert response.model == "anthropic/claude-3.5-sonnet"

    @pytest.mark.asyncio
    async def test_chat_authentication_error(self, openrouter_provider):
        """Test chat with authentication error."""
        mock_response = Mock()
        mock_response.status = 401
        mock_response.text = AsyncMock(return_value="Unauthorized")

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response

            messages = [{"role": "user", "content": "Hi"}]

            with pytest.raises(Exception):  # ProviderError
                await openrouter_provider.chat(messages)

    @pytest.mark.asyncio
    async def test_stream_chat(self, openrouter_provider):
        """Test streaming chat."""
        # Mock streaming response
        mock_lines = [
            b'data: {"choices":[{"delta":{"content":"Hello"}}]}\n',
            b'data: {"choices":[{"delta":{"content":" world"}}]}\n',
            b'data: {"choices":[{"delta":{},"finish_reason":"stop"}],"usage":{"prompt_tokens":10,"completion_tokens":5}}\n',
            b'data: [DONE]\n',
        ]

        mock_response = Mock()
        mock_response.status = 200
        mock_response.content.__aiter__ = lambda _: iter(mock_lines)

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response

            messages = [{"role": "user", "content": "Hi"}]
            chunks = []

            async for chunk in openrouter_provider.stream_chat(messages):
                chunks.append(chunk)

            # Should have content chunks plus final metadata
            assert len(chunks) >= 2
            assert any("Hello" in c.content for c in chunks)

    @pytest.mark.asyncio
    async def test_count_tokens(self, openrouter_provider):
        """Test token counting."""
        messages = [
            {"role": "user", "content": "This is a test message"}
        ]

        count = await openrouter_provider.count_tokens(messages)

        # Rough estimate: ~4 chars per token
        assert count > 0
        assert count < len("This is a test message")

    @pytest.mark.asyncio
    async def test_get_models(self, openrouter_provider, sample_model_data):
        """Test getting model list."""
        openrouter_provider._models_cache = [ModelInfo(sample_model_data)]

        models = await openrouter_provider.get_models()

        assert len(models) == 1
        assert "anthropic/claude-3.5-sonnet" in models

    @pytest.mark.asyncio
    async def test_health_check(self, openrouter_provider):
        """Test health check."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"data": []})

        with patch("aiohttp.ClientSession") as mock_session:
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response

            is_healthy = await openrouter_provider.health_check()

            assert is_healthy is True
            assert openrouter_provider._healthy is True

    @pytest.mark.asyncio
    async def test_calculate_cost(self, openrouter_provider, sample_model_data):
        """Test cost calculation."""
        openrouter_provider._models_cache = [ModelInfo(sample_model_data)]

        cost = await openrouter_provider._calculate_cost(
            "anthropic/claude-3.5-sonnet",
            1000,  # input tokens
            500,   # output tokens
        )

        expected_cost = (1000 * 0.000003) + (500 * 0.000015)
        assert abs(cost - expected_cost) < 0.000001


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
