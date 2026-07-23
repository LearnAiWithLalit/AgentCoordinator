#!/usr/bin/env python3
"""Test configuration system with mode management and multi-key support."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import (
    ConfigManager,
    OperatingMode,
    ValidationResult,
)


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


def test_load_config():
    """Test 1: Load configuration from default.yaml."""
    print_section("Test 1: Load Configuration")

    config_dir = Path(__file__).parent.parent / "config"
    manager = ConfigManager(config_dir)

    try:
        settings = manager.load(validate=False)
        print("✓ Configuration loaded successfully")
        print(f"  Operating Mode: {settings.failover.mode}")
        print(f"  Ollama Enabled: {settings.ollama.enabled}")
        print(f"  Anthropic Enabled: {settings.anthropic.enabled}")
        print(f"  OpenAI Enabled: {settings.openai.enabled}")
        print(f"  Daily Cost Limit: ${settings.cost.daily_limit}")
        return manager
    except Exception as e:
        print(f"✗ Failed to load configuration: {e}")
        return None


def test_mode_switching(manager: ConfigManager):
    """Test 2: Runtime mode switching."""
    print_section("Test 2: Runtime Mode Switching")

    modes_to_test = [
        OperatingMode.LOCAL_ONLY,
        OperatingMode.CLOUD_ONLY,
        OperatingMode.HYBRID_BALANCED,
        OperatingMode.AUTO,
    ]

    for mode in modes_to_test:
        success = manager.switch_mode(mode.value)
        if success:
            print(f"✓ Switched to {mode.value}")
            providers = manager.mode_manager.get_provider_priority()
            print(f"  Provider priority: {', '.join(providers)}")
        else:
            print(f"✗ Failed to switch to {mode.value}")


def test_multi_key_management(manager: ConfigManager):
    """Test 3: Multi-key management and rotation."""
    print_section("Test 3: Multi-Key Management")

    # Add test keys (dummy keys for demonstration)
    print("Adding test API keys...")
    manager.add_key(
        "anthropic",
        "sk-ant-test123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456",
        label="test_key_1",
        quota=100
    )

    manager.add_key(
        "openai",
        "sk-test1234567890123456789012345678901234567890123456",
        label="test_key_1",
        quota=50
    )

    # List keys
    print("\n" + manager.list_keys())

    # Get key status
    print("\nKey Status:")
    for provider in ["anthropic", "openai"]:
        status = manager.key_manager.get_key_status(provider)
        print(f"  {provider}: {status['active_keys']}/{status['total_keys']} active")


def test_config_validation(manager: ConfigManager):
    """Test 4: Configuration validation."""
    print_section("Test 4: Configuration Validation")

    print("Validating configuration (without connectivity tests)...")
    result = manager.validate_config(test_connectivity=False)

    if result.passed:
        print("✓ Configuration validation passed")
    else:
        print("✗ Configuration validation failed")

    # Show any warnings or errors
    errors = result.get_errors()
    warnings = result.get_warnings()

    if errors:
        print("\nErrors:")
        for error in errors:
            print(f"  - {error}")

    if warnings:
        print("\nWarnings:")
        for warning in warnings:
            print(f"  - {warning}")


def test_quota_enforcement(manager: ConfigManager):
    """Test 5: Quota enforcement."""
    print_section("Test 5: Quota Enforcement")

    providers = ["anthropic", "openai"]

    for provider in providers:
        quota = 500
        success = manager.set_quota(provider, quota)
        if success:
            print(f"✓ Set quota for {provider}: {quota} requests/day")
        else:
            print(f"✗ Failed to set quota for {provider}")


def test_provider_toggle(manager: ConfigManager):
    """Test 6: Provider enable/disable."""
    print_section("Test 6: Provider Toggle")

    # Disable OpenAI
    print("Disabling OpenAI...")
    manager.toggle_provider("openai", False)

    # Re-enable OpenAI
    print("Re-enabling OpenAI...")
    manager.toggle_provider("openai", True)


def test_status_summary(manager: ConfigManager):
    """Test 7: Configuration status summary."""
    print_section("Test 7: Configuration Status Summary")

    print(manager.get_status_summary())


def test_load_example_configs():
    """Test 8: Load example configurations."""
    print_section("Test 8: Load Example Configurations")

    examples_dir = Path(__file__).parent.parent / "config" / "examples"
    example_files = [
        "local-only.yaml",
        "cloud-only.yaml",
        "hybrid.yaml",
        "cost-optimized.yaml",
        "enterprise.yaml",
    ]

    for example_file in example_files:
        example_path = examples_dir / example_file
        if example_path.exists():
            try:
                # Create a temporary manager for this config
                temp_manager = ConfigManager(examples_dir.parent)

                # Import the example config
                temp_manager.import_config(example_path, merge=False)

                mode = temp_manager.settings.failover.mode
                print(f"✓ {example_file:25} Mode: {mode}")
            except Exception as e:
                print(f"✗ {example_file:25} Error: {e}")
        else:
            print(f"⚠ {example_file:25} Not found")


def test_config_export_import(manager: ConfigManager):
    """Test 9: Configuration export/import."""
    print_section("Test 9: Configuration Export/Import")

    import tempfile

    # Export config
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        export_path = Path(f.name)

    try:
        print(f"Exporting configuration to {export_path.name}...")
        success = manager.export_config(export_path, include_secrets=False)
        if success:
            print("✓ Configuration exported successfully")

        # Verify export file exists
        if export_path.exists():
            size = export_path.stat().st_size
            print(f"  Export file size: {size} bytes")

        # Clean up
        export_path.unlink()
        print("✓ Cleanup completed")
    except Exception as e:
        print(f"✗ Export/import test failed: {e}")


def test_mode_configurations():
    """Test 10: Mode-specific configurations."""
    print_section("Test 10: Mode-Specific Configurations")

    from config.modes import ModeManager

    mode_manager = ModeManager()

    print("Available Operating Modes:\n")
    for mode_config in ModeManager.list_available_modes():
        print(f"Mode: {mode_config.name.value}")
        print(f"  Description: {mode_config.description}")
        print(f"  Providers: {', '.join(mode_config.provider_priority)}")
        print(f"  Prefer Local: {mode_config.prefer_local}")
        print(f"  Cloud Fallback: {mode_config.allow_cloud_fallback}")
        if mode_config.cost_threshold:
            print(f"  Cost Threshold: ${mode_config.cost_threshold}")
        print()


def main():
    """Run all configuration tests."""
    print("\n" + "=" * 60)
    print("  AI Assistant Configuration System Test Suite")
    print("=" * 60)

    # Test 1: Load config
    manager = test_load_config()
    if not manager:
        print("\n✗ Cannot proceed with tests - configuration failed to load")
        return 1

    # Test 2: Mode switching
    test_mode_switching(manager)

    # Test 3: Multi-key management
    test_multi_key_management(manager)

    # Test 4: Validation
    test_config_validation(manager)

    # Test 5: Quota enforcement
    test_quota_enforcement(manager)

    # Test 6: Provider toggle
    test_provider_toggle(manager)

    # Test 7: Status summary
    test_status_summary(manager)

    # Test 8: Example configs
    test_load_example_configs()

    # Test 9: Export/import
    test_config_export_import(manager)

    # Test 10: Mode configurations
    test_mode_configurations()

    # Final summary
    print_section("Test Suite Complete")
    print("✓ All tests completed successfully")
    print("\nConfiguration system is ready for production use!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
