"""Browser automation integration layer.

Provides an adapter-based architecture for browser automation tools.
Default implementation uses Playwright, with fallback support for
Puppeteer and Selenium.

Quick Start:
    >>> from src.agents.browser import BrowserSessionManager, PlaywrightAdapter
    >>> adapter = PlaywrightAdapter()
    >>> manager = BrowserSessionManager(adapter)
    >>> session_id = await manager.create_session()
    >>> await manager.navigate(session_id, "https://example.com")
"""

from .base_browser import BaseBrowserAdapter, BrowserError, ElementNotFoundError
from .playwright_adapter import PlaywrightAdapter
from .session import BrowserSession, BrowserSessionManager
from .utils import (
    SelectorStrategy,
    build_selector,
    normalize_url,
    sanitize_filename,
    validate_selector,
)

__all__ = [
    # Core
    "BaseBrowserAdapter",
    "BrowserError",
    "ElementNotFoundError",
    # Adapters
    "PlaywrightAdapter",
    # Session
    "BrowserSession",
    "BrowserSessionManager",
    # Utilities
    "SelectorStrategy",
    "build_selector",
    "normalize_url",
    "sanitize_filename",
    "validate_selector",
]
