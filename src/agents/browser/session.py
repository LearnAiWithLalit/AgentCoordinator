"""Browser session management.

Manages browser sessions, contexts, and pages with lifecycle management.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from .base_browser import BaseBrowserAdapter, BrowserConfig, BrowserError

logger = logging.getLogger(__name__)


@dataclass
class BrowserSession:
    """Browser automation session."""

    session_id: str
    context_id: str
    page_id: str
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)
    screenshots: list[str] = field(default_factory=list)

    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now()

    def add_screenshot(self, path: str) -> None:
        """Add screenshot to session.

        Args:
            path: Screenshot file path
        """
        self.screenshots.append(path)
        self.update_activity()

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "session_id": self.session_id,
            "context_id": self.context_id,
            "page_id": self.page_id,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "metadata": self.metadata,
            "screenshots": self.screenshots,
        }


class BrowserSessionManager:
    """Manages browser automation sessions."""

    def __init__(
        self,
        adapter: BaseBrowserAdapter,
        screenshot_dir: Optional[Path] = None,
        auto_cleanup: bool = True,
    ):
        """Initialize session manager.

        Args:
            adapter: Browser adapter instance
            screenshot_dir: Directory for screenshots
            auto_cleanup: Automatically cleanup inactive sessions
        """
        self.adapter = adapter
        self.screenshot_dir = screenshot_dir or Path.cwd() / "screenshots"
        self.auto_cleanup = auto_cleanup
        self._sessions: dict[str, BrowserSession] = {}
        self._cleanup_task: Optional[asyncio.Task] = None

        # Ensure screenshot directory exists
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    async def start(self) -> None:
        """Start session manager."""
        if not self.adapter.is_initialized():
            await self.adapter.initialize()

        if self.auto_cleanup:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

        logger.info("Browser session manager started")

    async def stop(self) -> None:
        """Stop session manager and cleanup."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        # Close all sessions
        for session_id in list(self._sessions.keys()):
            await self.close_session(session_id)

        # Cleanup adapter
        await self.adapter.cleanup()

        logger.info("Browser session manager stopped")

    async def create_session(
        self, metadata: Optional[dict[str, Any]] = None
    ) -> str:
        """Create new browser session.

        Args:
            metadata: Optional session metadata

        Returns:
            Session ID
        """
        session_id = str(uuid4())

        # Create browser context and page
        context_id = await self.adapter.create_context()
        page_id = await self.adapter.create_page(context_id)

        session = BrowserSession(
            session_id=session_id,
            context_id=context_id,
            page_id=page_id,
            metadata=metadata or {},
        )

        self._sessions[session_id] = session
        logger.info(f"Created session: {session_id}")

        return session_id

    async def close_session(self, session_id: str) -> None:
        """Close browser session.

        Args:
            session_id: Session ID to close
        """
        if session_id not in self._sessions:
            raise BrowserError(f"Session not found: {session_id}")

        session = self._sessions[session_id]

        try:
            await self.adapter.close_page(session.page_id)
            await self.adapter.close_context(session.context_id)
        except Exception as e:
            logger.warning(f"Error closing session resources: {e}")

        del self._sessions[session_id]
        logger.info(f"Closed session: {session_id}")

    def get_session(self, session_id: str) -> BrowserSession:
        """Get session by ID.

        Args:
            session_id: Session ID

        Returns:
            Browser session

        Raises:
            BrowserError: If session not found
        """
        if session_id not in self._sessions:
            raise BrowserError(f"Session not found: {session_id}")
        return self._sessions[session_id]

    def list_sessions(self) -> list[BrowserSession]:
        """List all active sessions.

        Returns:
            List of sessions
        """
        return list(self._sessions.values())

    async def navigate(self, session_id: str, url: str) -> None:
        """Navigate session to URL.

        Args:
            session_id: Session ID
            url: Target URL
        """
        session = self.get_session(session_id)
        await self.adapter.navigate(session.page_id, url)
        session.update_activity()

    async def screenshot(
        self,
        session_id: str,
        filename: Optional[str] = None,
        selector: Optional[str] = None,
        full_page: bool = False,
    ) -> str:
        """Take screenshot in session.

        Args:
            session_id: Session ID
            filename: Optional custom filename
            selector: Optional element selector
            full_page: Capture full page

        Returns:
            Screenshot file path
        """
        session = self.get_session(session_id)

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{session_id[:8]}_{timestamp}.png"

        screenshot_path = self.screenshot_dir / filename

        await self.adapter.screenshot(
            session.page_id,
            str(screenshot_path),
            selector=selector,
            full_page=full_page,
        )

        session.add_screenshot(str(screenshot_path))
        logger.info(f"Screenshot saved: {screenshot_path}")

        return str(screenshot_path)

    async def click(self, session_id: str, selector: str) -> None:
        """Click element in session.

        Args:
            session_id: Session ID
            selector: CSS selector
        """
        session = self.get_session(session_id)
        await self.adapter.click(session.page_id, selector)
        session.update_activity()

    async def type_text(self, session_id: str, selector: str, text: str) -> None:
        """Type text in session.

        Args:
            session_id: Session ID
            selector: CSS selector
            text: Text to type
        """
        session = self.get_session(session_id)
        await self.adapter.type_text(session.page_id, selector, text)
        session.update_activity()

    async def get_text(self, session_id: str, selector: str) -> str:
        """Get element text in session.

        Args:
            session_id: Session ID
            selector: CSS selector

        Returns:
            Element text
        """
        session = self.get_session(session_id)
        text = await self.adapter.get_text(session.page_id, selector)
        session.update_activity()
        return text

    async def get_html(self, session_id: str, selector: Optional[str] = None) -> str:
        """Get HTML content in session.

        Args:
            session_id: Session ID
            selector: Optional element selector

        Returns:
            HTML content
        """
        session = self.get_session(session_id)
        html = await self.adapter.get_html(session.page_id, selector)
        session.update_activity()
        return html

    async def evaluate_js(self, session_id: str, script: str) -> Any:
        """Execute JavaScript in session.

        Args:
            session_id: Session ID
            script: JavaScript code

        Returns:
            Script result
        """
        session = self.get_session(session_id)
        result = await self.adapter.evaluate_js(session.page_id, script)
        session.update_activity()
        return result

    async def get_console_logs(self, session_id: str) -> list[dict[str, Any]]:
        """Get console logs from session.

        Args:
            session_id: Session ID

        Returns:
            Console logs
        """
        session = self.get_session(session_id)
        logs = await self.adapter.get_console_logs(session.page_id)
        session.update_activity()
        return logs

    async def wait_for_selector(
        self, session_id: str, selector: str, timeout: Optional[int] = None
    ) -> None:
        """Wait for selector in session.

        Args:
            session_id: Session ID
            selector: CSS selector
            timeout: Optional timeout
        """
        session = self.get_session(session_id)
        await self.adapter.wait_for_selector(session.page_id, selector, timeout)
        session.update_activity()

    async def _cleanup_loop(self) -> None:
        """Cleanup inactive sessions periodically."""
        while True:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes

                now = datetime.now()
                inactive_threshold = 3600  # 1 hour

                for session in list(self._sessions.values()):
                    inactive_seconds = (now - session.last_activity).total_seconds()
                    if inactive_seconds > inactive_threshold:
                        logger.info(f"Cleaning up inactive session: {session.session_id}")
                        await self.close_session(session.session_id)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup loop error: {e}")
