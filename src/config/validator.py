"""Configuration validation and connectivity testing."""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

import yaml
from pydantic import ValidationError


class ValidationLevel(str, Enum):
    """Validation severity levels."""

    ERROR = "error"  # Critical issues that prevent operation
    WARNING = "warning"  # Issues that may cause problems
    INFO = "info"  # Informational messages


class ValidationResult:
    """Result of configuration validation."""

    def __init__(self):
        """Initialize validation result."""
        self.issues: List[Tuple[ValidationLevel, str, Optional[str]]] = []
        self.passed = True

    def add_error(self, message: str, path: Optional[str] = None) -> None:
        """Add an error to results.

        Args:
            message: Error message
            path: Optional config path (e.g., 'ollama.endpoint')
        """
        self.issues.append((ValidationLevel.ERROR, message, path))
        self.passed = False

    def add_warning(self, message: str, path: Optional[str] = None) -> None:
        """Add a warning to results.

        Args:
            message: Warning message
            path: Optional config path
        """
        self.issues.append((ValidationLevel.WARNING, message, path))

    def add_info(self, message: str, path: Optional[str] = None) -> None:
        """Add info message to results.

        Args:
            message: Info message
            path: Optional config path
        """
        self.issues.append((ValidationLevel.INFO, message, path))

    def get_errors(self) -> List[str]:
        """Get all error messages.

        Returns:
            List of error messages
        """
        return [msg for level, msg, _ in self.issues if level == ValidationLevel.ERROR]

    def get_warnings(self) -> List[str]:
        """Get all warning messages.

        Returns:
            List of warning messages
        """
        return [msg for level, msg, _ in self.issues if level == ValidationLevel.WARNING]

    def format_report(self) -> str:
        """Format validation results as a readable report.

        Returns:
            Formatted report string
        """
        if not self.issues:
            return "✓ Configuration validation passed"

        lines = ["Configuration Validation Report", "=" * 40, ""]

        for level, message, path in self.issues:
            icon = "✗" if level == ValidationLevel.ERROR else "⚠" if level == ValidationLevel.WARNING else "ℹ"
            path_str = f" ({path})" if path else ""
            lines.append(f"{icon} {level.value.upper()}{path_str}: {message}")

        lines.append("")
        lines.append(f"Status: {'FAILED' if not self.passed else 'PASSED WITH WARNINGS'}")

        return "\n".join(lines)


