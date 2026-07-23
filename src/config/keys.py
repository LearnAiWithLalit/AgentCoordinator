"""API Key management with rotation and validation."""

import os
import re
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
from pydantic import BaseModel, Field


class APIKey(BaseModel):
    """Represents a single API key."""

    key: str
    provider: str
    label: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    usage_count: int = 0
    last_used: Optional[datetime] = None
    quota_limit: Optional[int] = None  # Requests per day
    is_active: bool = True

    def mask(self) -> str:
        """Return masked version of key for display.

        Returns:
            Masked key string
        """
        if len(self.key) <= 8:
            return "***"
        return f"{self.key[:4]}...{self.key[-4:]}"

    def increment_usage(self) -> None:
        """Increment usage counter and update last used timestamp."""
        self.usage_count += 1
        self.last_used = datetime.now()

    def has_quota_remaining(self) -> bool:
        """Check if key has quota remaining.

        Returns:
            True if quota available or no quota limit set
        """
        if self.quota_limit is None:
            return True
        return self.usage_count < self.quota_limit

    def reset_usage(self) -> None:
        """Reset usage counter (typically called daily)."""
        self.usage_count = 0


class KeyRotationStrategy(BaseModel):
    """Strategy for rotating API keys."""

    enabled: bool = True
    rotation_mode: str = Field(
        default="round_robin",
        pattern="^(round_robin|least_used|random)$"
    )
    rotate_on_quota: bool = True
    rotate_on_error: bool = True
    max_errors_per_key: int = 5


