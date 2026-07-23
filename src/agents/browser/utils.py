"""Utility functions for browser automation.

Helper functions for selector building, URL handling, and validation.
"""

import re
from enum import Enum
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, urlunparse


class SelectorStrategy(Enum):
    """Selector strategy for finding elements."""

    CSS = "css"
    XPATH = "xpath"
    TEXT = "text"
    ID = "id"
    CLASS = "class"
    ATTRIBUTE = "attribute"


def validate_selector(selector: str, strategy: SelectorStrategy = SelectorStrategy.CSS) -> bool:
    """Validate selector syntax.

    Args:
        selector: Selector string
        strategy: Selector strategy

    Returns:
        True if valid
    """
    if not selector or not selector.strip():
        return False

    if strategy == SelectorStrategy.CSS:
        # Basic CSS selector validation
        return bool(re.match(r'^[#.\[\]:\w\s\-\*\+\>\~\=\(\)\"\']+$', selector))
    elif strategy == SelectorStrategy.XPATH:
        # Basic XPath validation
        return selector.startswith(("/", "./", "//"))
    elif strategy == SelectorStrategy.TEXT:
        return True  # Any text is valid
    elif strategy == SelectorStrategy.ID:
        return bool(re.match(r'^[\w\-]+$', selector))
    elif strategy == SelectorStrategy.CLASS:
        return bool(re.match(r'^[\w\-]+$', selector))

    return True


def build_selector(
    *,
    id: Optional[str] = None,
    class_name: Optional[str] = None,
    tag: Optional[str] = None,
    attributes: Optional[dict[str, str]] = None,
    text: Optional[str] = None,
) -> str:
    """Build CSS selector from components.

    Args:
        id: Element ID
        class_name: Element class
        tag: Tag name
        attributes: Additional attributes
        text: Text content

    Returns:
        CSS selector string
    """
    parts = []

    if tag:
        parts.append(tag)

    if id:
        parts.append(f"#{id}")

    if class_name:
        parts.append(f".{class_name}")

    if attributes:
        for key, value in attributes.items():
            parts.append(f'[{key}="{value}"]')

    selector = "".join(parts) or "*"

    if text:
        # Playwright text selector syntax
        selector = f'{selector}:has-text("{text}")'

    return selector


def normalize_url(url: str, base_url: Optional[str] = None) -> str:
    """Normalize and validate URL.

    Args:
        url: URL to normalize
        base_url: Optional base URL for relative URLs

    Returns:
        Normalized URL
    """
    url = url.strip()

    # Add protocol if missing
    if not url.startswith(("http://", "https://", "file://")):
        if base_url:
            # Handle relative URL
            parsed_base = urlparse(base_url)
            if url.startswith("/"):
                # Absolute path
                url = f"{parsed_base.scheme}://{parsed_base.netloc}{url}"
            else:
                # Relative path
                base_path = parsed_base.path.rsplit("/", 1)[0]
                url = f"{parsed_base.scheme}://{parsed_base.netloc}{base_path}/{url}"
        else:
            # Assume https
            url = f"https://{url}"

    # Parse and rebuild to normalize
    parsed = urlparse(url)
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc.lower(),  # Lowercase domain
        parsed.path,
        parsed.params,
        parsed.query,
        parsed.fragment,
    ))

    return normalized


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """Sanitize filename for safe file system use.

    Args:
        filename: Filename to sanitize
        max_length: Maximum filename length

    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', "_", filename)

    # Remove leading/trailing whitespace and dots
    sanitized = sanitized.strip(" .")

    # Ensure not empty
    if not sanitized:
        sanitized = "unnamed"

    # Truncate to max length
    if len(sanitized) > max_length:
        name, ext = sanitized.rsplit(".", 1) if "." in sanitized else (sanitized, "")
        max_name_length = max_length - len(ext) - 1 if ext else max_length
        sanitized = f"{name[:max_name_length]}.{ext}" if ext else name[:max_length]

    return sanitized


def extract_domain(url: str) -> str:
    """Extract domain from URL.

    Args:
        url: URL string

    Returns:
        Domain name
    """
    parsed = urlparse(url)
    return parsed.netloc


def is_valid_url(url: str) -> bool:
    """Check if URL is valid.

    Args:
        url: URL to validate

    Returns:
        True if valid
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def get_selector_specificity(selector: str) -> int:
    """Calculate selector specificity score.

    Higher scores indicate more specific selectors.

    Args:
        selector: CSS selector

    Returns:
        Specificity score
    """
    score = 0

    # ID selectors (highest specificity)
    score += selector.count("#") * 100

    # Class, attribute, pseudo-class selectors
    score += selector.count(".") * 10
    score += selector.count("[") * 10
    score += selector.count(":") * 10

    # Element selectors (lowest specificity)
    # Rough approximation
    score += len(re.findall(r'\b\w+\b', selector))

    return score


def build_xpath_from_text(text: str, exact: bool = True) -> str:
    """Build XPath selector from text content.

    Args:
        text: Text to search for
        exact: Exact match vs contains

    Returns:
        XPath selector
    """
    if exact:
        return f'//*[text()="{text}"]'
    else:
        return f'//*[contains(text(), "{text}")]'


def wait_time_to_ms(wait_time: str) -> int:
    """Convert wait time string to milliseconds.

    Args:
        wait_time: Time string (e.g., "5s", "500ms", "1m")

    Returns:
        Milliseconds
    """
    wait_time = wait_time.strip().lower()

    if wait_time.endswith("ms"):
        return int(wait_time[:-2])
    elif wait_time.endswith("s"):
        return int(float(wait_time[:-1]) * 1000)
    elif wait_time.endswith("m"):
        return int(float(wait_time[:-1]) * 60000)
    else:
        # Assume milliseconds
        return int(wait_time)


def parse_viewport(viewport_str: str) -> dict[str, int]:
    """Parse viewport string to dimensions.

    Args:
        viewport_str: Viewport string (e.g., "1920x1080")

    Returns:
        Dict with width and height
    """
    match = re.match(r'(\d+)x(\d+)', viewport_str)
    if match:
        return {
            "width": int(match.group(1)),
            "height": int(match.group(2)),
        }
    else:
        raise ValueError(f"Invalid viewport format: {viewport_str}")


# Common viewport presets
VIEWPORT_PRESETS = {
    "mobile": {"width": 375, "height": 667},
    "mobile_landscape": {"width": 667, "height": 375},
    "tablet": {"width": 768, "height": 1024},
    "tablet_landscape": {"width": 1024, "height": 768},
    "desktop": {"width": 1920, "height": 1080},
    "desktop_small": {"width": 1366, "height": 768},
    "desktop_large": {"width": 2560, "height": 1440},
}


def get_viewport_preset(preset_name: str) -> dict[str, int]:
    """Get viewport dimensions from preset name.

    Args:
        preset_name: Preset name

    Returns:
        Viewport dimensions

    Raises:
        ValueError: If preset not found
    """
    preset = VIEWPORT_PRESETS.get(preset_name.lower())
    if not preset:
        raise ValueError(
            f"Unknown viewport preset: {preset_name}. "
            f"Available: {', '.join(VIEWPORT_PRESETS.keys())}"
        )
    return preset.copy()
