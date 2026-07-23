"""Tests for Ollama provider."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any


@pytest.mark.unit
class TestOllamaProvider:
    """Test Ollama provider implementation."""

    @pytest.fixture
    def ollama_config(self) -> Dict[str, Any]:
        """Ollama configuration for testing."""
        return {
            "base_url": "http://localhost:11434",
            "default_model": "hermes3",
            "timeout": 30,
        }

    @pytest.mark.asyncio
    async def test_provider_initialization(self, ollama_config):
        """Test Ollama provider initialization."""
        from src.providers.ollama import OllamaProvider

        provider = OllamaProvider(ollama_config)
        assert provider.name == "ollama"
        assert provider.base_url == "http://localhost:11434"
        assert provider.default_model == "hermes3"

    @pytest.mark.asyncio
    async def test_is_available_success(self, ollama_config):
        """Test availability check when Ollama is running."""
        from src.providers.ollama import OllamaProvider

        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_get.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)
            available = await provider.is_available()
            assert available is True

    @pytest.mark.asyncio
    async def test_is_available_failure(self, ollama_config):
        """Test availability check when Ollama is not running."""
        from src.providers.ollama import OllamaProvider

        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_get.side_effect = Exception("Connection refused")

            provider = OllamaProvider(ollama_config)
            available = await provider.is_available()
            assert available is False

    @pytest.mark.asyncio
    async def test_list_models(self, ollama_config, mock_ollama_response):
        """Test listing available models."""
        from src.providers.ollama import OllamaProvider

        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json.return_value = {
                "models": [
                    {"name": "hermes3"},
                    {"name": "llama3"},
                ]
            }
            mock_get.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)
            models = await provider.list_models()

            assert isinstance(models, list)
            assert "hermes3" in models
            assert "llama3" in models

    @pytest.mark.asyncio
    async def test_chat_completion(self, ollama_config, mock_ollama_response):
        """Test chat completion."""
        from src.providers.ollama import OllamaProvider

        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json.return_value = mock_ollama_response
            mock_post.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="hermes3"
            )

            assert "content" in response
            assert "tokens" in response
            assert response["cost"] == 0.0  # Ollama is free

    @pytest.mark.asyncio
    async def test_streaming_response(self, ollama_config):
        """Test streaming chat completion."""
        from src.providers.ollama import OllamaProvider

        mock_chunks = [
            b'{"message": {"content": "Hello"}}\n',
            b'{"message": {"content": " world"}}\n',
            b'{"done": true}\n',
        ]

        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.content.iter_any.return_value = mock_chunks
            mock_post.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)
            chunks = []

            async for chunk in provider.chat_stream(
                messages=[{"role": "user", "content": "Hello"}],
                model="hermes3"
            ):
                chunks.append(chunk)

            assert len(chunks) > 0

    @pytest.mark.asyncio
    async def test_error_handling_invalid_model(self, ollama_config):
        """Test error handling for invalid model."""
        from src.providers.ollama import OllamaProvider
        from src.providers.base import ProviderError

        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 404
            mock_response.text.return_value = "Model not found"
            mock_post.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)

            with pytest.raises(ProviderError):
                await provider.chat(
                    messages=[{"role": "user", "content": "Hello"}],
                    model="nonexistent-model"
                )

    @pytest.mark.asyncio
    async def test_timeout_handling(self, ollama_config):
        """Test timeout handling."""
        from src.providers.ollama import OllamaProvider
        import asyncio

        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_post.side_effect = asyncio.TimeoutError()

            provider = OllamaProvider(ollama_config)

            with pytest.raises(Exception):  # Should handle timeout
                await provider.chat(
                    messages=[{"role": "user", "content": "Hello"}],
                    model="hermes3"
                )

    @pytest.mark.asyncio
    async def test_token_counting(self, ollama_config, mock_ollama_response):
        """Test token counting from response."""
        from src.providers.ollama import OllamaProvider

        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json.return_value = mock_ollama_response
            mock_post.return_value.__aenter__.return_value = mock_response

            provider = OllamaProvider(ollama_config)
            response = await provider.chat(
                messages=[{"role": "user", "content": "Hello"}],
                model="hermes3"
            )

            assert "tokens" in response
            assert response["tokens"]["input"] > 0
            assert response["tokens"]["output"] > 0