class ConfigValidator:
    """Validates configuration files and settings."""

    def __init__(self):
        """Initialize validator."""
        self.result = ValidationResult()

    def validate_yaml_file(self, path: Path) -> ValidationResult:
        """Validate YAML file syntax and structure.

        Args:
            path: Path to YAML file

        Returns:
            ValidationResult object
        """
        self.result = ValidationResult()

        # Check file exists
        if not path.exists():
            self.result.add_error(f"Configuration file not found: {path}")
            return self.result

        # Check file is readable
        if not path.is_file():
            self.result.add_error(f"Path is not a file: {path}")
            return self.result

        # Parse YAML
        try:
            with open(path, "r") as f:
                config_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            self.result.add_error(f"Invalid YAML syntax: {e}")
            return self.result

        if config_data is None:
            self.result.add_error("Configuration file is empty")
            return self.result

        # Validate structure
        self._validate_structure(config_data)

        return self.result

    def validate_settings(self, settings: Any) -> ValidationResult:
        """Validate Settings object.

        Args:
            settings: Settings object to validate

        Returns:
            ValidationResult object
        """
        self.result = ValidationResult()

        # Validate providers
        self._validate_provider_config(settings.ollama, "ollama")
        self._validate_provider_config(settings.anthropic, "anthropic")
        self._validate_provider_config(settings.openai, "openai")

        # Validate failover config
        self._validate_failover_config(settings.failover)

        # Validate cost config
        self._validate_cost_config(settings.cost)

        # Check at least one provider is enabled
        enabled_providers = [
            p for p in [settings.ollama, settings.anthropic, settings.openai]
            if p.enabled
        ]
        if not enabled_providers:
            self.result.add_error("No providers enabled - at least one provider must be enabled")

        return self.result

    def test_provider_connectivity(self, provider_name: str, config: Any) -> bool:
        """Test connectivity to a provider.

        Args:
            provider_name: Provider name
            config: Provider configuration

        Returns:
            True if connectivity test passed
        """
        if not config.enabled:
            self.result.add_info(f"Provider {provider_name} is disabled, skipping connectivity test")
            return True

        if provider_name == "ollama":
            return self._test_ollama_connection(config)
        elif provider_name == "anthropic":
            return self._test_anthropic_connection(config)
        elif provider_name == "openai":
            return self._test_openai_connection(config)

        self.result.add_warning(f"Unknown provider: {provider_name}")
        return False

    def _validate_structure(self, config: Dict[str, Any]) -> None:
        """Validate overall config structure.

        Args:
            config: Parsed configuration dictionary
        """
        required_sections = ["ollama", "anthropic", "openai", "failover"]
        for section in required_sections:
            if section not in config:
                self.result.add_warning(f"Missing recommended section: {section}")

    def _validate_provider_config(self, config: Any, provider_name: str) -> None:
        """Validate provider configuration.

        Args:
            config: Provider config object
            provider_name: Provider name
        """
        # Check API key for cloud providers
        if provider_name in ["anthropic", "openai"]:
            if config.enabled and not config.api_key:
                self.result.add_error(
                    f"API key required for {provider_name} when enabled",
                    f"{provider_name}.api_key"
                )
            elif config.api_key:
                self._validate_api_key_format(provider_name, config.api_key)

        # Check endpoint format
        if hasattr(config, "endpoint") and config.endpoint:
            if not self._is_valid_url(config.endpoint):
                self.result.add_error(
                    f"Invalid endpoint URL: {config.endpoint}",
                    f"{provider_name}.endpoint"
                )

        # Check timeout
        if hasattr(config, "timeout"):
            if config.timeout < 1 or config.timeout > 600:
                self.result.add_warning(
                    f"Unusual timeout value: {config.timeout}s (recommended: 30-120s)",
                    f"{provider_name}.timeout"
                )

        # Check model name
        if hasattr(config, "default_model") and config.default_model:
            if not config.default_model.strip():
                self.result.add_error(
                    "Default model cannot be empty",
                    f"{provider_name}.default_model"
                )

    def _validate_api_key_format(self, provider: str, api_key: str) -> None:
        """Validate API key format.

        Args:
            provider: Provider name
            api_key: API key to validate
        """
        # Skip validation for environment variable placeholders
        if api_key.startswith("${") and api_key.endswith("}"):
            return

        patterns = {
            "anthropic": (r"^sk-ant-[a-zA-Z0-9\-_]{95,}$", "sk-ant-..."),
            "openai": (r"^sk-[a-zA-Z0-9]{48,}$", "sk-..."),
        }

        if provider in patterns:
            pattern, example = patterns[provider]
            if not re.match(pattern, api_key):
                self.result.add_warning(
                    f"API key format may be invalid (expected format: {example})",
                    f"{provider}.api_key"
                )

    def _validate_failover_config(self, config: Any) -> None:
        """Validate failover configuration.

        Args:
            config: Failover config object
        """
        valid_modes = ["auto", "local_only", "cloud_only", "hybrid_balanced", "hybrid_cost_optimized"]
        if config.mode not in valid_modes:
            self.result.add_error(
                f"Invalid failover mode: {config.mode} (valid: {', '.join(valid_modes)})",
                "failover.mode"
            )

        if config.max_retries < 0 or config.max_retries > 10:
            self.result.add_warning(
                f"Unusual max_retries value: {config.max_retries} (recommended: 1-5)",
                "failover.max_retries"
            )

    def _validate_cost_config(self, config: Any) -> None:
        """Validate cost configuration.

        Args:
            config: Cost config object
        """
        if config.daily_limit is not None:
            if config.daily_limit < 0:
                self.result.add_error(
                    "Daily limit cannot be negative",
                    "cost.daily_limit"
                )
            elif config.daily_limit < 1:
                self.result.add_warning(
                    f"Very low daily limit: ${config.daily_limit} - may cause frequent throttling",
                    "cost.daily_limit"
                )

        if config.warning_threshold < 0 or config.warning_threshold > 1:
            self.result.add_error(
                "Warning threshold must be between 0 and 1",
                "cost.warning_threshold"
            )

    def _is_valid_url(self, url: str) -> bool:
        """Check if string is a valid URL.

        Args:
            url: URL to validate

        Returns:
            True if valid URL format
        """
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        return bool(url_pattern.match(url))

    def _test_ollama_connection(self, config: Any) -> bool:
        """Test Ollama connectivity.

        Args:
            config: Ollama config

        Returns:
            True if connection successful
        """
        try:
            import httpx
            response = httpx.get(f"{config.endpoint}/api/tags", timeout=5)
            if response.status_code == 200:
                self.result.add_info("Ollama connection successful")
                return True
            else:
                self.result.add_warning(
                    f"Ollama endpoint responded with status {response.status_code}",
                    "ollama.endpoint"
                )
                return False
        except Exception as e:
            self.result.add_warning(
                f"Cannot connect to Ollama: {e}",
                "ollama.endpoint"
            )
            return False

    def _test_anthropic_connection(self, config: Any) -> bool:
        """Test Anthropic API connectivity.

        Args:
            config: Anthropic config

        Returns:
            True if connection successful
        """
        if not config.api_key or config.api_key.startswith("${"):
            self.result.add_info("Skipping Anthropic connectivity test (no API key)")
            return True

        try:
            import httpx
            headers = {
                "x-api-key": config.api_key,
                "anthropic-version": "2023-06-01"
            }
            # Just test API key validity with a minimal request
            response = httpx.get(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                timeout=5
            )
            # We expect 405 (method not allowed) or 400, not 401 (unauthorized)
            if response.status_code in [405, 400]:
                self.result.add_info("Anthropic API key is valid")
                return True
            elif response.status_code == 401:
                self.result.add_error("Anthropic API key is invalid", "anthropic.api_key")
                return False
            else:
                self.result.add_warning(
                    f"Unexpected Anthropic API response: {response.status_code}",
                    "anthropic.api_key"
                )
                return False
        except Exception as e:
            self.result.add_warning(
                f"Cannot test Anthropic connection: {e}",
                "anthropic.api_key"
            )
            return False

    def _test_openai_connection(self, config: Any) -> bool:
        """Test OpenAI API connectivity.

        Args:
            config: OpenAI config

        Returns:
            True if connection successful
        """
        if not config.api_key or config.api_key.startswith("${"):
            self.result.add_info("Skipping OpenAI connectivity test (no API key)")
            return True

        try:
            import httpx
            headers = {
                "Authorization": f"Bearer {config.api_key}"
            }
            response = httpx.get(
                "https://api.openai.com/v1/models",
                headers=headers,
                timeout=5
            )
            if response.status_code == 200:
                self.result.add_info("OpenAI API key is valid")
                return True
            elif response.status_code == 401:
                self.result.add_error("OpenAI API key is invalid", "openai.api_key")
                return False
            else:
                self.result.add_warning(
                    f"Unexpected OpenAI API response: {response.status_code}",
                    "openai.api_key"
                )
                return False
        except Exception as e:
            self.result.add_warning(
                f"Cannot test OpenAI connection: {e}",
                "openai.api_key"
            )
            return False


def validate_config_file(path: Path, test_connectivity: bool = False) -> ValidationResult:
    """Convenience function to validate a config file.

    Args:
        path: Path to config file
        test_connectivity: Whether to test provider connectivity

    Returns:
        ValidationResult object
    """
    validator = ConfigValidator()

    # Validate YAML syntax
    result = validator.validate_yaml_file(path)
    if not result.passed:
        return result

    # Load and validate settings
    try:
        from .settings import ConfigLoader
        loader = ConfigLoader(path.parent)
        settings = loader.load()
        result = validator.validate_settings(settings)

        # Test connectivity if requested
        if test_connectivity:
            validator.test_provider_connectivity("ollama", settings.ollama)
            validator.test_provider_connectivity("anthropic", settings.anthropic)
            validator.test_provider_connectivity("openai", settings.openai)

    except ValidationError as e:
        validator.result.add_error(f"Pydantic validation failed: {e}")
    except Exception as e:
        validator.result.add_error(f"Failed to load settings: {e}")

    return validator.result
