"""Enhanced browser agent implementation with full Playwright integration.

Provides comprehensive browser automation capabilities including:
- Page navigation and interaction
- Screenshot capture and element inspection
- Console log monitoring
- Performance metrics
- Accessibility testing support
"""

import logging
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from ..providers.base import BaseProvider
from .base import AgentContext, BaseAgent
from .browser import (
    BrowserError,
    BrowserSessionManager,
    ElementNotFoundError,
    PlaywrightAdapter,
    normalize_url,
    sanitize_filename,
)
from .browser.base_browser import BrowserConfig, BrowserType

logger = logging.getLogger(__name__)


BROWSER_SYSTEM_PROMPT = """You are an expert web browser automation assistant specializing in testing, debugging, and web development workflows.

Your capabilities include:
- **Navigation**: Open URLs, navigate back/forward, reload pages
- **Interaction**: Click elements, type text, select options, hover, scroll
- **Inspection**: Extract text, HTML, attributes, element information
- **Screenshots**: Capture full pages or specific elements
- **JavaScript**: Execute custom scripts and analyze page behavior
- **Console**: Monitor browser console logs and errors
- **Testing**: Automate user flows, verify page states, check visibility
- **Performance**: Measure load times and performance metrics

Best Practices:
- Use specific CSS selectors (IDs and data attributes preferred)
- Wait for elements before interacting to avoid race conditions
- Take screenshots to document state and issues
- Check console logs for errors when debugging
- Explain what you're doing and why
- Handle errors gracefully with helpful messages

Common Workflows:
1. **Visual Testing**: Navigate → Screenshot at breakpoints → Compare
2. **E2E Testing**: Automate user flow → Assert page states → Capture results
3. **Debugging**: Reproduce issue → Inspect elements → Check console → Screenshot
4. **Accessibility**: Run checks → Identify issues → Generate report

Safety:
- Be cautious with form submissions and destructive actions
- Respect robots.txt and rate limits
- Don't scrape or automate without permission
- Handle sensitive data appropriately"""


