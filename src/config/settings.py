"""Configuration management with YAML and Pydantic validation."""

from pathlib import Path
from typing import Any, Optional, Dict, List
import tempfile

import yaml
from pydantic import BaseModel, Field


class ProviderConfig(BaseModel):
    """Configuration for a single provider."""

    name: str
    enabled: bool = True
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    default_model: Optional[str] = None
    timeout: int = 120
    max_failures: int = 3
    priority: int = Field(
        default=10,
        description="Provider priority (lower = higher priority)"
    )
    quota: Optional[Dict[str, Optional[int]]] = Field(
        default=None,
        description="Usage quotas (requests_per_day, tokens_per_day)"
    )


class OllamaConfig(ProviderConfig):
    """Configuration for Ollama provider."""

    name: str = "ollama"
    endpoint: str = "http://localhost:11434"
    default_model: str = "llama3.1"
    priority: int = 1  # Highest priority (local, free)


class AnthropicConfig(ProviderConfig):
    """Configuration for Anthropic provider."""

    name: str = "anthropic"
    api_key: Optional[str] = None
    default_model: str = "claude-3-5-sonnet-20241022"
    max_tokens: int = 4096
    priority: int = 2  # Second priority


class OpenAIConfig(ProviderConfig):
    """Configuration for OpenAI provider."""

    name: str = "openai"
    api_key: Optional[str] = None
    default_model: str = "gpt-4o-mini"
    priority: int = 3  # Third priority


class OmnirouteConfig(ProviderConfig):
    """Connection settings for an OpenAI-compatible OmniRoute gateway."""

    name: str = "omniroute"
    enabled: bool = False
    endpoint: str = "http://localhost:3000/v1"
    default_model: str = "auto/claude"
    auth_scheme: str = "x-api-key"
    credential_kind: str = "static_api_key"
    custom_headers: Dict[str, str] = Field(default_factory=dict)
    model_discovery: bool = True
    model_list: List[str] = Field(default_factory=lambda: ["auto/claude"])
    combos: List[Dict[str, str]] = Field(default_factory=list)
    agent_combos: Dict[str, str] = Field(default_factory=dict)
    priority: int = 2


class FailoverConfig(BaseModel):
    """Failover configuration."""

    mode: str = Field(
        default="auto",
        pattern="^(auto|local_only|cloud_only|hybrid_balanced|hybrid_cost_optimized)$"
    )
    max_retries: int = 2
    circuit_breaker_threshold: int = 3
    circuit_breaker_timeout: int = 60
    timeout_threshold: int = Field(
        default=30,
        description="Seconds before switching to faster provider"
    )
    retry_backoff: bool = Field(
        default=True,
        description="Use exponential backoff for retries"
    )


class CostConfig(BaseModel):
    """Cost tracking configuration."""

    enabled: bool = True
    daily_limit: Optional[float] = None
    monthly_limit: Optional[float] = None
    warning_threshold: float = 0.8
    currency: str = "USD"
    per_provider_limits: Optional[Dict[str, float]] = Field(
        default=None,
        description="Daily limits per provider"
    )


class AgentConfig(BaseModel):
    """Configuration for individual agents."""

    enabled: bool = True
    allowed_providers: Optional[List[str]] = Field(
        default=None,
        description="Providers this agent can use (None = all)"
    )
    default_provider: Optional[str] = None
    max_context: Optional[int] = None


class UserPreferences(BaseModel):
    """User preferences configuration."""

    default_agent: str = "chat"
    verbosity: str = Field(
        default="normal",
        pattern="^(quiet|normal|verbose)$"
    )
    streaming: bool = True
    auto_save: bool = True
    color_scheme: str = Field(
        default="auto",
        pattern="^(auto|dark|light)$"
    )


class Settings(BaseModel):
    """Main application settings."""

    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    anthropic: AnthropicConfig = Field(default_factory=AnthropicConfig)
    openai: OpenAIConfig = Field(default_factory=OpenAIConfig)
    omniroute: OmnirouteConfig = Field(default_factory=OmnirouteConfig)
    failover: FailoverConfig = Field(default_factory=FailoverConfig)
    cost: CostConfig = Field(default_factory=CostConfig)
    agents: Optional[Dict[str, AgentConfig]] = Field(
        default=None,
        description="Agent-specific configurations"
    )
    user: UserPreferences = Field(default_factory=UserPreferences)

    class Config:
        """Pydantic config."""

        extra = "allow"


