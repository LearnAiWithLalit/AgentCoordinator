"""Utility tools for the Chat Agent."""

from __future__ import annotations

import asyncio
import logging
import math
import re
from datetime import datetime, timezone, timedelta
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Simple unit-conversion tables
# ---------------------------------------------------------------------------

_LENGTH = {
    "m": 1.0,
    "km": 1000.0,
    "cm": 0.01,
    "mm": 0.001,
    "mi": 1609.344,
    "yd": 0.9144,
    "ft": 0.3048,
    "in": 0.0254,
}

_WEIGHT = {
    "kg": 1.0,
    "g": 0.001,
    "mg": 1e-6,
    "lb": 0.453592,
    "oz": 0.0283495,
    "ton": 907.185,
    "tonne": 1000.0,
}

_TEMPERATURE_UNITS = {"c", "f", "k", "celsius", "fahrenheit", "kelvin"}

_UNIT_GROUPS = [_LENGTH, _WEIGHT]


class UtilityTools:
    """Utility tools: calculation, unit conversion, time, translation stubs."""

    # ------------------------------------------------------------------
    # Tool definitions
    # ------------------------------------------------------------------

    @classmethod
    def get_tool_definitions(cls) -> list[dict[str, Any]]:
        """Return tool definitions."""
        return [
            {
                "name": "calculate",
                "description": "Evaluate a mathematical expression and return its result.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Math expression, e.g. '2**10 + sqrt(144)'",
                        },
                    },
                    "required": ["expression"],
                },
            },
            {
                "name": "convert_units",
                "description": "Convert a numeric value from one unit to another.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "value": {"type": "number", "description": "Numeric value"},
                        "from_unit": {"type": "string", "description": "Source unit"},
                        "to_unit": {"type": "string", "description": "Target unit"},
                    },
                    "required": ["value", "from_unit", "to_unit"],
                },
            },
            {
                "name": "get_current_time",
                "description": "Get the current date and time, optionally in a specific timezone offset.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "utc_offset": {
                            "type": "number",
                            "description": "UTC offset in hours (e.g. 5.5 for IST, -5 for EST). Defaults to UTC.",
                        },
                    },
                },
            },
            {
                "name": "translate",
                "description": (
                    "Translate text between languages. Uses LLM knowledge for translation."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to translate"},
                        "from_lang": {"type": "string", "description": "Source language"},
                        "to_lang": {"type": "string", "description": "Target language"},
                    },
                    "required": ["text", "to_lang"],
                },
            },
        ]

    # ------------------------------------------------------------------
    # Implementations
    # ------------------------------------------------------------------

    @staticmethod
    async def calculate(expression: str) -> str:
        """Safely evaluate a math expression.

        Uses a restricted eval with only math builtins. No file or
        network access is possible.

        Args:
            expression: Math expression

        Returns:
            Result string
        """
        logger.debug("calculate: %s", expression)
        # Build safe namespace
        safe_ns: dict[str, Any] = {
            "__builtins__": {},
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum,
            "pow": pow,
            "int": int,
            "float": float,
        }
        # Expose all math module functions/constants
        for name in dir(math):
            if not name.startswith("_"):
                safe_ns[name] = getattr(math, name)

        try:
            result = eval(expression, safe_ns)  # noqa: S307
            return f"{expression} = {result}"
        except Exception as exc:
            return f"Could not evaluate '{expression}': {exc}"

    @staticmethod
    async def convert_units(
        value: float, from_unit: str, to_unit: str
    ) -> str:
        """Convert a value between units.

        Supports length, weight, and temperature conversions.

        Args:
            value: Numeric value
            from_unit: Source unit abbreviation
            to_unit: Target unit abbreviation

        Returns:
            Conversion result string
        """
        logger.debug("convert_units: %s %s -> %s", value, from_unit, to_unit)
        fu = from_unit.strip().lower()
        tu = to_unit.strip().lower()

        # Temperature special case
        temp_aliases = {"celsius": "c", "fahrenheit": "f", "kelvin": "k"}
        fu = temp_aliases.get(fu, fu)
        tu = temp_aliases.get(tu, tu)

        if fu in _TEMPERATURE_UNITS or tu in _TEMPERATURE_UNITS:
            return _convert_temperature(value, fu, tu)

        # General proportional conversion
        for group in _UNIT_GROUPS:
            if fu in group and tu in group:
                result = value * (group[fu] / group[tu])
                return f"{value} {from_unit} = {result:.6g} {to_unit}"

        return (
            f"Cannot convert from '{from_unit}' to '{to_unit}'. "
            "Supported: m, km, cm, mm, mi, ft, in, yd; "
            "kg, g, mg, lb, oz, ton, tonne; c, f, k."
        )

    @staticmethod
    async def get_current_time(utc_offset: float = 0) -> str:
        """Get current date/time string.

        Args:
            utc_offset: Hours offset from UTC (e.g. 5.5 for IST)

        Returns:
            Formatted datetime string
        """
        tz = timezone(timedelta(hours=utc_offset))
        now = datetime.now(tz)
        offset_label = f"UTC{utc_offset:+.1f}" if utc_offset else "UTC"
        return (
            f"Current date and time ({offset_label}): "
            f"{now.strftime('%Y-%m-%d %H:%M:%S %Z')}\n"
            f"Day of week: {now.strftime('%A')}"
        )

    @staticmethod
    async def translate(
        text: str, to_lang: str, from_lang: str = "auto"
    ) -> str:
        """Return a translation prompt for the LLM.

        Args:
            text: Text to translate
            to_lang: Target language
            from_lang: Source language ('auto' to detect)

        Returns:
            Translation prompt
        """
        logger.debug("translate: %s -> %s", from_lang, to_lang)
        source = f"from {from_lang} " if from_lang != "auto" else ""
        return (
            f"[Translation Request]\n"
            f"Translate the following text {source}to {to_lang}:\n\n"
            f"{text}\n\n"
            "Provide only the translated text, without extra commentary."
        )

    # ------------------------------------------------------------------
    # Dispatcher
    # ------------------------------------------------------------------

    async def dispatch(self, tool_name: str, args: dict[str, Any]) -> str:
        """Dispatch a tool call by name.

        Args:
            tool_name: Tool name
            args: Tool arguments

        Returns:
            Tool output string
        """
        dispatch_map = {
            "calculate": self.calculate,
            "convert_units": self.convert_units,
            "get_current_time": self.get_current_time,
            "translate": self.translate,
        }
        handler = dispatch_map.get(tool_name)
        if handler is None:
            raise ValueError(f"Unknown utility tool: {tool_name}")
        return await handler(**args)


# ---------------------------------------------------------------------------
# Temperature helpers
# ---------------------------------------------------------------------------

def _convert_temperature(value: float, fu: str, tu: str) -> str:
    """Convert between temperature scales.

    Args:
        value: Temperature value
        fu: Source unit (c/f/k)
        tu: Target unit (c/f/k)

    Returns:
        Conversion result string
    """
    # Normalise to Celsius first
    if fu == "c":
        celsius = value
    elif fu == "f":
        celsius = (value - 32) * 5 / 9
    elif fu == "k":
        celsius = value - 273.15
    else:
        return f"Unknown temperature unit: {fu}"

    # Convert from Celsius to target
    if tu == "c":
        result = celsius
    elif tu == "f":
        result = celsius * 9 / 5 + 32
    elif tu == "k":
        result = celsius + 273.15
    else:
        return f"Unknown temperature unit: {tu}"

    return f"{value} {fu.upper()} = {result:.2f} {tu.upper()}"
