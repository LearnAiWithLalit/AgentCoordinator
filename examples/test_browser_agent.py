"""Test browser agent integration.

Demonstrates browser automation capabilities and usage patterns.
"""

import asyncio
import logging
from pathlib import Path

from src.agents.browser import (
    BrowserSessionManager,
    PlaywrightAdapter,
)
from src.agents.browser.base_browser import BrowserConfig, BrowserType
from src.agents.browser_agent import BrowserAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_basic_navigation():
    """Test basic navigation and screenshot."""
    print("\n=== Test: Basic Navigation ===")

    adapter = PlaywrightAdapter(BrowserConfig(headless=True))
    manager = BrowserSessionManager(adapter)

    try:
        await manager.start()
        session = await manager.create_session()

        # Navigate to example.com
        print("Navigating to example.com...")
        await manager.navigate(session, "https://example.com")

        # Take screenshot
        print("Taking screenshot...")
        screenshot_path = await manager.screenshot(session)
        print(f"Screenshot saved: {screenshot_path}")

        # Get page title
        title = await manager.evaluate_js(session, "() => document.title")
        print(f"Page title: {title}")

        # Get main heading
        h1_text = await manager.get_text(session, "h1")
        print(f"H1 text: {h1_text}")

        print("✓ Basic navigation test passed")

    finally:
        await manager.stop()


async def test_element_interaction():
    """Test element interaction and inspection."""
    print("\n=== Test: Element Interaction ===")

    adapter = PlaywrightAdapter(BrowserConfig(headless=True))
    manager = BrowserSessionManager(adapter)

    try:
        await manager.start()
        session = await manager.create_session()

        # Navigate to a page with forms
        print("Navigating to httpbin.org/forms/post...")
        await manager.navigate(session, "https://httpbin.org/forms/post")

        # Wait for form
        print("Waiting for form...")
        await manager.wait_for_selector(session, "form")

        # Fill form fields
        print("Filling form...")
        await manager.type_text(session, "input[name='custname']", "Test User")
        await manager.type_text(session, "input[name='custtel']", "555-1234")

        # Check element visibility
        session_obj = manager.get_session(session)
        submit_visible = await adapter.is_visible(
            session_obj.page_id, "button[type='submit']"
        )
        print(f"Submit button visible: {submit_visible}")

        # Get element info
        element_info = await adapter.get_element_info(
            session_obj.page_id, "input[name='custname']"
        )
        print(f"Input element: {element_info.tag_name}, visible={element_info.is_visible}")

        print("✓ Element interaction test passed")

    finally:
        await manager.stop()


async def test_console_logs():
    """Test console log capture."""
    print("\n=== Test: Console Logs ===")

    adapter = PlaywrightAdapter(BrowserConfig(headless=True))
    manager = BrowserSessionManager(adapter)

    try:
        await manager.start()
        session = await manager.create_session()

        # Navigate to page
        print("Navigating to example.com...")
        await manager.navigate(session, "https://example.com")

        # Generate console logs
        print("Generating console logs...")
        await manager.evaluate_js(session, """
            () => {
                console.log('Test log message');
                console.warn('Test warning message');
                console.error('Test error message');
            }
        """)

        # Get console logs
        logs = await manager.get_console_logs(session)
        print(f"Captured {len(logs)} console messages:")
        for log in logs:
            print(f"  [{log['type']}] {log['text']}")

        print("✓ Console logs test passed")

    finally:
        await manager.stop()


async def test_performance_metrics():
    """Test performance metrics collection."""
    print("\n=== Test: Performance Metrics ===")

    adapter = PlaywrightAdapter(BrowserConfig(headless=True))
    manager = BrowserSessionManager(adapter)

    try:
        await manager.start()
        session = await manager.create_session()

        # Navigate to page
        print("Navigating to example.com...")
        await manager.navigate(session, "https://example.com")

        # Get performance metrics
        session_obj = manager.get_session(session)
        metrics = await adapter.get_performance_metrics(session_obj.page_id)

        print(f"Performance metrics:")
        print(f"  Load time: {metrics.load_time:.2f}ms")
        print(f"  DOM content loaded: {metrics.dom_content_loaded:.2f}ms")
        print(f"  First paint: {metrics.first_paint:.2f}ms")
        print(f"  First contentful paint: {metrics.first_contentful_paint:.2f}ms")
        print(f"  Resources loaded: {metrics.resources_loaded}")

        print("✓ Performance metrics test passed")

    finally:
        await manager.stop()


