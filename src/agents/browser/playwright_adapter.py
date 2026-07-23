"""Playwright adapter for browser automation.

Primary implementation using Playwright for browser automation.
Supports Chromium, Firefox, and WebKit browsers.
"""

import asyncio
import logging
from typing import Any, Optional

from .base_browser import (
    BaseBrowserAdapter,
    BrowserConfig,
    BrowserError,
    BrowserType,
    ElementInfo,
    ElementNotFoundError,
    NavigationError,
    PerformanceMetrics,
    TimeoutError,
    WaitCondition,
)

logger = logging.getLogger(__name__)

try:
    from playwright.async_api import Browser, BrowserContext, Page, async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning("Playwright not installed. Run: pip install playwright && playwright install")


class PlaywrightAdapter(BaseBrowserAdapter):
    """Playwright browser automation adapter."""

    def __init__(self, config: Optional[BrowserConfig] = None):
        """Initialize Playwright adapter.

        Args:
            config: Browser configuration
        """
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError(
                "Playwright is not installed. Install with: pip install playwright && playwright install"
            )

        super().__init__(config)
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._contexts: dict[str, BrowserContext] = {}
        self._pages: dict[str, Page] = {}
        self._console_logs: dict[str, list[dict[str, Any]]] = {}
        self._context_counter = 0
        self._page_counter = 0

    async def initialize(self) -> None:
        """Initialize Playwright browser."""
        try:
            self._playwright = await async_playwright().start()

            # Launch browser based on type
            browser_type = self.config.browser_type
            if browser_type == BrowserType.CHROMIUM:
                browser_launcher = self._playwright.chromium
            elif browser_type == BrowserType.FIREFOX:
                browser_launcher = self._playwright.firefox
            elif browser_type == BrowserType.WEBKIT:
                browser_launcher = self._playwright.webkit
            else:
                browser_launcher = self._playwright.chromium

            self._browser = await browser_launcher.launch(
                headless=self.config.headless,
                slow_mo=self.config.slow_mo,
            )

            self._initialized = True
            logger.info(f"Playwright browser initialized: {browser_type.value}")

        except Exception as e:
            logger.error(f"Failed to initialize Playwright: {e}")
            raise BrowserError(f"Initialization failed: {e}")

    async def cleanup(self) -> None:
        """Clean up Playwright resources."""
        try:
            # Close all pages
            for page in list(self._pages.values()):
                await page.close()
            self._pages.clear()

            # Close all contexts
            for context in list(self._contexts.values()):
                await context.close()
            self._contexts.clear()

            # Close browser
            if self._browser:
                await self._browser.close()

            # Stop playwright
            if self._playwright:
                await self._playwright.stop()

            self._initialized = False
            logger.info("Playwright cleaned up")

        except Exception as e:
            logger.error(f"Cleanup error: {e}")

    async def create_context(self) -> str:
        """Create new browser context."""
        if not self._browser:
            raise BrowserError("Browser not initialized")

        context_id = f"ctx_{self._context_counter}"
        self._context_counter += 1

        context = await self._browser.new_context(
            viewport={
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            user_agent=self.config.user_agent,
            locale=self.config.locale,
            timezone_id=self.config.timezone,
        )

        self._contexts[context_id] = context
        logger.debug(f"Created context: {context_id}")

        return context_id

    async def close_context(self, context_id: str) -> None:
        """Close browser context."""
        if context_id not in self._contexts:
            raise BrowserError(f"Context not found: {context_id}")

        context = self._contexts[context_id]

        # Close all pages in this context
        pages_to_close = [
            page_id for page_id, page in self._pages.items()
            if page.context == context
        ]
        for page_id in pages_to_close:
            await self.close_page(page_id)

        await context.close()
        del self._contexts[context_id]
        logger.debug(f"Closed context: {context_id}")

    async def create_page(self, context_id: str) -> str:
        """Create new page in context."""
        if context_id not in self._contexts:
            raise BrowserError(f"Context not found: {context_id}")

        page_id = f"page_{self._page_counter}"
        self._page_counter += 1

        context = self._contexts[context_id]
        page = await context.new_page()

        # Set default timeout
        page.set_default_timeout(self.config.timeout)

        # Setup console logging
        self._console_logs[page_id] = []
        page.on("console", lambda msg: self._console_logs[page_id].append({
            "type": msg.type,
            "text": msg.text,
            "location": msg.location,
        }))

        self._pages[page_id] = page
        logger.debug(f"Created page: {page_id}")

        return page_id

    async def close_page(self, page_id: str) -> None:
        """Close page."""
        if page_id not in self._pages:
            raise BrowserError(f"Page not found: {page_id}")

        page = self._pages[page_id]
        await page.close()

        del self._pages[page_id]
        if page_id in self._console_logs:
            del self._console_logs[page_id]

        logger.debug(f"Closed page: {page_id}")

    def _get_page(self, page_id: str) -> Page:
        """Get page by ID."""
        if page_id not in self._pages:
            raise BrowserError(f"Page not found: {page_id}")
        return self._pages[page_id]

    # Navigation methods
    async def navigate(
        self, page_id: str, url: str, wait_until: WaitCondition = WaitCondition.LOAD
    ) -> None:
        """Navigate to URL."""
        page = self._get_page(page_id)

        try:
            await page.goto(url, wait_until=wait_until.value)
            logger.debug(f"Navigated to: {url}")
        except Exception as e:
            raise NavigationError(f"Failed to navigate to {url}: {e}")

    async def go_back(self, page_id: str) -> None:
        """Navigate back."""
        page = self._get_page(page_id)
        await page.go_back()

    async def go_forward(self, page_id: str) -> None:
        """Navigate forward."""
        page = self._get_page(page_id)
        await page.go_forward()

    async def reload(self, page_id: str) -> None:
        """Reload page."""
        page = self._get_page(page_id)
        await page.reload()

    async def get_url(self, page_id: str) -> str:
        """Get current URL."""
        page = self._get_page(page_id)
        return page.url

    # Interaction methods
    async def click(self, page_id: str, selector: str, timeout: Optional[int] = None) -> None:
        """Click element."""
        page = self._get_page(page_id)

        try:
            await page.click(selector, timeout=timeout or self.config.timeout)
        except Exception as e:
            raise ElementNotFoundError(f"Failed to click {selector}: {e}")

    async def type_text(
        self, page_id: str, selector: str, text: str, delay: int = 0
    ) -> None:
        """Type text into element."""
        page = self._get_page(page_id)

        try:
            await page.type(selector, text, delay=delay)
        except Exception as e:
            raise ElementNotFoundError(f"Failed to type into {selector}: {e}")

    async def select_option(self, page_id: str, selector: str, value: str) -> None:
        """Select option from dropdown."""
        page = self._get_page(page_id)

        try:
            await page.select_option(selector, value)
        except Exception as e:
            raise ElementNotFoundError(f"Failed to select option in {selector}: {e}")

    async def hover(self, page_id: str, selector: str) -> None:
        """Hover over element."""
        page = self._get_page(page_id)

        try:
            await page.hover(selector)
        except Exception as e:
            raise ElementNotFoundError(f"Failed to hover over {selector}: {e}")

    async def scroll(self, page_id: str, x: int, y: int) -> None:
        """Scroll page."""
        page = self._get_page(page_id)
        await page.evaluate(f"window.scrollTo({x}, {y})")

    # Inspection methods
    async def screenshot(
        self,
        page_id: str,
        path: str,
        selector: Optional[str] = None,
        full_page: bool = False,
    ) -> None:
        """Take screenshot."""
        page = self._get_page(page_id)

        try:
            if selector:
                element = await page.query_selector(selector)
                if not element:
                    raise ElementNotFoundError(f"Element not found: {selector}")
                await element.screenshot(path=path)
            else:
                await page.screenshot(path=path, full_page=full_page)

            logger.debug(f"Screenshot saved to: {path}")
        except Exception as e:
            raise BrowserError(f"Screenshot failed: {e}")

    async def get_text(self, page_id: str, selector: str) -> str:
        """Get element text content."""
        page = self._get_page(page_id)

        try:
            element = await page.query_selector(selector)
            if not element:
                raise ElementNotFoundError(f"Element not found: {selector}")
            return await element.text_content() or ""
        except ElementNotFoundError:
            raise
        except Exception as e:
            raise BrowserError(f"Failed to get text: {e}")

    async def get_attribute(
        self, page_id: str, selector: str, attribute: str
    ) -> Optional[str]:
        """Get element attribute."""
        page = self._get_page(page_id)

        try:
            element = await page.query_selector(selector)
            if not element:
                raise ElementNotFoundError(f"Element not found: {selector}")
            return await element.get_attribute(attribute)
        except ElementNotFoundError:
            raise
        except Exception as e:
            raise BrowserError(f"Failed to get attribute: {e}")

    async def get_html(self, page_id: str, selector: Optional[str] = None) -> str:
        """Get HTML content."""
        page = self._get_page(page_id)

        try:
            if selector:
                element = await page.query_selector(selector)
                if not element:
                    raise ElementNotFoundError(f"Element not found: {selector}")
                return await element.inner_html()
            else:
                return await page.content()
        except ElementNotFoundError:
            raise
        except Exception as e:
            raise BrowserError(f"Failed to get HTML: {e}")

    async def get_element_info(self, page_id: str, selector: str) -> ElementInfo:
        """Get detailed element information."""
        page = self._get_page(page_id)

        try:
            element = await page.query_selector(selector)
            if not element:
                raise ElementNotFoundError(f"Element not found: {selector}")

            # Get element details
            text = await element.text_content() or ""
            html = await element.inner_html()
            tag_name = await element.evaluate("el => el.tagName")
            is_visible = await element.is_visible()
            is_enabled = await element.is_enabled()
            bounding_box = await element.bounding_box()

            # Get attributes
            attributes = await element.evaluate("""
                el => {
                    const attrs = {};
                    for (const attr of el.attributes) {
                        attrs[attr.name] = attr.value;
                    }
                    return attrs;
                }
            """)

            return ElementInfo(
                text=text,
                html=html,
                tag_name=tag_name.lower(),
                attributes=attributes,
                is_visible=is_visible,
                is_enabled=is_enabled,
                bounding_box=bounding_box,
            )

        except ElementNotFoundError:
            raise
        except Exception as e:
            raise BrowserError(f"Failed to get element info: {e}")

    async def evaluate_js(self, page_id: str, script: str) -> Any:
        """Execute JavaScript."""
        page = self._get_page(page_id)

        try:
            return await page.evaluate(script)
        except Exception as e:
            raise BrowserError(f"JavaScript evaluation failed: {e}")

    async def get_console_logs(self, page_id: str) -> list[dict[str, Any]]:
        """Get console logs."""
        return self._console_logs.get(page_id, []).copy()

    # Analysis methods
    async def wait_for_selector(
        self, page_id: str, selector: str, timeout: Optional[int] = None
    ) -> None:
        """Wait for selector to appear."""
        page = self._get_page(page_id)

        try:
            await page.wait_for_selector(selector, timeout=timeout or self.config.timeout)
        except Exception as e:
            raise TimeoutError(f"Timeout waiting for {selector}: {e}")

    async def find_elements(self, page_id: str, selector: str) -> list[str]:
        """Find all matching elements."""
        page = self._get_page(page_id)

        try:
            elements = await page.query_selector_all(selector)
            return [f"{page_id}_el_{i}" for i in range(len(elements))]
        except Exception as e:
            raise BrowserError(f"Failed to find elements: {e}")

    async def is_visible(self, page_id: str, selector: str) -> bool:
        """Check if element is visible."""
        page = self._get_page(page_id)

        try:
            element = await page.query_selector(selector)
            if not element:
                return False
            return await element.is_visible()
        except Exception:
            return False

    async def is_enabled(self, page_id: str, selector: str) -> bool:
        """Check if element is enabled."""
        page = self._get_page(page_id)

        try:
            element = await page.query_selector(selector)
            if not element:
                return False
            return await element.is_enabled()
        except Exception:
            return False

    async def get_performance_metrics(self, page_id: str) -> PerformanceMetrics:
        """Get page performance metrics."""
        page = self._get_page(page_id)

        try:
            metrics = await page.evaluate("""
                () => {
                    const perf = performance.timing;
                    const entries = performance.getEntriesByType('resource');
                    return {
                        loadTime: perf.loadEventEnd - perf.navigationStart,
                        domContentLoaded: perf.domContentLoadedEventEnd - perf.navigationStart,
                        firstPaint: performance.getEntriesByType('paint')[0]?.startTime || 0,
                        firstContentfulPaint: performance.getEntriesByType('paint')[1]?.startTime || 0,
                        resourcesLoaded: entries.length
                    };
                }
            """)

            return PerformanceMetrics(
                load_time=metrics["loadTime"],
                dom_content_loaded=metrics["domContentLoaded"],
                first_paint=metrics["firstPaint"],
                first_contentful_paint=metrics["firstContentfulPaint"],
                resources_loaded=metrics["resourcesLoaded"],
            )

        except Exception as e:
            raise BrowserError(f"Failed to get performance metrics: {e}")