class BrowserAgent(BaseAgent):
    """Enhanced browser automation agent with full Playwright integration."""

    def __init__(
        self,
        provider: Optional[BaseProvider] = None,
        browser_config: Optional[BrowserConfig] = None,
        screenshot_dir: Optional[Path] = None,
    ):
        """Initialize browser agent.

        Args:
            provider: LLM provider for agent intelligence
            browser_config: Browser configuration
            screenshot_dir: Directory for screenshots
        """
        super().__init__(
            name="browser",
            description="Web browser automation agent with Playwright integration",
            capabilities=[
                "navigate",
                "screenshot",
                "click",
                "type",
                "inspect",
                "wait",
                "extract_data",
                "javascript",
                "console_logs",
                "performance",
                "testing",
            ],
            system_prompt=BROWSER_SYSTEM_PROMPT,
        )
        self.provider = provider
        self.browser_config = browser_config or BrowserConfig()
        self.screenshot_dir = screenshot_dir or Path.cwd() / "screenshots"

        # Initialize browser components
        self._adapter: Optional[PlaywrightAdapter] = None
        self._session_manager: Optional[BrowserSessionManager] = None
        self._current_session: Optional[str] = None

        # Register tools
        self._register_tools()

    async def initialize(self) -> None:
        """Initialize browser automation components."""
        try:
            self._adapter = PlaywrightAdapter(self.browser_config)
            self._session_manager = BrowserSessionManager(
                self._adapter,
                screenshot_dir=self.screenshot_dir,
                auto_cleanup=True,
            )
            await self._session_manager.start()
            logger.info("Browser agent initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize browser agent: {e}")
            raise

    async def cleanup(self) -> None:
        """Cleanup browser resources."""
        if self._session_manager:
            await self._session_manager.stop()
        logger.info("Browser agent cleaned up")

    def _register_tools(self) -> None:
        """Register browser automation tools."""
        tools = {
            "navigate": {
                "description": "Navigate to a URL",
                "parameters": {"url": "str"},
                "function": self._navigate,
            },
            "screenshot": {
                "description": "Take a screenshot of page or element",
                "parameters": {
                    "filename": "str (optional)",
                    "selector": "str (optional)",
                    "full_page": "bool (default: False)",
                },
                "function": self._screenshot,
            },
            "click": {
                "description": "Click an element by CSS selector",
                "parameters": {"selector": "str"},
                "function": self._click,
            },
            "type": {
                "description": "Type text into an input element",
                "parameters": {"selector": "str", "text": "str"},
                "function": self._type,
            },
            "get_text": {
                "description": "Get text content of an element",
                "parameters": {"selector": "str"},
                "function": self._get_text,
            },
            "get_html": {
                "description": "Get HTML content (page or element)",
                "parameters": {"selector": "str (optional)"},
                "function": self._get_html,
            },
            "inspect": {
                "description": "Get detailed element information",
                "parameters": {"selector": "str"},
                "function": self._inspect,
            },
            "wait_for": {
                "description": "Wait for element to appear",
                "parameters": {"selector": "str", "timeout": "int (optional)"},
                "function": self._wait_for,
            },
            "evaluate_js": {
                "description": "Execute JavaScript on the page",
                "parameters": {"script": "str"},
                "function": self._evaluate_js,
            },
            "console_logs": {
                "description": "Get browser console logs",
                "parameters": {},
                "function": self._console_logs,
            },
            "is_visible": {
                "description": "Check if element is visible",
                "parameters": {"selector": "str"},
                "function": self._is_visible,
            },
            "reload": {
                "description": "Reload the current page",
                "parameters": {},
                "function": self._reload,
            },
            "new_session": {
                "description": "Create a new browser session",
                "parameters": {},
                "function": self._new_session,
            },
        }

        for name, tool in tools.items():
            self.register_tool(name, tool)

    async def process(
        self, message: str, context: AgentContext
    ) -> dict[str, Any]:
        """Process a browser automation request.

        Args:
            message: User message
            context: Conversation context

        Returns:
            Response dictionary
        """
        # Ensure browser is initialized
        if not self._session_manager:
            await self.initialize()

        # Ensure we have an active session
        if not self._current_session:
            self._current_session = await self._session_manager.create_session()

        if not self.provider:
            return self.format_response(
                "Browser agent is ready but no LLM provider configured. "
                "Tools available for direct use.",
                metadata={"session": self._current_session, "tools": list(self._tools.keys())},
            )

        # Prepare context with browser capabilities
        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            response = await self.provider.chat(messages)

            return self.format_response(
                content=response.content,
                metadata={
                    "session": self._current_session,
                    "tokens_used": response.tokens_used,
                    "model": response.model,
                    "cost": response.cost,
                },
            )

        except Exception as e:
            logger.error(f"Browser agent processing failed: {e}")
            return self.format_response(
                f"Error processing request: {str(e)}",
                metadata={"error": str(e), "session": self._current_session},
            )

    async def stream_process(
        self, message: str, context: AgentContext
    ) -> AsyncIterator[str]:
        """Stream browser agent response.

        Args:
            message: User message
            context: Conversation context

        Yields:
            Response text chunks
        """
        if not self._session_manager:
            await self.initialize()

        if not self._current_session:
            self._current_session = await self._session_manager.create_session()

        if not self.provider:
            yield "Browser agent ready. Use tools directly."
            return

        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            async for chunk in self.provider.stream_chat(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"\nError during streaming: {str(e)}"

    def can_handle(
        self, message: str, context: Optional[AgentContext] = None
    ) -> bool:
        """Check if browser agent can handle this message.

        Args:
            message: User message
            context: Optional context

        Returns:
            True for browser-related requests
        """
        browser_keywords = [
            "browser", "browse", "screenshot", "click", "navigate",
            "web page", "website", "url", "http", "https",
            "element", "selector", "inspect", "console",
            "test page", "open site", "check website",
        ]
        message_lower = message.lower()
        return any(kw in message_lower for kw in browser_keywords)

    # Tool implementations
    async def _navigate(self, url: str) -> str:
        """Navigate to URL.

        Args:
            url: Target URL

        Returns:
            Status message
        """
        try:
            normalized_url = normalize_url(url)
            await self._session_manager.navigate(self._current_session, normalized_url)
            return f"Navigated to: {normalized_url}"
        except Exception as e:
            return f"Navigation failed: {str(e)}"

    async def _screenshot(
        self,
        filename: Optional[str] = None,
        selector: Optional[str] = None,
        full_page: bool = False,
    ) -> str:
        """Take screenshot.

        Args:
            filename: Optional custom filename
            selector: Optional element selector
            full_page: Capture full page

        Returns:
            Screenshot path
        """
        try:
            path = await self._session_manager.screenshot(
                self._current_session,
                filename=filename,
                selector=selector,
                full_page=full_page,
            )
            return f"Screenshot saved: {path}"
        except Exception as e:
            return f"Screenshot failed: {str(e)}"

    async def _click(self, selector: str) -> str:
        """Click element.

        Args:
            selector: CSS selector

        Returns:
            Status message
        """
        try:
            await self._session_manager.click(self._current_session, selector)
            return f"Clicked element: {selector}"
        except ElementNotFoundError:
            return f"Element not found: {selector}"
        except Exception as e:
            return f"Click failed: {str(e)}"

    async def _type(self, selector: str, text: str) -> str:
        """Type text into element.

        Args:
            selector: CSS selector
            text: Text to type

        Returns:
            Status message
        """
        try:
            await self._session_manager.type_text(
                self._current_session, selector, text
            )
            return f"Typed text into {selector}"
        except ElementNotFoundError:
            return f"Element not found: {selector}"
        except Exception as e:
            return f"Type failed: {str(e)}"

    async def _get_text(self, selector: str) -> str:
        """Get element text.

        Args:
            selector: CSS selector

        Returns:
            Element text
        """
        try:
            text = await self._session_manager.get_text(
                self._current_session, selector
            )
            return f"Text from {selector}: {text}"
        except ElementNotFoundError:
            return f"Element not found: {selector}"
        except Exception as e:
            return f"Get text failed: {str(e)}"

    async def _get_html(self, selector: Optional[str] = None) -> str:
        """Get HTML content.

        Args:
            selector: Optional element selector

        Returns:
            HTML content
        """
        try:
            html = await self._session_manager.get_html(
                self._current_session, selector
            )
            preview = html[:500] + "..." if len(html) > 500 else html
            return f"HTML content:\n```html\n{preview}\n```"
        except Exception as e:
            return f"Get HTML failed: {str(e)}"

    async def _inspect(self, selector: str) -> str:
        """Inspect element.

        Args:
            selector: CSS selector

        Returns:
            Element info
        """
        try:
            session = self._session_manager.get_session(self._current_session)
            info = await self._adapter.get_element_info(session.page_id, selector)

            return (
                f"Element: {selector}\n"
                f"Tag: {info.tag_name}\n"
                f"Visible: {info.is_visible}\n"
                f"Enabled: {info.is_enabled}\n"
                f"Text: {info.text[:100] if info.text else '(empty)'}\n"
                f"Attributes: {info.attributes}"
            )
        except ElementNotFoundError:
            return f"Element not found: {selector}"
        except Exception as e:
            return f"Inspect failed: {str(e)}"

    async def _wait_for(self, selector: str, timeout: Optional[int] = None) -> str:
        """Wait for element.

        Args:
            selector: CSS selector
            timeout: Optional timeout in ms

        Returns:
            Status message
        """
        try:
            await self._session_manager.wait_for_selector(
                self._current_session, selector, timeout
            )
            return f"Element appeared: {selector}"
        except Exception as e:
            return f"Wait timeout: {str(e)}"

    async def _evaluate_js(self, script: str) -> str:
        """Execute JavaScript.

        Args:
            script: JavaScript code

        Returns:
            Script result
        """
        try:
            result = await self._session_manager.evaluate_js(
                self._current_session, script
            )
            return f"JavaScript result: {result}"
        except Exception as e:
            return f"JavaScript execution failed: {str(e)}"

    async def _console_logs(self) -> str:
        """Get console logs.

        Returns:
            Console logs
        """
        try:
            logs = await self._session_manager.get_console_logs(self._current_session)
            if not logs:
                return "No console logs"

            formatted = "\n".join([
                f"[{log['type']}] {log['text']}" for log in logs[-10:]
            ])
            return f"Recent console logs:\n{formatted}"
        except Exception as e:
            return f"Get console logs failed: {str(e)}"

    async def _is_visible(self, selector: str) -> str:
        """Check if element is visible.

        Args:
            selector: CSS selector

        Returns:
            Visibility status
        """
        try:
            session = self._session_manager.get_session(self._current_session)
            visible = await self._adapter.is_visible(session.page_id, selector)
            return f"Element {selector} is {'visible' if visible else 'not visible'}"
        except Exception as e:
            return f"Visibility check failed: {str(e)}"

    async def _reload(self) -> str:
        """Reload page.

        Returns:
            Status message
        """
        try:
            session = self._session_manager.get_session(self._current_session)
            await self._adapter.reload(session.page_id)
            return "Page reloaded"
        except Exception as e:
            return f"Reload failed: {str(e)}"

    async def _new_session(self) -> str:
        """Create new browser session.

        Returns:
            New session ID
        """
        try:
            self._current_session = await self._session_manager.create_session()
            return f"Created new session: {self._current_session}"
        except Exception as e:
            return f"Session creation failed: {str(e)}"

    def is_healthy(self) -> bool:
        """Check if browser agent is ready.

        Returns:
            True if initialized
        """
        return (
            self._adapter is not None
            and self._session_manager is not None
            and self._adapter.is_initialized()
        )