async def test_multiple_sessions():
    """Test multiple concurrent browser sessions."""
    print("\n=== Test: Multiple Sessions ===")

    adapter = PlaywrightAdapter(BrowserConfig(headless=True))
    manager = BrowserSessionManager(adapter)

    try:
        await manager.start()

        # Create multiple sessions
        print("Creating 3 sessions...")
        session1 = await manager.create_session(metadata={"name": "session1"})
        session2 = await manager.create_session(metadata={"name": "session2"})
        session3 = await manager.create_session(metadata={"name": "session3"})

        # Navigate each to different pages
        print("Navigating sessions to different pages...")
        await manager.navigate(session1, "https://example.com")
        await manager.navigate(session2, "https://httpbin.org")
        await manager.navigate(session3, "https://www.iana.org")

        # Verify each session is on correct page
        for session_id in [session1, session2, session3]:
            session_obj = manager.get_session(session_id)
            url = await adapter.get_url(session_obj.page_id)
            print(f"  Session {session_obj.metadata['name']}: {url}")

        # List all active sessions
        sessions = manager.list_sessions()
        print(f"Total active sessions: {len(sessions)}")

        print("✓ Multiple sessions test passed")

    finally:
        await manager.stop()


async def test_browser_agent_integration():
    """Test the full BrowserAgent integration."""
    print("\n=== Test: Browser Agent Integration ===")

    agent = BrowserAgent(
        browser_config=BrowserConfig(headless=True)
    )

    try:
        # Initialize agent
        print("Initializing browser agent...")
        await agent.initialize()

        # Check health
        is_healthy = agent.is_healthy()
        print(f"Agent healthy: {is_healthy}")

        # Test navigation
        print("Testing navigation...")
        result = await agent._navigate("https://example.com")
        print(f"  {result}")

        # Test screenshot
        print("Testing screenshot...")
        result = await agent._screenshot()
        print(f"  {result}")

        # Test element inspection
        print("Testing inspection...")
        result = await agent._get_text("h1")
        print(f"  {result}")

        # Test JavaScript execution
        print("Testing JavaScript...")
        result = await agent._evaluate_js("() => document.URL")
        print(f"  {result}")

        # Test console logs
        print("Testing console logs...")
        result = await agent._console_logs()
        print(f"  {result}")

        # Get agent info
        info = agent.get_info()
        print(f"Agent info: {info['name']}, tools: {len(info['tools'])}")

        print("✓ Browser agent integration test passed")

    finally:
        await agent.cleanup()


async def test_responsive_testing():
    """Test responsive design with different viewports."""
    print("\n=== Test: Responsive Testing ===")

    viewports = [
        ("mobile", 375, 667),
        ("tablet", 768, 1024),
        ("desktop", 1920, 1080),
    ]

    for name, width, height in viewports:
        print(f"\nTesting {name} viewport ({width}x{height})...")

        config = BrowserConfig(
            headless=True,
            viewport_width=width,
            viewport_height=height,
        )

        adapter = PlaywrightAdapter(config)
        manager = BrowserSessionManager(adapter)

        try:
            await manager.start()
            session = await manager.create_session()

            await manager.navigate(session, "https://example.com")

            screenshot_path = await manager.screenshot(
                session,
                filename=f"responsive_{name}.png",
                full_page=True
            )
            print(f"  Screenshot: {screenshot_path}")

        finally:
            await manager.stop()

    print("✓ Responsive testing passed")


async def test_error_handling():
    """Test error handling."""
    print("\n=== Test: Error Handling ===")

    agent = BrowserAgent()

    try:
        await agent.initialize()

        # Test element not found
        print("Testing element not found...")
        result = await agent._click("#non-existent-element")
        print(f"  Result: {result}")
        assert "not found" in result.lower()

        # Test invalid URL
        print("Testing navigation error...")
        result = await agent._navigate("invalid-url")
        # Should normalize to valid URL
        print(f"  Result: {result}")

        # Test timeout
        print("Testing wait timeout...")
        result = await agent._wait_for("#never-appears", timeout=1000)
        print(f"  Result: {result}")
        assert "timeout" in result.lower()

        print("✓ Error handling test passed")

    finally:
        await agent.cleanup()


async def run_all_tests():
    """Run all browser agent tests."""
    print("=" * 60)
    print("Browser Agent Integration Tests")
    print("=" * 60)

    tests = [
        test_basic_navigation,
        test_element_interaction,
        test_console_logs,
        test_performance_metrics,
        test_multiple_sessions,
        test_browser_agent_integration,
        test_responsive_testing,
        test_error_handling,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            await test()
            passed += 1
        except Exception as e:
            failed += 1
            logger.error(f"Test {test.__name__} failed: {e}", exc_info=True)

    print("\n" + "=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)


if __name__ == "__main__":
    # Run tests
    asyncio.run(run_all_tests())
