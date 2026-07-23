"""Configuration management CLI and runtime updates."""

import os
import json
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime

import yaml
from pydantic import ValidationError

from .settings import Settings, ConfigLoader
from .modes import OperatingMode, ModeManager
from .keys import KeyManager
from .validator import ConfigValidator, validate_config_file


def _deep_get(data: dict, path: str, default: Any = None) -> Any:
    """Get a value from a nested dict using dot notation.

    Args:
        data: The dictionary to traverse
        path: Dot-separated path (e.g. "failover.mode")
        default: Value to return if path not found

    Returns:
        Value at path, or default
    """
    keys = path.split(".")
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key)
        else:
            return default
        if current is None:
            return default
    return current


def _deep_set(data: dict, path: str, value: Any) -> None:
    """Set a value in a nested dict using dot notation, creating intermediate keys.

    Args:
        data: The dictionary to modify
        path: Dot-separated path (e.g. "cost.daily_limit")
        value: Value to set
    """
    keys = path.split(".")
    current = data
    for key in keys[:-1]:
        if key not in current or not isinstance(current[key], dict):
            current[key] = {}
        current = current[key]
    current[keys[-1]] = value


class ConfigManager:
    """Manages configuration at runtime with CLI interface."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize config manager.

        Args:
            config_dir: Configuration directory path
        """
        self.config_dir = config_dir or Path("config")
        self.loader = ConfigLoader(self.config_dir)
        self.settings: Optional[Settings] = None
        self.mode_manager: Optional[ModeManager] = None
        self.key_manager: Optional[KeyManager] = None
        self._config_history: list = []

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation.

        Args:
            key: Dot-separated key path (e.g. "mode", "storage.database_path")
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        if not self.settings:
            try:
                self.load()
            except Exception:
                return default
        # Convert settings model to dict for dot-notation traversal
        data = self.settings.model_dump() if self.settings else {}
        return _deep_get(data, key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value using dot notation.

        Note: keys containing literal dots will be interpreted as path
        separators (e.g. "cost.daily_limit" -> settings["cost"]["daily_limit"]).

        Args:
            key: Dot-separated key path (e.g. "mode", "cost.daily_limit")
            value: Value to set
        """
        if not self.settings:
            try:
                self.load()
            except Exception:
                return
        data = self.settings.model_dump() if self.settings else {}
        _deep_set(data, key, value)
        # Rebuild settings from updated dict (preserve existing if rebuild fails)
        try:
            self.settings = Settings(**data)
            self._save_to_history(key, value)
        except Exception:
            # Rebuild failed — log warning and keep old settings intact
            import logging
            logging.getLogger(__name__).warning(
                "Failed to apply config change '%s=%s' — invalid value type", key, value
            )

    def load(self, validate: bool = True) -> Settings:
        """Load configuration with optional validation.

        Args:
            validate: Whether to validate configuration

        Returns:
            Settings object

        Raises:
            ValueError: If validation fails
        """
        # Validate before loading if requested
        if validate:
            result = self.validate_config()
            if not result.passed:
                print(result.format_report())
                raise ValueError("Configuration validation failed")

        # Load settings
        self.settings = self.loader.load()

        # Initialize managers
        mode = OperatingMode(self.settings.failover.mode)
        self.mode_manager = ModeManager(initial_mode=mode)
        self.key_manager = KeyManager()

        return self.settings

    def reload(self) -> Settings:
        """Reload configuration from disk.

        Returns:
            Updated Settings object
        """
        print("Reloading configuration...")
        old_settings = self.settings
        self.settings = self.loader.load()

        # Update mode manager if mode changed
        if old_settings and old_settings.failover.mode != self.settings.failover.mode:
            new_mode = OperatingMode(self.settings.failover.mode)
            self.mode_manager.switch_mode(new_mode, reason="Configuration reloaded")

        print("Configuration reloaded successfully")
        return self.settings

    def validate_config(self, test_connectivity: bool = False) -> Any:
        """Validate current configuration.

        Args:
            test_connectivity: Whether to test provider connectivity

        Returns:
            ValidationResult object
        """
        config_file = self.config_dir / "default.yaml"
        return validate_config_file(config_file, test_connectivity=test_connectivity)

    def show_config(self, section: Optional[str] = None) -> str:
        """Display current configuration.

        Args:
            section: Optional section to show (e.g., 'ollama', 'anthropic')

        Returns:
            Formatted configuration string
        """
        if not self.settings:
            self.load()

        config_dict = self.settings.model_dump()

        if section:
            if section not in config_dict:
                return f"Unknown section: {section}"
            config_dict = {section: config_dict[section]}

        # Mask sensitive values
        config_dict = self._mask_sensitive_values(config_dict)

        return yaml.dump(config_dict, default_flow_style=False, sort_keys=False)

    def set_value(self, key_path: str, value: Any) -> bool:
        """Set a configuration value at runtime.

        Args:
            key_path: Dot-notation path (e.g., 'ollama.enabled')
            value: Value to set

        Returns:
            True if value was set successfully
        """
        if not self.settings:
            self.load()

        # Parse key path
        keys = key_path.split(".")
        if len(keys) < 2:
            print(f"Invalid key path: {key_path} (must be section.key)")
            return False

        section = keys[0]
        key = ".".join(keys[1:])

        # Check section exists
        if not hasattr(self.settings, section):
            print(f"Unknown section: {section}")
            return False

        section_obj = getattr(self.settings, section)

        # Check key exists
        if not hasattr(section_obj, key):
            print(f"Unknown key in section {section}: {key}")
            return False

        # Set value
        try:
            setattr(section_obj, key, value)
            self._save_to_history(key_path, value)
            print(f"Set {key_path} = {value}")
            return True
        except Exception as e:
            print(f"Failed to set value: {e}")
            return False

    def switch_mode(self, mode: str) -> bool:
        """Switch operating mode.

        Args:
            mode: New mode name

        Returns:
            True if mode was switched
        """
        if not self.mode_manager:
            self.load()

        try:
            new_mode = OperatingMode(mode)
            self.mode_manager.switch_mode(new_mode)

            # Update settings
            self.settings.failover.mode = mode

            return True
        except ValueError:
            print(f"Invalid mode: {mode}")
            print(f"Valid modes: {', '.join([m.value for m in OperatingMode])}")
            return False

    def toggle_provider(self, provider: str, enable: bool) -> bool:
        """Enable or disable a provider.

        Args:
            provider: Provider name
            enable: True to enable, False to disable

        Returns:
            True if provider was toggled
        """
        if not self.settings:
            self.load()

        if not hasattr(self.settings, provider):
            print(f"Unknown provider: {provider}")
            return False

        provider_config = getattr(self.settings, provider)
        provider_config.enabled = enable

        action = "enabled" if enable else "disabled"
        print(f"Provider {provider} {action}")
        return True

    def set_quota(self, provider: str, limit: int) -> bool:
        """Set usage quota for a provider.

        Args:
            provider: Provider name
            limit: Request limit per day

        Returns:
            True if quota was set
        """
        if not self.key_manager:
            self.load()

        keys = self.key_manager.list_keys(provider)
        if not keys:
            print(f"No keys configured for provider: {provider}")
            return False

        for key in keys:
            key.quota_limit = limit

        print(f"Set quota for {provider} to {limit} requests/day")
        return True

    def list_keys(self, provider: Optional[str] = None) -> str:
        """List API keys.

        Args:
            provider: Optional provider to filter by

        Returns:
            Formatted key list
        """
        if not self.key_manager:
            self.load()

        keys = self.key_manager.list_keys(provider)

        if not keys:
            return "No API keys configured"

        lines = ["API Keys:", "=" * 60]

        for key in keys:
            status = "✓ Active" if key.is_active else "✗ Inactive"
            quota_str = f"{key.usage_count}/{key.quota_limit}" if key.quota_limit else f"{key.usage_count}/∞"
            label_str = f" ({key.label})" if key.label else ""

            lines.append(
                f"{key.provider:12} {key.mask():20} {status:12} {quota_str:15}{label_str}"
            )

        return "\n".join(lines)

    def add_key(
        self,
        provider: str,
        key: str,
        label: Optional[str] = None,
        quota: Optional[int] = None
    ) -> bool:
        """Add an API key.

        Args:
            provider: Provider name
            key: API key
            label: Optional label
            quota: Optional daily quota

        Returns:
            True if key was added
        """
        if not self.key_manager:
            self.load()

        # Validate key format
        validator = ConfigValidator()
        validator._validate_api_key_format(provider, key)

        if validator.result.get_errors():
            print("Key validation failed:")
            for error in validator.result.get_errors():
                print(f"  - {error}")
            return False

        self.key_manager.add_key(provider, key, label, quota)
        print(f"Added API key for {provider}")

        if validator.result.get_warnings():
            for warning in validator.result.get_warnings():
                print(f"Warning: {warning}")

        return True

    def remove_key(self, provider: str, key_or_label: str) -> bool:
        """Remove an API key.

        Args:
            provider: Provider name
            key_or_label: Key or label to remove

        Returns:
            True if key was removed
        """
        if not self.key_manager:
            self.load()

        if self.key_manager.remove_key(provider, key_or_label):
            print(f"Removed key for {provider}")
            return True
        else:
            print(f"Key not found for {provider}: {key_or_label}")
            return False

    def export_config(self, output_path: Path, include_secrets: bool = False) -> bool:
        """Export configuration to a file.

        Args:
            output_path: Output file path
            include_secrets: Whether to include API keys

        Returns:
            True if export was successful
        """
        if not self.settings:
            self.load()

        config_dict = self.settings.model_dump()

        # Mask secrets if not including them
        if not include_secrets:
            config_dict = self._mask_sensitive_values(config_dict)

        try:
            with open(output_path, "w") as f:
                yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)

            print(f"Configuration exported to {output_path}")
            return True
        except Exception as e:
            print(f"Failed to export configuration: {e}")
            return False

    def import_config(self, input_path: Path, merge: bool = True) -> bool:
        """Import configuration from a file.

        Args:
            input_path: Input file path
            merge: Whether to merge with existing config

        Returns:
            True if import was successful
        """
        if not input_path.exists():
            print(f"File not found: {input_path}")
            return False

        try:
            with open(input_path, "r") as f:
                imported_config = yaml.safe_load(f)

            if merge and self.settings:
                # Merge with existing
                existing = self.settings.model_dump()
                merged = self.loader._deep_merge(existing, imported_config)
                self.settings = Settings(**merged)
            else:
                # Replace entirely
                self.settings = Settings(**imported_config)

            print(f"Configuration imported from {input_path}")
            return True
        except Exception as e:
            print(f"Failed to import configuration: {e}")
            return False

    def reset_to_defaults(self) -> bool:
        """Reset configuration to defaults.

        Returns:
            True if reset was successful
        """
        try:
            default_config_path = self.config_dir / "default.yaml"
            if not default_config_path.exists():
                print("Default configuration not found")
                return False

            self.settings = self.loader.load()
            print("Configuration reset to defaults")
            return True
        except Exception as e:
            print(f"Failed to reset configuration: {e}")
            return False

    def get_status_summary(self) -> str:
        """Get a summary of current configuration status.

        Returns:
            Formatted status summary
        """
        if not self.settings:
            self.load()

        lines = [
            "Configuration Status",
            "=" * 60,
            "",
            f"Operating Mode: {self.mode_manager.current_mode.value}",
            "",
            "Providers:",
        ]

        # Provider status
        providers = [
            ("Ollama", self.settings.ollama),
            ("Anthropic", self.settings.anthropic),
            ("OpenAI", self.settings.openai),
        ]

        for name, config in providers:
            status = "✓ Enabled" if config.enabled else "✗ Disabled"
            lines.append(f"  {name:12} {status}")

        # Cost tracking
        if self.settings.cost.enabled:
            lines.append("")
            lines.append("Cost Tracking:")
            if self.settings.cost.daily_limit:
                lines.append(f"  Daily Limit: ${self.settings.cost.daily_limit:.2f}")
            else:
                lines.append("  Daily Limit: Unlimited")

        # Key status
        if self.key_manager:
            lines.append("")
            lines.append("API Keys:")
            for provider in ["anthropic", "openai"]:
                status = self.key_manager.get_key_status(provider)
                if status["total_keys"] > 0:
                    lines.append(
                        f"  {provider:12} {status['active_keys']}/{status['total_keys']} active"
                    )

        return "\n".join(lines)

    def _mask_sensitive_values(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Mask sensitive values in configuration.

        Args:
            config: Configuration dictionary

        Returns:
            Dictionary with masked values
        """
        result = config.copy()

        for section, values in result.items():
            if isinstance(values, dict):
                if "api_key" in values and values["api_key"]:
                    key = values["api_key"]
                    if not key.startswith("${"):
                        values["api_key"] = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "***"

        return result

    def _save_to_history(self, key: str, value: Any) -> None:
        """Save configuration change to history.

        Args:
            key: Configuration key
            value: New value
        """
        self._config_history.append({
            "timestamp": datetime.now().isoformat(),
            "key": key,
            "value": value
        })

        # Keep only last 100 changes
        if len(self._config_history) > 100:
            self._config_history = self._config_history[-100:]

    def get_change_history(self, limit: int = 10) -> str:
        """Get recent configuration changes.

        Args:
            limit: Number of recent changes to show

        Returns:
            Formatted change history
        """
        if not self._config_history:
            return "No configuration changes"

        lines = ["Recent Configuration Changes:", "=" * 60]

        for entry in self._config_history[-limit:]:
            timestamp = entry["timestamp"]
            key = entry["key"]
            value = entry["value"]
            lines.append(f"{timestamp} - {key} = {value}")

        return "\n".join(lines)


# CLI Command Handlers

def cmd_show(manager: ConfigManager, section: Optional[str] = None) -> None:
    """Handle 'config show' command."""
    print(manager.show_config(section))


def cmd_set(manager: ConfigManager, key: str, value: str) -> None:
    """Handle 'config set' command."""
    # Convert value to appropriate type
    if value.lower() in ("true", "yes"):
        value = True
    elif value.lower() in ("false", "no"):
        value = False
    else:
        try:
            value = int(value)
        except ValueError:
            try:
                value = float(value)
            except ValueError:
                pass  # Keep as string

    manager.set_value(key, value)


def cmd_mode(manager: ConfigManager, mode: str) -> None:
    """Handle 'config mode' command."""
    manager.switch_mode(mode)


def cmd_provider(manager: ConfigManager, provider: str, action: str) -> None:
    """Handle 'config provider' command."""
    if action not in ["enable", "disable"]:
        print(f"Invalid action: {action} (use 'enable' or 'disable')")
        return

    enable = action == "enable"
    manager.toggle_provider(provider, enable)


def cmd_quota(manager: ConfigManager, provider: str, limit: str) -> None:
    """Handle 'config quota' command."""
    try:
        limit_int = int(limit)
        manager.set_quota(provider, limit_int)
    except ValueError:
        print(f"Invalid limit: {limit} (must be a number)")


def cmd_keys(manager: ConfigManager, action: str, *args) -> None:
    """Handle 'config keys' command."""
    if action == "list":
        provider = args[0] if args else None
        print(manager.list_keys(provider))
    elif action == "add":
        if len(args) < 2:
            print("Usage: config keys add <provider> <key> [label] [quota]")
            return
        provider = args[0]
        key = args[1]
        label = args[2] if len(args) > 2 else None
        quota = int(args[3]) if len(args) > 3 else None
        manager.add_key(provider, key, label, quota)
    elif action == "remove":
        if len(args) < 2:
            print("Usage: config keys remove <provider> <key_or_label>")
            return
        manager.remove_key(args[0], args[1])
    else:
        print(f"Unknown keys action: {action} (use 'list', 'add', or 'remove')")


def cmd_validate(manager: ConfigManager, connectivity: bool = False) -> None:
    """Handle 'config validate' command."""
    result = manager.validate_config(test_connectivity=connectivity)
    print(result.format_report())


def cmd_reset(manager: ConfigManager) -> None:
    """Handle 'config reset' command."""
    response = input("Reset configuration to defaults? This cannot be undone. (yes/no): ")
    if response.lower() in ["yes", "y"]:
        manager.reset_to_defaults()
    else:
        print("Reset cancelled")


def cmd_status(manager: ConfigManager) -> None:
    """Handle 'config status' command."""
    print(manager.get_status_summary())


def cmd_export(manager: ConfigManager, output_path: str, include_secrets: bool = False) -> None:
    """Handle 'config export' command."""
    manager.export_config(Path(output_path), include_secrets)


def cmd_import(manager: ConfigManager, input_path: str, merge: bool = True) -> None:
    """Handle 'config import' command."""
    manager.import_config(Path(input_path), merge)
