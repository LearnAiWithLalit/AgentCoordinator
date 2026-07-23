"""Chat mode management for the Hermes Chat Agent."""

from __future__ import annotations

import json
import logging
from enum import Enum
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# ChatMode enum
# ---------------------------------------------------------------------------

class ChatMode(str, Enum):
    """Available chat modes for the Chat Agent."""

    STANDARD = "standard"
    HERMES = "hermes"
    ASSISTANT = "assistant"
    TEACHER = "teacher"

    @classmethod
    def from_string(cls, value: str) -> Optional["ChatMode"]:
        """Parse a mode from a string, case-insensitive.

        Args:
            value: Mode name string

        Returns:
            ChatMode if found, None otherwise
        """
        value = value.strip().lower()
        for member in cls:
            if member.value == value:
                return member
        return None

    @classmethod
    def all_names(cls) -> list[str]:
        """Return all mode names as strings."""
        return [m.value for m in cls]


# ---------------------------------------------------------------------------
# Per-mode configuration
# ---------------------------------------------------------------------------

MODE_CONFIG: dict[ChatMode, dict[str, Any]] = {
    ChatMode.STANDARD: {
        "display_name": "Standard",
        "description": "Friendly, helpful general-purpose assistant",
        "provider_preference": None,          # Use system default
        "model_preference": None,             # Use provider default
        "temperature": 0.8,
        "force_provider": False,
        "emoji_allowed": True,
        "markdown": True,
        "personality_preset": "casual",
    },
    ChatMode.HERMES: {
        "display_name": "Hermes",
        "description": "Function-calling optimised mode via Hermes model on Ollama",
        "provider_preference": "ollama",       # Force Ollama
        "model_preference": "hermes-3-llama-3.1-8b",
        "temperature": 0.7,
        "force_provider": True,               # Must use Ollama
        "emoji_allowed": False,
        "markdown": True,
        "personality_preset": "professional",
    },
    ChatMode.ASSISTANT: {
        "display_name": "Assistant",
        "description": "Professional, concise, task-focused responses",
        "provider_preference": None,
        "model_preference": None,
        "temperature": 0.5,
        "force_provider": False,
        "emoji_allowed": False,
        "markdown": True,
        "personality_preset": "professional",
    },
    ChatMode.TEACHER: {
        "display_name": "Teacher",
        "description": "Step-by-step explanations with comprehension checks",
        "provider_preference": None,
        "model_preference": None,
        "temperature": 0.9,
        "force_provider": False,
        "emoji_allowed": True,
        "markdown": True,
        "personality_preset": "teacher",
    },
}

# Map of CLI switch commands → ChatMode
COMMAND_MAP: dict[str, ChatMode] = {
    "/hermes":    ChatMode.HERMES,
    "/standard":  ChatMode.STANDARD,
    "/assistant": ChatMode.ASSISTANT,
    "/teacher":   ChatMode.TEACHER,
}


# ---------------------------------------------------------------------------
# ModeManager
# ---------------------------------------------------------------------------

class ModeManager:
    """Manages chat mode state with optional persistence."""

    _PERSIST_FILE = Path.home() / ".aider" / "chat_mode.json"

    def __init__(self, default_mode: ChatMode = ChatMode.STANDARD):
        """Initialise the mode manager.

        Args:
            default_mode: Mode to use on startup
        """
        self._current_mode: ChatMode = default_mode
        self._mode_history: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def current_mode(self) -> ChatMode:
        """Currently active chat mode."""
        return self._current_mode

    @property
    def config(self) -> dict[str, Any]:
        """Configuration dict for the current mode."""
        return MODE_CONFIG[self._current_mode].copy()

    # ------------------------------------------------------------------
    # Mode switching
    # ------------------------------------------------------------------

    def switch_mode(self, mode: ChatMode) -> bool:
        """Switch to a new chat mode.

        Args:
            mode: Target mode

        Returns:
            True if the mode changed
        """
        if mode == self._current_mode:
            logger.info("Already in mode: %s", mode.value)
            return False

        previous = self._current_mode
        self._current_mode = mode
        self._mode_history.append({"from": previous.value, "to": mode.value})
        logger.info("Chat mode switched: %s → %s", previous.value, mode.value)
        return True

    def switch_by_command(self, command: str) -> Optional[ChatMode]:
        """Handle a /command string and switch mode if recognised.

        Supports:
            /hermes, /standard, /assistant, /teacher
            /mode <name>

        Args:
            command: Raw command string from the user

        Returns:
            New ChatMode if a switch happened, None otherwise
        """
        cmd = command.strip().lower()

        # Direct command lookup
        if cmd in COMMAND_MAP:
            target = COMMAND_MAP[cmd]
            self.switch_mode(target)
            return target

        # Generic /mode <name>
        if cmd.startswith("/mode "):
            name = cmd[len("/mode "):].strip()
            target = ChatMode.from_string(name)
            if target is not None:
                self.switch_mode(target)
                return target
            logger.warning("Unknown mode: %s", name)

        return None

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self) -> None:
        """Persist current mode to disk."""
        try:
            self._PERSIST_FILE.parent.mkdir(parents=True, exist_ok=True)
            data = {"mode": self._current_mode.value}
            with open(self._PERSIST_FILE, "w") as fh:
                json.dump(data, fh)
            logger.debug("Mode saved: %s", self._current_mode.value)
        except Exception as exc:
            logger.warning("Could not save chat mode: %s", exc)

    def load(self) -> bool:
        """Load persisted mode from disk.

        Returns:
            True if a mode was loaded successfully
        """
        try:
            if self._PERSIST_FILE.exists():
                with open(self._PERSIST_FILE) as fh:
                    data = json.load(fh)
                mode = ChatMode.from_string(data.get("mode", ""))
                if mode is not None:
                    self._current_mode = mode
                    logger.info("Loaded persisted chat mode: %s", mode.value)
                    return True
        except Exception as exc:
            logger.warning("Could not load chat mode: %s", exc)
        return False

    # ------------------------------------------------------------------
    # Info helpers
    # ------------------------------------------------------------------

    def get_mode_info(self) -> dict[str, Any]:
        """Return a user-friendly dict describing the current mode."""
        cfg = self.config
        return {
            "mode": self._current_mode.value,
            "display_name": cfg["display_name"],
            "description": cfg["description"],
            "provider": cfg["provider_preference"] or "auto",
            "model": cfg["model_preference"] or "default",
            "history": self._mode_history[-5:],   # last 5 switches
        }

    @staticmethod
    def list_modes() -> list[dict[str, str]]:
        """Return info for all available modes."""
        return [
            {
                "mode": mode.value,
                "display_name": MODE_CONFIG[mode]["display_name"],
                "description": MODE_CONFIG[mode]["description"],
            }
            for mode in ChatMode
        ]
