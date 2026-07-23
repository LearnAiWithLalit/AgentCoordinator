"""Personality system for the Chat Agent."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Personality trait constants
# ---------------------------------------------------------------------------

TRAIT_MIN = 1
TRAIT_MAX = 5


def _clamp(value: int) -> int:
    return max(TRAIT_MIN, min(TRAIT_MAX, value))


# ---------------------------------------------------------------------------
# Personality presets
# ---------------------------------------------------------------------------

PRESETS: dict[str, dict[str, int]] = {
    "casual": {
        "friendliness": 5,
        "formality": 1,
        "verbosity": 3,
        "humor": 4,
        "technical_depth": 2,
    },
    "professional": {
        "friendliness": 3,
        "formality": 5,
        "verbosity": 2,
        "humor": 1,
        "technical_depth": 4,
    },
    "teacher": {
        "friendliness": 4,
        "formality": 3,
        "verbosity": 5,
        "humor": 3,
        "technical_depth": 4,
    },
    "assistant": {
        "friendliness": 3,
        "formality": 4,
        "verbosity": 2,
        "humor": 1,
        "technical_depth": 3,
    },
}


# ---------------------------------------------------------------------------
# Personality dataclass
# ---------------------------------------------------------------------------

@dataclass
class Personality:
    """Personality trait profile for the Chat Agent.

    All traits are on a 1-5 scale:
        1 = minimum expression of the trait
        5 = maximum expression of the trait
    """

    friendliness: int = 4     # Warmth / rapport
    formality: int = 2        # Formal language vs casual
    verbosity: int = 3        # Brief vs detailed answers
    humor: int = 2            # Dry vs playful
    technical_depth: int = 3  # Accessible vs highly technical

    # Internal bookkeeping
    _preset_name: str = field(default="custom", repr=False, compare=False)

    def __post_init__(self) -> None:
        self.friendliness = _clamp(self.friendliness)
        self.formality = _clamp(self.formality)
        self.verbosity = _clamp(self.verbosity)
        self.humor = _clamp(self.humor)
        self.technical_depth = _clamp(self.technical_depth)

    # ------------------------------------------------------------------
    # Factory helpers
    # ------------------------------------------------------------------

    @classmethod
    def from_preset(cls, preset: str) -> "Personality":
        """Create a Personality from a named preset.

        Args:
            preset: Preset name ('casual', 'professional', 'teacher', 'assistant')

        Returns:
            Personality instance

        Raises:
            ValueError: If preset is unknown
        """
        if preset not in PRESETS:
            raise ValueError(
                f"Unknown preset '{preset}'. "
                f"Available: {', '.join(PRESETS)}"
            )
        p = cls(**PRESETS[preset])
        p._preset_name = preset
        return p

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Personality":
        """Create a Personality from a trait dictionary."""
        valid_keys = {"friendliness", "formality", "verbosity", "humor", "technical_depth"}
        traits = {k: int(v) for k, v in data.items() if k in valid_keys}
        return cls(**traits)

    # ------------------------------------------------------------------
    # Trait updates
    # ------------------------------------------------------------------

    def set_trait(self, trait: str, value: int) -> bool:
        """Update a single trait.

        Args:
            trait: Trait name
            value: New value (1-5)

        Returns:
            True if the trait was updated
        """
        valid_traits = {"friendliness", "formality", "verbosity", "humor", "technical_depth"}
        if trait not in valid_traits:
            logger.warning("Unknown personality trait: %s", trait)
            return False
        setattr(self, trait, _clamp(value))
        self._preset_name = "custom"
        logger.debug("Personality trait updated: %s = %d", trait, _clamp(value))
        return True

    def parse_and_apply(self, args: str) -> list[str]:
        """Parse 'trait=value ...' string and apply changes.

        Args:
            args: e.g. "friendly=5 formal=1 humor=3"

        Returns:
            List of error messages for invalid tokens (empty = all ok)
        """
        errors: list[str] = []
        # Support shorthand aliases
        aliases = {
            "friendly": "friendliness",
            "formal": "formality",
            "verbose": "verbosity",
            "tech": "technical_depth",
            "depth": "technical_depth",
        }
        for token in args.split():
            if "=" not in token:
                errors.append(f"Expected 'trait=value', got '{token}'")
                continue
            key, _, raw_val = token.partition("=")
            key = key.strip().lower()
            key = aliases.get(key, key)
            try:
                val = int(raw_val.strip())
            except ValueError:
                errors.append(f"Non-integer value for '{key}': '{raw_val}'")
                continue
            if not self.set_trait(key, val):
                errors.append(f"Unknown trait: '{key}'")
        return errors

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serialisable dictionary."""
        d = asdict(self)
        d["_preset_name"] = self._preset_name
        return d

    # ------------------------------------------------------------------
    # Prompt generation
    # ------------------------------------------------------------------

    def build_personality_prompt_section(self) -> str:
        """Generate a paragraph describing the current personality for injection
        into a system prompt.

        Returns:
            Multi-line string describing the personality
        """
        lines: list[str] = []

        # Friendliness
        if self.friendliness >= 4:
            lines.append("Be warm, friendly, and encouraging in all responses.")
        elif self.friendliness <= 2:
            lines.append("Maintain a neutral, professional tone without excessive warmth.")

        # Formality
        if self.formality >= 4:
            lines.append("Use formal, precise language. Avoid contractions and slang.")
        elif self.formality <= 2:
            lines.append("Use casual, conversational language. Contractions are fine.")

        # Verbosity
        if self.verbosity >= 4:
            lines.append(
                "Provide thorough, detailed explanations. Include examples and context."
            )
        elif self.verbosity <= 2:
            lines.append("Keep responses concise. Avoid unnecessary padding.")

        # Humor
        if self.humor >= 4:
            lines.append(
                "Feel free to add light humour, wordplay, or fun analogies where appropriate."
            )
        elif self.humor <= 1:
            lines.append("Stay focused and businesslike; skip jokes or playful asides.")

        # Technical depth
        if self.technical_depth >= 4:
            lines.append(
                "Don't shy away from technical detail, jargon, or advanced concepts."
            )
        elif self.technical_depth <= 2:
            lines.append(
                "Use simple language and analogies; assume a non-technical audience."
            )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    _PERSIST_FILE = Path.home() / ".aider" / "personality.json"

    def save(self) -> None:
        """Persist personality traits to disk."""
        try:
            self._PERSIST_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(self._PERSIST_FILE, "w") as fh:
                json.dump(self.to_dict(), fh, indent=2)
            logger.debug("Personality saved.")
        except Exception as exc:
            logger.warning("Could not save personality: %s", exc)

    @classmethod
    def load(cls) -> Optional["Personality"]:
        """Load personality from disk.

        Returns:
            Personality instance or None if no file found
        """
        try:
            if cls._PERSIST_FILE.exists():
                with open(cls._PERSIST_FILE) as fh:
                    data = json.load(fh)
                preset = data.pop("_preset_name", "custom")
                p = cls.from_dict(data)
                p._preset_name = preset
                logger.info("Loaded personality from disk (preset: %s)", preset)
                return p
        except Exception as exc:
            logger.warning("Could not load personality: %s", exc)
        return None
