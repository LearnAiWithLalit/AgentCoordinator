"""Tests for provider router."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from typing import Dict, Any, List


@pytest.mark.unit
class TestProviderRouter:
    """Test provider router implementation."""

    @pytest.mark.asyncio
    async def test_router_initialization(
        self,
        mock_ollama_provider,
        mock_anthropic_provider,
        mock_openai_provider
    ):
        """Test router initialization with multiple providers."""
        from src.providers.router import ProviderRouter

        providers = [
            mock_ollama_provider,
            mock_anthropic_provider,
            mock_openai_provider,
        ]

        router = ProviderRouter(providers)
        assert len(router.providers) == 3

    @pytest.mark.asyncio
    async def test_select_provider_by_name(
        self,
        mock_ollama_provider,
        mock_anthropic_provider
    ):
        """Test selecting provider by name."""
        from src.providers.router import ProviderRouter

        providers = [mock_ollama_provider, mock_anthropic_provider]
        router = ProviderRouter(providers)

        provider = await router.select_provider(provider_name="ollama")
        assert provider.name == "ollama"

    @pytest.mark.asyncio
    async def test_automatic_provider_selection(
        self,
        mock_ollama_provider,
        mock_anthropic_provider
    ):
        """Test automatic provider selection based on availability."""
        from src.providers.router import ProviderRouter

        # Ollama not available, should select Anthropic
        mock_ollama_provider.is_available = AsyncMock(return_value=False)
        mock_anthropic_provider.is_available = AsyncMock(return_value=True)

        providers = [mock_ollama_provider, mock_anthropic_provider]
        router = ProviderRouter(providers)

        provider = await router.select_provider()
        assert provider.name == "anthropic"

    @pytest.mark.asyncio
    async def test_failover_logic(
        self,
        mock_ollama_provider,
        mock_anthropic_provider,
        mock_openai_provider
    ):
        """Test failover when primary provider fails."""
        from src.providers.router import ProviderRouter

        # Primary fails, should failover to next
        mock_ollama_provider.chat = AsyncMock(side_effect=Exception("Connection failed"))
        mock_anthropic_provider.chat = AsyncMock(return_value={
            "content": "Failover response",
            "tokens": {"input": 10, "output": 20},
            "cost": 0.003,
        })

        providers = [mock_ollama_provider, mock_anthropic_provider, mock_openai_provider]
        router = ProviderRouter(providers, enable_failover=True)

        response = await router.chat(
            messages=[{"role": "user", "content": "Hello"}]
        )

        assert response["content"] == "Failover response"
        assert mock_anthropic_provider.chat.called

    @pytest.mark.asyncio
    async def test_provider_health_check(
        self,
        mock_ollama_provider,
        mock_anthropic_provider
    ):
        """Test health checking of providers."""
        from src.providers.router import ProviderRouter

        mock_ollama_provider.is_available = AsyncMock(return_value=True)
        mock_anthropic_provider.is_available = AsyncMock(return_value=True)

        providers = [mock_ollama_provider, mock_anthropic_provider]
        router = ProviderRouter(providers)

        healthy = await router.check_health()

        assert "ollama" in healthy
        assert "anthropic" in healthy
        assert healthy["ollama"] is True
        assert healthy["anthropic"] is True

    @pytest.mark.asyncio
    async def test_cost_based_routing(
        self,
        mock_ollama_provider,
        mock_anthropic_provider
    ):
        """Test routing based on cost optimization."""
        from src.providers.router import ProviderRouter

        # Ollama is free, should be preferred for cost optimization
        mock_ollama_provider.is_available = AsyncMock(return_value=True)
        mock_anthropic_provider.is_available = AsyncMock(return_value=True)

        providers = [mock_ollama_provider, mock_anthropic_provider]
        router = ProviderRouter(providers, strategy="cost_optimized")

        provider = await router.select_provider()
        assert provider.name == "ollama"  # Free provider

    @pytest.mark.asyncio
    async def test_mode_based_routing(self, test_config):
        """Test routing based on operation mode."""
        from src.providers.router import ProviderRouter

        # In offline mode, should prefer local providers
        router = ProviderRouter([], mode="offline")

        # Verify mode is set
        assert router.mode == "offline"

    @pytest.mark.asyncio
    async def test_no_available_providers(self, mock_ollama_provider):
        """Test handling when no providers are available."""
        from src.providers.router import ProviderRouter

        mock_ollama_provider.is_available = AsyncMock(return_value=False)

        router = ProviderRouter([mock_ollama_provider])

        with pytest.raises(Exception):  # Should raise error
            await router.select_provider()