class ConfigLoader:
    """Loads configuration from multiple sources with precedence."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize config loader.

        Args:
            config_dir: Directory containing config files
        """
        self.config_dir = config_dir or Path("config")

    def load(self) -> Settings:
        """Load configuration with 4-tier precedence.

        Precedence (highest to lowest):
        1. Environment variables (AIDER_*)
        2. User config (~/.aider/config.yaml)
        3. Project config (./config/config.yaml)
        4. Default config (./config/default.yaml)

        Returns:
            Settings object with merged configuration
        """
        # Start with empty config
        config_data: dict[str, Any] = {}

        # 1. Load default config
        default_config = self._load_yaml(self.config_dir / "default.yaml")
        if default_config:
            config_data = self._deep_merge(config_data, default_config)

        # 2. Load project config
        project_config = self._load_yaml(self.config_dir / "config.yaml")
        if project_config:
            config_data = self._deep_merge(config_data, project_config)

        # 3. Load user config. Keep the legacy location as a fallback for
        # existing CLI users, while the desktop app uses its own directory.
        user_config_path = Path.home() / ".ai-assistant" / "config.yaml"
        user_config = self._load_yaml(user_config_path)
        if user_config is None:
            user_config = self._load_yaml(Path.home() / ".aider" / "config.yaml")
        if user_config:
            config_data = self._deep_merge(config_data, user_config)

        # 4. Override with environment variables
        env_overrides = self._load_from_env()
        config_data = self._deep_merge(config_data, env_overrides)

        # Validate and return
        return Settings(**config_data)

    def _load_yaml(self, path: Path) -> Optional[dict[str, Any]]:
        """Load YAML file.

        Args:
            path: Path to YAML file

        Returns:
            Parsed YAML data or None if file doesn't exist
        """
        if not path.exists():
            return None

        try:
            with open(path, "r") as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Warning: Failed to load {path}: {e}")
            return None

    def _load_from_env(self) -> dict[str, Any]:
        """Load configuration from environment variables.

        Environment variables follow pattern: AIDER_<SECTION>_<KEY>
        Example: AIDER_ANTHROPIC_API_KEY

        Returns:
            Configuration dictionary from environment
        """
        import os

        config: dict[str, Any] = {}

        # Map of environment variable prefixes to config sections
        env_mappings = {
            "AIDER_OLLAMA_": "ollama",
            "AIDER_ANTHROPIC_": "anthropic",
            "AIDER_OPENAI_": "openai",
            "AIDER_FAILOVER_": "failover",
            "AIDER_COST_": "cost",
            "AIDER_USER_": "user",
        }

        # Also support common direct env var patterns
        direct_mappings = {
            "ANTHROPIC_API_KEY": ("anthropic", "api_key"),
            "OPENAI_API_KEY": ("openai", "api_key"),
        }

        for env_key, (section, key) in direct_mappings.items():
            value = os.environ.get(env_key)
            if value:
                if section not in config:
                    config[section] = {}
                config[section][key] = value

        for env_key, env_value in os.environ.items():
            for prefix, section in env_mappings.items():
                if env_key.startswith(prefix):
                    # Extract key name
                    key = env_key[len(prefix):].lower()

                    # Initialize section if needed
                    if section not in config:
                        config[section] = {}

                    # Convert value types
                    config[section][key] = self._convert_env_value(env_value)

        return config

    def _convert_env_value(self, value: str) -> Any:
        """Convert environment variable string to appropriate type.

        Args:
            value: Environment variable value

        Returns:
            Converted value
        """
        # Boolean
        if value.lower() in ("true", "yes", "1"):
            return True
        if value.lower() in ("false", "no", "0"):
            return False

        # Number
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        # String
        return value

    def _deep_merge(self, base: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
        """Deep merge two dictionaries.

        Args:
            base: Base dictionary
            update: Dictionary with updates

        Returns:
            Merged dictionary
        """
        result = base.copy()

        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result


def load_config(config_dir: Optional[Path] = None) -> Settings:
    """Convenience function to load configuration.

    Args:
        config_dir: Optional config directory path

    Returns:
        Settings object
    """
    loader = ConfigLoader(config_dir)
    return loader.load()


def save_user_config(overrides: dict[str, Any]) -> Path:
    """Merge desktop preferences into the local user configuration file."""
    config_path = Path.home() / ".ai-assistant" / "config.yaml"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    existing = ConfigLoader()._load_yaml(config_path) or {}
    merged = ConfigLoader()._deep_merge(existing, overrides)

    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=config_path.parent, delete=False
    ) as temporary_file:
        yaml.safe_dump(merged, temporary_file, default_flow_style=False, sort_keys=False)
        temporary_path = Path(temporary_file.name)

    temporary_path.replace(config_path)
    return config_path
