"""Abstract base class for browser automation adapters.

Provides a consistent interface for different browser automation tools
(Playwright, Puppeteer, Selenium, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional


class BrowserType(Enum):
    """Supported browser types."""

    CHROMIUM = "chromium"
    FIREFOX = "firefox"
    WEBKIT = "webkit"
    CHROME = "chrome"
    EDGE = "edge"


class WaitCondition(Enum):
    """Wait conditions for page operations."""

    LOAD = "load"
    DOMCONTENTLOADED = "domcontentloaded"
    NETWORKIDLE = "networkidle"


@dataclass
class BrowserConfig:
    """Browser configuration."""

    browser_type: BrowserType = BrowserType.CHROMIUM
    headless: bool = True
    viewport_width: int = 1920
    viewport_height: int = 1080
    timeout: int = 30000  # milliseconds
    slow_mo: int = 0  # milliseconds
    user_agent: Optional[str] = None
    locale: str = "en-US"
    timezone: str = "America/New_York"


@dataclass
class ElementInfo:
    """Information about a DOM element."""

    text: str
    html: str
    tag_name: str
    attributes: dict[str, str]
    is_visible: bool
    is_enabled: bool
    bounding_box: Optional[dict[str, float]] = None


@dataclass
class PerformanceMetrics:
    """Page performance metrics."""

    load_time: float
    dom_content_loaded: float
    first_paint: float
    first_contentful_paint: float
    resources_loaded: int


class BrowserError(Exception):
    """Base exception for browser operations."""

    pass


class ElementNotFoundError(BrowserError):
    """Element not found in DOM."""

    pass


class TimeoutError(BrowserError):
    """Operation timed out."""

    pass


class NavigationError(BrowserError):
    """Navigation failed."""

    pass


class BaseBrowserAdapter(ABC):
    """Abstract base class for browser automation adapters."""

    def __init__(self, config: Optional[BrowserConfig] = None):
        """Initialize adapter.

        Args:
            config: Browser configuration
        """
        self.config = config or BrowserConfig()
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize browser and resources."""
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """Clean up browser resources."""
        pass

    @abstractmethod
    async def create_context(self) -> str:
        """Create a new browser context.

        Returns:
            Context ID
        """
        pass

    @abstractmethod
    async def close_context(self, context_id: str) -> None:
        """Close a browser context.

        Args:
            context_id: Context ID to close
        """
        pass

    @abstractmethod
    async def create_page(self, context_id: str) -> str:
        """Create a new page in context.

        Args:
            context_id: Context ID

        Returns:
            Page ID
        """
        pass

    @abstractmethod
    async def close_page(self, page_id: str) -> None:
        """Close a page.

        Args:
            page_id: Page ID to close
        """
        pass

    # Navigation methods
    @abstractmethod
    async def navigate(
        self, page_id: str, url: str, wait_until: WaitCondition = WaitCondition.LOAD
    ) -> None:
        """Navigate to URL.

        Args:
            page_id: Page ID
            url: Target URL
            wait_until: Wait condition
        """
        pass

    @abstractmethod
    async def go_back(self, page_id: str) -> None:
        """Navigate back.

        Args:
            page_id: Page ID
        """
        pass

    @abstractmethod
    async def go_forward(self, page_id: str) -> None:
        """Navigate forward.

        Args:
            page_id: Page ID
        """
        pass

    @abstractmethod
    async def reload(self, page_id: str) -> None:
        """Reload page.

        Args:
            page_id: Page ID
        """
        pass

    @abstractmethod
    async def get_url(self, page_id: str) -> str:
        """Get current URL.

        Args:
            page_id: Page ID

        Returns:
            Current URL
        """
        pass

    # Interaction methods
    @abstractmethod
    async def click(self, page_id: str, selector: str, timeout: Optional[int] = None) -> None:
        """Click element.

        Args:
            page_id: Page ID
            selector: CSS selector
            timeout: Optional timeout override
        """
        pass

    @abstractmethod
    async def type_text(
        self, page_id: str, selector: str, text: str, delay: int = 0
    ) -> None:
        """Type text into element.

        Args:
            page_id: Page ID
            selector: CSS selector
            text: Text to type
            delay: Delay between keystrokes (ms)
        """
        pass

    @abstractmethod
    async def select_option(
        self, page_id: str, selector: str, value: str
    ) -> None:
        """Select option from dropdown.

        Args:
            page_id: Page ID
            selector: CSS selector
            value: Option value
        """
        pass

    @abstractmethod
    async def hover(self, page_id: str, selector: str) -> None:
        """Hover over element.

        Args:
            page_id: Page ID
            selector: CSS selector
        """
        pass

    @abstractmethod
    async def scroll(self, page_id: str, x: int, y: int) -> None:
        """Scroll page.

        Args:
            page_id: Page ID
            x: Horizontal scroll
            y: Vertical scroll
        """
        pass

    # Inspection methods
    @abstractmethod
    async def screenshot(
        self,
        page_id: str,
        path: str,
        selector: Optional[str] = None,
        full_page: bool = False,
    ) -> None:
        """Take screenshot.

        Args:
            page_id: Page ID
            path: Save path
            selector: Optional element selector for partial screenshot
            full_page: Capture full scrollable page
        """
        pass

    @abstractmethod
    async def get_text(self, page_id: str, selector: str) -> str:
        """Get element text content.

        Args:
            page_id: Page ID
            selector: CSS selector

        Returns:
            Text content
        """
        pass

    @abstractmethod
    async def get_attribute(
        self, page_id: str, selector: str, attribute: str
    ) -> Optional[str]:
        """Get element attribute.

        Args:
            page_id: Page ID
            selector: CSS selector
            attribute: Attribute name

        Returns:
            Attribute value or None
        """
        pass

    @abstractmethod
    async def get_html(self, page_id: str, selector: Optional[str] = None) -> str:
        """Get HTML content.

        Args:
            page_id: Page ID
            selector: Optional element selector (defaults to full page)

        Returns:
            HTML content
        """
        pass

    @abstractmethod
    async def get_element_info(self, page_id: str, selector: str) -> ElementInfo:
        """Get detailed element information.

        Args:
            page_id: Page ID
            selector: CSS selector

        Returns:
            Element information
        """
        pass

    @abstractmethod
    async def evaluate_js(self, page_id: str, script: str) -> Any:
        """Execute JavaScript.

        Args:
            page_id: Page ID
            script: JavaScript code

        Returns:
            Script result
        """
        pass

    @abstractmethod
    async def get_console_logs(self, page_id: str) -> list[dict[str, Any]]:
        """Get console logs.

        Args:
            page_id: Page ID

        Returns:
            List of console messages
        """
        pass

    # Analysis methods
    @abstractmethod
    async def wait_for_selector(
        self, page_id: str, selector: str, timeout: Optional[int] = None
    ) -> None:
        """Wait for selector to appear.

        Args:
            page_id: Page ID
            selector: CSS selector
            timeout: Optional timeout override
        """
        pass

    @abstractmethod
    async def find_elements(self, page_id: str, selector: str) -> list[str]:
        """Find all matching elements.

        Args:
            page_id: Page ID
            selector: CSS selector

        Returns:
            List of element handles/IDs
        """
        pass

    @abstractmethod
    async def is_visible(self, page_id: str, selector: str) -> bool:
        """Check if element is visible.

        Args:
            page_id: Page ID
            selector: CSS selector

        Returns:
            True if visible
        """
        pass

    @abstractmethod
    async def is_enabled(self, page_id: str, selector: str) -> bool:
        """Check if element is enabled.

        Args:
            page_id: Page ID
            selector: CSS selector

        Returns:
            True if enabled
        """
        pass

    @abstractmethod
    async def get_performance_metrics(self, page_id: str) -> PerformanceMetrics:
        """Get page performance metrics.

        Args:
            page_id: Page ID

        Returns:
            Performance metrics
        """
        pass

    def is_initialized(self) -> bool:
        """Check if adapter is initialized.

        Returns:
            True if initialized
        """
        return self._initialized
