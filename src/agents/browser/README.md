# Browser Automation Module

Comprehensive browser automation layer for the AI Assistant using Playwright.

## Overview

This module provides a production-ready browser automation system with:

- **Adapter Pattern**: Swap browser automation tools (Playwright, Puppeteer, Selenium)
- **Session Management**: Handle multiple isolated browser contexts
- **Full API**: Navigate, interact, inspect, test, and analyze web pages
- **Async/Await**: Non-blocking operations for better performance
- **Error Handling**: Robust error handling with clear messages
- **Resource Management**: Automatic cleanup and lifecycle management

## Quick Start

```python
from src.agents.browser_agent import BrowserAgent
from src.agents.browser.base_browser import BrowserConfig

# Create and initialize agent
agent = BrowserAgent(browser_config=BrowserConfig(headless=True))
await agent.initialize()

# Navigate and interact
await agent._navigate("https://example.com")
await agent._screenshot("example.png")
text = await agent._get_text("h1")

# Cleanup
await agent.cleanup()
```

## Architecture

```
browser/
├── __init__.py              # Public API
├── base_browser.py          # Abstract interface
├── playwright_adapter.py    # Playwright implementation
├── session.py               # Session management
└── utils.py                 # Helper utilities
```

### Base Browser Adapter

`BaseBrowserAdapter` defines the interface for all browser automation tools:

- Navigation: navigate, go_back, go_forward, reload, get_url
- Interaction: click, type_text, select_option, hover, scroll
- Inspection: screenshot, get_text, get_attribute, get_html, get_element_info
- JavaScript: evaluate_js, get_console_logs
- Analysis: wait_for_selector, find_elements, is_visible, is_enabled, get_performance_metrics

### Playwright Adapter

`PlaywrightAdapter` implements the full interface using Playwright:

- Supports Chromium, Firefox, and WebKit
- Handles multiple contexts and pages
- Captures console logs automatically
- Provides performance metrics
- Manages resource lifecycle

### Session Manager

`BrowserSessionManager` handles session lifecycle:

- Creates isolated browser contexts
- Manages multiple concurrent sessions
- Auto-cleanup of inactive sessions
- Screenshot management
- Session metadata tracking

## Features

### Multi-Browser Support

```python
from src.agents.browser.base_browser import BrowserConfig, BrowserType

# Chromium (Chrome/Edge)
config = BrowserConfig(browser_type=BrowserType.CHROMIUM)

# Firefox
config = BrowserConfig(browser_type=BrowserType.FIREFOX)

# WebKit (Safari engine)
config = BrowserConfig(browser_type=BrowserType.WEBKIT)
```

### Responsive Testing

```python
from src.agents.browser.utils import get_viewport_preset

# Test different viewports
mobile = get_viewport_preset("mobile")      # 375x667
tablet = get_viewport_preset("tablet")      # 768x1024
desktop = get_viewport_preset("desktop")    # 1920x1080
```

### Session Isolation

```python
# Each session has isolated cookies, storage, and state
session1 = await manager.create_session(metadata={"user": "alice"})
session2 = await manager.create_session(metadata={"user": "bob"})

# Sessions don't interfere with each other
await manager.navigate(session1, "https://site1.com")
await manager.navigate(session2, "https://site2.com")
```

### Performance Monitoring

```python
session = manager.get_session(session_id)
metrics = await adapter.get_performance_metrics(session.page_id)

print(f"Load time: {metrics.load_time}ms")
print(f"First paint: {metrics.first_paint}ms")
print(f"Resources: {metrics.resources_loaded}")
```

### Console Log Capture

```python
# Logs are captured automatically
await manager.navigate(session, "https://example.com")

# Retrieve logs
logs = await manager.get_console_logs(session)
errors = [log for log in logs if log['type'] == 'error']
```

### JavaScript Execution

```python
# Execute custom JavaScript
result = await manager.evaluate_js(session, """
    () => {
        return {
            url: window.location.href,
            title: document.title,
            userAgent: navigator.userAgent
        };
    }
""")
```

## Configuration

Edit `config/browser.yaml`:

```yaml
browser:
  adapter: playwright
  browser_type: chromium
  headless: true
  viewport:
    width: 1920
    height: 1080
  timeout: 30000

screenshots:
  directory: ./screenshots
  format: png
  auto_cleanup: true
  retention_days: 7

session:
  auto_cleanup: true
  inactive_timeout: 3600
  max_sessions: 5
```

## Usage Examples

### Basic Navigation and Screenshot

