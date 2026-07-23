"""Build configured provider routers for all application interfaces."""

from ..config.manager import ConfigManager
from ..config.settings import Settings
from .anthropic import AnthropicProvider
from .ollama import OllamaProvider
from .omniroute import OmnirouteProvider
from .openai import OpenAIProvider
from .router import ProviderRouter, RoutingMode


def _has_configured_key(api_key: str | None) -> bool:
    """Return whether an API key is a real value rather than an env placeholder."""
    return bool(api_key and not api_key.startswith("${"))


def build_provider_router(config: ConfigManager) -> ProviderRouter:
    """Create a provider router from the active configuration."""
    if not config.settings:
        config.load()

    settings: Settings = config.settings  # type: ignore[union-attr]
    providers = []

    if settings.ollama.enabled:
        providers.append(
            OllamaProvider(
                {
                    "endpoint": settings.ollama.endpoint,
                    "default_model": settings.ollama.default_model,
                }
            )
        )

    if settings.anthropic.enabled and _has_configured_key(settings.anthropic.api_key):
        providers.append(
            AnthropicProvider(
                {
                    "api_key": settings.anthropic.api_key,
                    "default_model": settings.anthropic.default_model,
                }
            )
        )

    if settings.openai.enabled and _has_configured_key(settings.openai.api_key):
        providers.append(
            OpenAIProvider(
                {
                    "api_key": settings.openai.api_key,
                    "default_model": settings.openai.default_model,
                }
            )
        )

    if settings.omniroute.enabled and _has_configured_key(settings.omniroute.api_key):
        providers.append(
            OmnirouteProvider(
                {
                    "api_key": settings.omniroute.api_key,
                    "endpoint": settings.omniroute.endpoint,
                    "default_model": settings.omniroute.default_model,
                    "auth_scheme": settings.omniroute.auth_scheme,
                    "custom_headers": settings.omniroute.custom_headers,
                    "model_list": settings.omniroute.model_list,
                }
            )
        )

    mode_map = {
        "auto": RoutingMode.AUTO,
        "local_only": RoutingMode.LOCAL_ONLY,
        "cloud_only": RoutingMode.CLOUD_ONLY,
        "hybrid_balanced": RoutingMode.AUTO,
        "hybrid_cost_optimized": RoutingMode.AUTO,
    }
    mode = mode_map.get(config.get("mode", "auto"), RoutingMode.AUTO)
    cost_limit = settings.cost.daily_limit if settings.cost.enabled else None

    return ProviderRouter(
        providers=providers,
        mode=mode,
        max_retries=settings.failover.max_retries,
        cost_limit=cost_limit,
    )
