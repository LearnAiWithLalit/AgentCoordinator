"""Tests for configuration management."""

import pytest
from pathlib import Path
from typing import Dict, Any


@pytest.mark.unit
class TestConfigManager:
    """Test configuration manager."""

    @pytest.mark.asyncio
    async def test_load_config(self, temp_dir: Path):
        """Test loading configuration from file."""
        from src.config.manager import ConfigManager
        import yaml

        # Create config file
        config_file = temp_dir / "config.yaml"
        config_data = {
            "providers": {
                "ollama": {"enabled": True},
                "anthropic": {"enabled": False},
            }
        }
        config_file.write_text(yaml.dump(config_data))

        manager = ConfigManager(config_path=config_file)
        config = await manager.load()

        assert config is not None
        assert "providers" in config

    @pytest.mark.asyncio
    async def test_validate_config(self, test_config):
        """Test config validation."""
        from src.config.validator import ConfigValidator

        validator = ConfigValidator()
        is_valid = validator.validate(test_config)

        assert is_valid is True

    @pytest.mark.asyncio
    async def test_invalid_config(self):
        """Test invalid configuration handling."""
        from src.config.validator import ConfigValidator

        validator = ConfigValidator()
        invalid_config = {"invalid": "config"}

        is_valid = validator.validate(invalid_config)
        assert is_valid is False


@pytest.mark.unit
class TestModeManagement:
    """Test mode management system."""

    @pytest.mark.asyncio
    async def test_mode_switching(self):
        """Test switching between modes."""
        from src.config.modes import ModeManager

        manager = ModeManager()

        # Switch to offline mode
        await manager.set_mode("offline")
        assert manager.current_mode == "offline"

        # Switch to online mode
        await manager.set_mode("online")
        assert manager.current_mode == "online"

    @pytest.mark.asyncio
    async def test_mode_configuration(self):
        """Test mode-specific configuration."""
        from src.config.modes import ModeManager

        manager = ModeManager()
        await manager.set_mode("offline")

        config = manager.get_mode_config()
        # In offline mode, should prefer local providers
        assert config.get("prefer_local") is True