```python
from src.agents.browser import BrowserSessionManager, PlaywrightAdapter

adapter = PlaywrightAdapter()
manager = BrowserSessionManager(adapter)

await manager.start()
session = await manager.create_session()

await manager.navigate(session, "https://example.com")
screenshot_path = await manager.screenshot(session, full_page=True)

await manager.stop()
```

### Form Interaction

```python
# Navigate to form
await manager.navigate(session, "https://example.com/form")

# Fill fields
await manager.type_text(session, "#name", "John Doe")
await manager.type_text(session, "#email", "john@example.com")

# Submit
await manager.click(session, "#submit")

# Wait for success
await manager.wait_for_selector(session, ".success-message")
```

### E2E Test Flow

```python
# 1. Login
await manager.navigate(session, "https://app.com/login")
await manager.type_text(session, "#username", "testuser")
await manager.type_text(session, "#password", "testpass")
await manager.click(session, "#login-btn")

# 2. Wait for dashboard
await manager.wait_for_selector(session, "#dashboard")

# 3. Navigate to feature
await manager.click(session, "#feature-link")

# 4. Verify content
text = await manager.get_text(session, ".page-title")
assert "Feature" in text

# 5. Screenshot for documentation
await manager.screenshot(session, "feature_page.png")
```

### Error Checking

```python
from src.agents.browser import ElementNotFoundError, TimeoutError

try:
    await manager.click(session, "#missing-element")
except ElementNotFoundError as e:
    print(f"Element not found: {e}")
    # Take debug screenshot
    await manager.screenshot(session, "debug_error.png")
```

## Best Practices

### 1. Always Wait for Elements

```python
# Good
await manager.wait_for_selector(session, "#content")
await manager.click(session, "#button")

# Bad (may fail with race condition)
await manager.click(session, "#button")
```

### 2. Use Specific Selectors

```python
# Good
await manager.click(session, "[data-testid='submit-btn']")
await manager.click(session, "#unique-id")

# Avoid
await manager.click(session, "button")  # Too generic
```

### 3. Clean Up Resources

```python
try:
    session = await manager.create_session()
    # ... operations
finally:
    await manager.close_session(session)
    await manager.stop()
```

### 4. Handle Errors Gracefully

```python
try:
    await manager.navigate(session, url)
except NavigationError as e:
    logger.error(f"Navigation failed: {e}")
    # Try alternative approach
```

## Testing

Run the test suite:

```bash
python examples/test_browser_agent.py
```

Tests cover:
- Basic navigation and screenshots
- Element interaction and inspection
- Console log capture
- Performance metrics
- Multiple concurrent sessions
- Browser agent integration
- Responsive testing
- Error handling

## Extending

### Add a Custom Adapter

```python
from src.agents.browser.base_browser import BaseBrowserAdapter

class CustomAdapter(BaseBrowserAdapter):
    async def initialize(self) -> None:
        # Initialize your browser tool
        pass
    
    async def navigate(self, page_id: str, url: str, ...) -> None:
        # Implement navigation
        pass
    
    # ... implement all abstract methods
```

### Add Custom Tools

```python
# In browser_agent.py
def _register_tools(self):
    # ... existing tools
    
    self.register_tool("custom_action", {
        "description": "Custom action",
        "parameters": {"param": "type"},
        "function": self._custom_action,
    })

async def _custom_action(self, param: str) -> str:
    # Implementation
    pass
```

## Troubleshooting

### Installation Issues

```bash
# Install Playwright
pip install playwright

# Install browsers
playwright install

# Install system dependencies (Linux)
playwright install-deps
```

### Common Errors

**Element not found**: Use `wait_for_selector` before interacting

**Timeout**: Increase timeout in config or per-operation

**Permission denied**: Check screenshot directory permissions

**Browser launch failed**: Run `playwright install-deps`

## Performance

- Headless mode is ~2x faster than headed
- Each session uses ~50-100MB RAM
- Screenshot operations take 100-500ms
- Page navigation typically takes 1-3 seconds

## Limitations

- Requires Playwright installation
- Cannot bypass CAPTCHAs
- Limited to browser-based testing
- Async operations only
- Platform-specific browser availability

## References

- [Full Documentation](../../docs/dev-browser-integration.md)
- [Browser Agent](../browser_agent.py)
- [Configuration](../../config/browser.yaml)
- [Test Examples](../../examples/test_browser_agent.py)
- [Playwright Docs](https://playwright.dev/python/)

## License

Part of the AI Assistant project.
