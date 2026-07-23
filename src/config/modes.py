"""Mode management for dynamic provider switching."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class OperatingMode(str, Enum):
    """Operating modes for provider selection."""

    AUTO = "auto"  # Smart routing based on availability and cost
    LOCAL_ONLY = "local_only"  # Only use Ollama (offline mode)
    CLOUD_ONLY = "cloud_only"  # Only use cloud providers
    HYBRID_BALANCED = "hybrid_balanced"  # Balance between local and cloud
    HYBRID_COST_OPTIMIZED = "hybrid_cost_optimized"  # Prefer local, minimize cloud costs


class ModeConfig(BaseModel):
    """Configuration for a specific operating mode."""

    name: OperatingMode
    description: str
    provider_priority: List[str] = Field(
        description="Ordered list of providers to try"
    )
    prefer_local: bool = Field(
        default=True,
        description="Prefer local providers when available"
    )
    allow_cloud_fallback: bool = Field(
        default=True,
        description="Allow fallback to cloud providers"
    )
    cost_threshold: Optional[float] = Field(
        default=None,
        description="Maximum cost per request in USD"
    )


class ModeSwitchRules(BaseModel):
    """Rules for automatic mode switching."""

    enable_auto_switch: bool = Field(
        default=True,
        description="Enable automatic mode switching"
    )

    # Cost-based switching
    switch_on_cost_limit: bool = Field(
        default=True,
        description="Switch to cheaper provider when cost limit reached"
    )
    cost_switch_threshold: float = Field(
        default=0.9,
        description="Threshold (0-1) of daily budget before switching"
    )

    # Availability-based switching
    switch_on_provider_failure: bool = Field(
        default=True,
        description="Switch mode when preferred provider fails"
    )
    provider_failure_threshold: int = Field(
        default=3,
        description="Number of consecutive failures before switching"
    )

    # Performance-based switching
    switch_on_timeout: bool = Field(
        default=True,
        description="Switch to faster provider on timeout"
    )
    timeout_threshold: int = Field(
        default=30,
        description="Seconds before considering a provider slow"
    )

    # Quality-based switching
    prefer_capable_for_complex: bool = Field(
        default=True,
        description="Use more capable models for complex tasks"
    )
    complexity_indicators: List[str] = Field(
        default=["code", "architecture", "debug", "refactor"],
        description="Keywords that indicate complex tasks"
    )


class ModeManager:
    """Manages operating mode and provider selection."""

    # Pre-configured mode settings
    MODE_CONFIGS = {
        OperatingMode.AUTO: ModeConfig(
            name=OperatingMode.AUTO,
            description="Smart routing with cost optimization",
            provider_priority=["ollama", "anthropic", "openai"],
            prefer_local=True,
            allow_cloud_fallback=True,
            cost_threshold=None,
        ),
        OperatingMode.LOCAL_ONLY: ModeConfig(
            name=OperatingMode.LOCAL_ONLY,
            description="Only use local Ollama models",
            provider_priority=["ollama"],
            prefer_local=True,
            allow_cloud_fallback=False,
            cost_threshold=0.0,
        ),
        OperatingMode.CLOUD_ONLY: ModeConfig(
            name=OperatingMode.CLOUD_ONLY,
            description="Only use cloud API providers",
            provider_priority=["anthropic", "openai"],
            prefer_local=False,
            allow_cloud_fallback=False,
            cost_threshold=None,
        ),
        OperatingMode.HYBRID_BALANCED: ModeConfig(
            name=OperatingMode.HYBRID_BALANCED,
            description="Balance between local and cloud providers",
            provider_priority=["ollama", "anthropic", "openai"],
            prefer_local=True,
            allow_cloud_fallback=True,
            cost_threshold=0.10,  # 10 cents per request
        ),
        OperatingMode.HYBRID_COST_OPTIMIZED: ModeConfig(
            name=OperatingMode.HYBRID_COST_OPTIMIZED,
            description="Minimize costs, use local when possible",
            provider_priority=["ollama", "openai", "anthropic"],
            prefer_local=True,
            allow_cloud_fallback=True,
            cost_threshold=0.01,  # 1 cent per request
        ),
    }

    def __init__(self, initial_mode: OperatingMode = OperatingMode.AUTO):
        """Initialize mode manager.

        Args:
            initial_mode: Starting operating mode
        """
        self.current_mode = initial_mode
        self._mode_history: List[OperatingMode] = [initial_mode]

    def get_mode_config(self, mode: Optional[OperatingMode] = None) -> ModeConfig:
        """Get configuration for a specific mode.

        Args:
            mode: Operating mode (uses current if None)

        Returns:
            Mode configuration
        """
        mode = mode or self.current_mode
        return self.MODE_CONFIGS[mode]

    def switch_mode(self, new_mode: OperatingMode, reason: Optional[str] = None) -> None:
        """Switch to a new operating mode.

        Args:
            new_mode: New operating mode
            reason: Optional reason for the switch
        """
        if new_mode == self.current_mode:
            return

        old_mode = self.current_mode
        self.current_mode = new_mode
        self._mode_history.append(new_mode)

        print(f"Mode switched: {old_mode.value} → {new_mode.value}")
        if reason:
            print(f"Reason: {reason}")

    def get_provider_priority(self) -> List[str]:
        """Get ordered list of providers for current mode.

        Returns:
            List of provider names in priority order
        """
        config = self.get_mode_config()
        return config.provider_priority

    def should_use_provider(self, provider: str) -> bool:
        """Check if a provider should be used in current mode.

        Args:
            provider: Provider name

        Returns:
            True if provider is allowed in current mode
        """
        config = self.get_mode_config()
        return provider in config.provider_priority

    def can_fallback_to_cloud(self) -> bool:
        """Check if cloud fallback is allowed in current mode.

        Returns:
            True if cloud fallback is allowed
        """
        config = self.get_mode_config()
        return config.allow_cloud_fallback

    def get_cost_threshold(self) -> Optional[float]:
        """Get maximum cost per request for current mode.

        Returns:
            Cost threshold in USD or None for unlimited
        """
        config = self.get_mode_config()
        return config.cost_threshold

    def get_mode_history(self) -> List[OperatingMode]:
        """Get history of mode switches.

        Returns:
            List of modes in chronological order
        """
        return self._mode_history.copy()

    @staticmethod
    def list_available_modes() -> List[ModeConfig]:
        """Get list of all available modes.

        Returns:
            List of mode configurations
        """
        return list(ModeManager.MODE_CONFIGS.values())