class KeyManager:
    """Manages API keys with rotation and validation."""

    def __init__(self, rotation_strategy: Optional[KeyRotationStrategy] = None):
        """Initialize key manager.

        Args:
            rotation_strategy: Strategy for key rotation
        """
        self._keys: Dict[str, List[APIKey]] = {}  # provider -> keys
        self._current_key_index: Dict[str, int] = {}  # provider -> index
        self.rotation_strategy = rotation_strategy or KeyRotationStrategy()
        self._load_keys_from_env()

    def _load_keys_from_env(self) -> None:
        """Load API keys from environment variables."""
        # Single key pattern: ANTHROPIC_API_KEY
        # Multiple keys pattern: ANTHROPIC_API_KEY_1, ANTHROPIC_API_KEY_2, etc.

        env_mappings = {
            "ANTHROPIC_API_KEY": "anthropic",
            "OPENAI_API_KEY": "openai",
            "GOOGLE_API_KEY": "google",
        }

        for env_prefix, provider in env_mappings.items():
            # Check for single key
            single_key = os.getenv(env_prefix)
            if single_key:
                self.add_key(provider, single_key, label="default")

            # Check for numbered keys
            i = 1
            while True:
                numbered_key = os.getenv(f"{env_prefix}_{i}")
                if not numbered_key:
                    break
                self.add_key(provider, numbered_key, label=f"key_{i}")
                i += 1

    def add_key(
        self,
        provider: str,
        key: str,
        label: Optional[str] = None,
        quota_limit: Optional[int] = None
    ) -> APIKey:
        """Add a new API key.

        Args:
            provider: Provider name (e.g., 'anthropic', 'openai')
            key: API key string
            label: Optional label for the key
            quota_limit: Optional daily quota limit

        Returns:
            Created APIKey object
        """
        api_key = APIKey(
            key=key,
            provider=provider,
            label=label,
            quota_limit=quota_limit
        )

        if provider not in self._keys:
            self._keys[provider] = []
            self._current_key_index[provider] = 0

        self._keys[provider].append(api_key)
        return api_key

    def remove_key(self, provider: str, key_or_label: str) -> bool:
        """Remove an API key.

        Args:
            provider: Provider name
            key_or_label: Either the key itself or its label

        Returns:
            True if key was removed
        """
        if provider not in self._keys:
            return False

        for i, api_key in enumerate(self._keys[provider]):
            if api_key.key == key_or_label or api_key.label == key_or_label:
                self._keys[provider].pop(i)
                return True

        return False

    def get_key(self, provider: str) -> Optional[APIKey]:
        """Get an active API key for a provider.

        Uses rotation strategy to select key.

        Args:
            provider: Provider name

        Returns:
            APIKey object or None if no keys available
        """
        if provider not in self._keys or not self._keys[provider]:
            return None

        keys = [k for k in self._keys[provider] if k.is_active and k.has_quota_remaining()]
        if not keys:
            return None

        # Apply rotation strategy
        if self.rotation_strategy.rotation_mode == "round_robin":
            idx = self._current_key_index[provider] % len(keys)
            key = keys[idx]
            self._current_key_index[provider] = (idx + 1) % len(keys)
        elif self.rotation_strategy.rotation_mode == "least_used":
            key = min(keys, key=lambda k: k.usage_count)
        else:  # random
            import random
            key = random.choice(keys)

        key.increment_usage()
        return key

    def list_keys(self, provider: Optional[str] = None) -> List[APIKey]:
        """List all keys for a provider or all providers.

        Args:
            provider: Optional provider to filter by

        Returns:
            List of APIKey objects
        """
        if provider:
            return self._keys.get(provider, []).copy()

        all_keys = []
        for keys in self._keys.values():
            all_keys.extend(keys)
        return all_keys

    def validate_key(self, provider: str, key: str) -> bool:
        """Validate API key format.

        Args:
            provider: Provider name
            key: API key to validate

        Returns:
            True if key format is valid
        """
        # Basic format validation
        if not key or len(key) < 10:
            return False

        # Provider-specific validation
        patterns = {
            "anthropic": r"^sk-ant-[a-zA-Z0-9\-_]{95,}$",
            "openai": r"^sk-[a-zA-Z0-9]{48,}$",
            "google": r"^[a-zA-Z0-9_\-]{39}$",
        }

        if provider in patterns:
            return bool(re.match(patterns[provider], key))

        return True  # Unknown provider, assume valid

    def deactivate_key(self, provider: str, key_or_label: str) -> bool:
        """Deactivate a key without removing it.

        Args:
            provider: Provider name
            key_or_label: Either the key itself or its label

        Returns:
            True if key was deactivated
        """
        if provider not in self._keys:
            return False

        for api_key in self._keys[provider]:
            if api_key.key == key_or_label or api_key.label == key_or_label:
                api_key.is_active = False
                return True

        return False

    def reset_daily_quotas(self) -> None:
        """Reset usage counters for all keys (call daily)."""
        for keys in self._keys.values():
            for key in keys:
                key.reset_usage()

    def get_key_status(self, provider: str) -> Dict:
        """Get status summary for a provider's keys.

        Args:
            provider: Provider name

        Returns:
            Dictionary with key status information
        """
        keys = self._keys.get(provider, [])
        active_keys = [k for k in keys if k.is_active and k.has_quota_remaining()]

        return {
            "provider": provider,
            "total_keys": len(keys),
            "active_keys": len(active_keys),
            "inactive_keys": len([k for k in keys if not k.is_active]),
            "quota_exceeded": len([k for k in keys if not k.has_quota_remaining()]),
            "total_usage": sum(k.usage_count for k in keys),
        }

    def export_keys_config(self) -> Dict:
        """Export keys configuration (for backup/migration).

        Returns:
            Dictionary with keys configuration
        """
        return {
            provider: [
                {
                    "label": k.label,
                    "masked_key": k.mask(),
                    "quota_limit": k.quota_limit,
                    "is_active": k.is_active,
                    "usage_count": k.usage_count,
                }
                for k in keys
            ]
            for provider, keys in self._keys.items()
        }


def load_keys_from_keyring(provider: str) -> List[str]:
    """Load API keys from system keyring (optional integration).

    Args:
        provider: Provider name

    Returns:
        List of API keys
    """
    try:
        import keyring
        service_name = f"ai-assistant-{provider}"
        username = os.getenv("USER", "default")
        key = keyring.get_password(service_name, username)
        return [key] if key else []
    except ImportError:
        return []


def save_key_to_keyring(provider: str, key: str) -> bool:
    """Save API key to system keyring (optional integration).

    Args:
        provider: Provider name
        key: API key to save

    Returns:
        True if saved successfully
    """
    try:
        import keyring
        service_name = f"ai-assistant-{provider}"
        username = os.getenv("USER", "default")
        keyring.set_password(service_name, username, key)
        return True
    except ImportError:
        return False
