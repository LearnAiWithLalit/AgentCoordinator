# Dev Browser Agent Integration

## Overview

The Browser Agent provides comprehensive web browser automation capabilities using Playwright as the primary automation tool. This document describes the integration architecture, features, and usage.

## Architecture

### Component Structure

```
src/agents/browser/
├── __init__.py                # Public API exports
├── base_browser.py            # Abstract browser interface
├── playwright_adapter.py      # Playwright implementation
├── session.py                 # Session management
└── utils.py                   # Helper utilities

src/agents/browser_agent.py    # Main browser agent
config/browser.yaml            # Configuration
```

### Adapter Pattern

The browser integration uses an **adapter pattern** to support multiple browser automation tools:

- **BaseBrowserAdapter**: Abstract interface defining all browser operations
- **PlaywrightAdapter**: Primary implementation using Playwright
- Future adapters: Puppeteer, Selenium can be added by implementing the same interface

This design allows swapping browser automation tools without changing the agent's code.

## Features

### Navigation Tools

- **navigate(url)** - Navigate to URL with wait conditions
- **go_back()** - Browser back button
- **go_forward()** - Browser forward button
- **reload()** - Refresh current page
- **get_url()** - Get current URL

### Interaction Tools

- **click(selector)** - Click element by CSS selector
- **type_text(selector, text)** - Type into input fields
- **select_option(selector, value)** - Select dropdown option
- **hover(selector)** - Hover over element
- **scroll(x, y)** - Scroll page to position

### Inspection Tools

- **screenshot(path, selector?, full_page?)** - Capture screenshots
- **get_text(selector)** - Extract text content
- **get_attribute(selector, attr)** - Get element attribute
- **get_html(selector?)** - Get HTML content
- **get_element_info(selector)** - Detailed element information
- **evaluate_js(script)** - Execute JavaScript
- **get_console_logs()** - Retrieve browser console logs

### Analysis Tools

- **wait_for_selector(selector, timeout?)** - Wait for element
- **find_elements(selector)** - Find all matching elements
- **is_visible(selector)** - Check visibility
- **is_enabled(selector)** - Check if enabled
- **get_performance_metrics()** - Page performance data

## Installation

### Prerequisites

```bash
# Install Playwright
pip install playwright

# Install browser binaries
playwright install

# Or install specific browsers
playwright install chromium
playwright install firefox
playwright install webkit
```

### Dependencies

Add to `requirements.txt`:
```
playwright>=1.40.0
aiohttp>=3.9.0
pillow>=10.0.0  # For image processing (optional)
```

## Configuration

### Browser Settings

Edit `config/browser.yaml`:

```yaml
browser:
  adapter: playwright
  browser_type: chromium  # or firefox, webkit
  headless: true
  viewport:
    width: 1920
    height: 1080
  timeout: 30000
```

### Multiple Browser Types

```python
from src.agents.browser.base_browser import BrowserConfig, BrowserType

# Chromium (Chrome/Edge)
config = BrowserConfig(browser_type=BrowserType.CHROMIUM)

# Firefox
config = BrowserConfig(browser_type=BrowserType.FIREFOX)

# WebKit (Safari)
config = BrowserConfig(browser_type=BrowserType.WEBKIT)
```

### Viewport Presets

```python
from src.agents.browser.utils import VIEWPORT_PRESETS, get_viewport_preset

# Mobile
mobile = get_viewport_preset("mobile")  # 375x667

# Tablet
tablet = get_viewport_preset("tablet")  # 768x1024

# Desktop
desktop = get_viewport_preset("desktop")  # 1920x1080
```

## Usage Examples

### Basic Usage

```python
from src.agents.browser_agent import BrowserAgent
from src.agents.browser.base_browser import BrowserConfig

# Create browser agent
agent = BrowserAgent(
    browser_config=BrowserConfig(headless=True)
)

# Initialize
await agent.initialize()

# Navigate
await agent._navigate("https://example.com")

# Screenshot
await agent._screenshot(filename="example.png")

# Inspect element
info = await agent._inspect("h1")
print(info)

# Cleanup
await agent.cleanup()
```

### Session Management

```python
from src.agents.browser import BrowserSessionManager, PlaywrightAdapter

# Create adapter and manager
adapter = PlaywrightAdapter()
manager = BrowserSessionManager(adapter)

await manager.start()

# Create session
session_id = await manager.create_session()

# Use session
await manager.navigate(session_id, "https://example.com")
await manager.screenshot(session_id)

# Close when done
await manager.close_session(session_id)
await manager.stop()
```

### Multiple Sessions

```python
# Create multiple isolated browser contexts
session1 = await manager.create_session(metadata={"user": "alice"})
session2 = await manager.create_session(metadata={"user": "bob"})

# Each session has its own cookies, storage, etc.
await manager.navigate(session1, "https://site1.com")
await manager.navigate(session2, "https://site2.com")
```

### Testing Workflow

```python
# Open page
await agent._navigate("https://myapp.com/login")

# Wait for form
await agent._wait_for("#login-form")

# Fill form
await agent._type("#username", "testuser")
await agent._type("#password", "testpass")

# Submit
await agent._click("#submit-btn")

# Wait for dashboard
await agent._wait_for("#dashboard")

# Verify success
text = await agent._get_text(".welcome-message")
assert "Welcome" in text

# Screenshot for documentation
await agent._screenshot("dashboard.png")
```

### Performance Testing

```python
# Navigate and measure
session = await manager.create_session()
await manager.navigate(session, "https://example.com")

# Get metrics
session_obj = manager.get_session(session)
metrics = await adapter.get_performance_metrics(session_obj.page_id)

print(f"Load time: {metrics.load_time}ms")
print(f"First paint: {metrics.first_paint}ms")
print(f"Resources: {metrics.resources_loaded}")
```

### Console Log Monitoring

```python
# Navigate to page
await manager.navigate(session, "https://myapp.com")

# Perform actions...
await manager.click(session, "#trigger-error")

# Check for errors
logs = await manager.get_console_logs(session)
errors = [log for log in logs if log['type'] == 'error']

if errors:
    print(f"Found {len(errors)} console errors:")
    for error in errors:
        print(f"  {error['text']}")
```

### JavaScript Execution

```python
# Get page data
result = await manager.evaluate_js(session, """
    () => {
        return {
            title: document.title,
            url: window.location.href,
            cookies: document.cookie,
            localStorage: Object.keys(localStorage).length
        };
    }
""")

print(result)
```

## Common Use Cases

### 1. Visual Regression Testing

```python
# Take baseline
await manager.navigate(session, "https://app.com/page")
await manager.screenshot(session, "baseline.png", full_page=True)

# After changes, take comparison
await manager.navigate(session, "https://app.com/page")
await manager.screenshot(session, "current.png", full_page=True)

# Compare images (use external tool like pixelmatch)
```

### 2. E2E Testing

```python
async def test_checkout_flow():
    session = await manager.create_session()
    
    # 1. Add item to cart
    await manager.navigate(session, "https://shop.com/product/123")
    await manager.click(session, "#add-to-cart")
    
    # 2. Go to cart
    await manager.click(session, "#cart-icon")
    await manager.wait_for_selector(session, ".cart-items")
    
    # 3. Checkout
    await manager.click(session, "#checkout-btn")
    
    # 4. Fill shipping
    await manager.type_text(session, "#address", "123 Main St")
    await manager.click(session, "#continue")
    
    # 5. Verify success
    await manager.wait_for_selector(session, ".order-confirmation")
    text = await manager.get_text(session, ".confirmation-message")
    
    assert "Order placed" in text
```

### 3. Web Scraping (Ethical)

```python
# Navigate to public data page
await manager.navigate(session, "https://api-docs.com/endpoints")

# Wait for content
await manager.wait_for_selector(session, ".endpoint-list")

# Extract data
html = await manager.get_html(session, ".endpoint-list")

# Or use JavaScript
data = await manager.evaluate_js(session, """
    () => {
        const endpoints = [];
        document.querySelectorAll('.endpoint').forEach(el => {
            endpoints.push({
                method: el.querySelector('.method').textContent,
                path: el.querySelector('.path').textContent
            });
        });
        return endpoints;
    }
""")
```

### 4. Accessibility Testing

```python
# Check for common issues
checks = await manager.evaluate_js(session, """
    () => {
        const issues = [];
        
        // Check for images without alt
        document.querySelectorAll('img:not([alt])').forEach(img => {
            issues.push(`Missing alt text: ${img.src}`);
        });
        
        // Check for buttons without labels
        document.querySelectorAll('button:not([aria-label])').forEach(btn => {
            if (!btn.textContent.trim()) {
                issues.push('Button without label');
            }
        });
        
        // Check color contrast (simplified)
        // ... more checks
        
        return issues;
    }
""")

if checks:
    print(f"Found {len(checks)} accessibility issues")
```

## Error Handling

```python
from src.agents.browser import (
    BrowserError,
    ElementNotFoundError,
    NavigationError,
    TimeoutError
)

try:
    await manager.click(session, "#non-existent")
except ElementNotFoundError as e:
    print(f"Element not found: {e}")
except TimeoutError as e:
    print(f"Operation timed out: {e}")
except BrowserError as e:
    print(f"Browser error: {e}")
```

## Best Practices

### Selectors

1. **Prefer specific selectors**:
   ```python
   # Good
   await manager.click(session, "[data-testid='submit-button']")
   await manager.click(session, "#unique-id")
   
   # Avoid
   await manager.click(session, "button")  # Too generic
   await manager.click(session, ".btn.primary.large")  # Fragile
   ```

2. **Use data attributes for testing**:
   ```html
   <button data-testid="checkout-btn">Checkout</button>
   ```

### Wait Strategies

```python
# Always wait before interacting
await manager.wait_for_selector(session, "#content")
await manager.click(session, "#button")

# Check visibility
is_visible = await adapter.is_visible(page_id, "#modal")
if is_visible:
    await manager.click(session, "#modal .close")
```

### Screenshot Management

```python
# Organized screenshots
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
await manager.screenshot(
    session,
    filename=f"test_{test_name}_{timestamp}.png"
)

# Element-specific screenshots
await manager.screenshot(
    session,
    filename="error_message.png",
    selector=".error-alert"
)
```

### Resource Cleanup

```python
# Always cleanup
try:
    session = await manager.create_session()
    # ... operations
finally:
    await manager.close_session(session)
    await manager.stop()
```

## Limitations

- **No actual git repository referenced**: This integration provides a generic Playwright-based browser agent. If you have a specific dev browser repo, create a custom adapter.
- **Performance**: Headless browsers use significant resources. Limit concurrent sessions.
- **Async only**: All operations are async/await based.
- **Platform dependencies**: Some browsers may not be available on all platforms (e.g., WebKit on Windows).

## Extending the Integration

### Adding a Custom Adapter

To integrate a different browser tool:

1. Create adapter file: `src/agents/browser/custom_adapter.py`
2. Implement `BaseBrowserAdapter` interface
3. Import in `__init__.py`

```python
from .base_browser import BaseBrowserAdapter

class CustomAdapter(BaseBrowserAdapter):
    async def initialize(self) -> None:
        # Initialize your browser tool
        pass
    
    async def navigate(self, page_id: str, url: str, ...) -> None:
        # Implement navigation
        pass
    
    # ... implement all abstract methods
```

### Adding Tools to Browser Agent

```python
# In browser_agent.py
def _register_tools(self):
    # ... existing tools
    
    self.register_tool(
        "custom_action",
        {
            "description": "Custom action description",
            "parameters": {"param": "type"},
            "function": self._custom_action,
        },
    )

async def _custom_action(self, param: str) -> str:
    # Implementation
    pass
```

## Troubleshooting

### Playwright Not Installed

```bash
pip install playwright
playwright install
```

### Browser Launch Failed

```bash
# Install system dependencies (Linux)
playwright install-deps

# Or install specific browser
playwright install chromium --force
```

### Permission Errors

```bash
# Screenshot directory
mkdir -p ./screenshots
chmod 755 ./screenshots
```

### Timeout Issues

```yaml
# Increase timeout in config/browser.yaml
browser:
  timeout: 60000  # 60 seconds
```

## References

- [Playwright Documentation](https://playwright.dev/python/)
- [Playwright API Reference](https://playwright.dev/python/docs/api/class-playwright)
- [Browser Agent Code](../src/agents/browser_agent.py)
- [Configuration Guide](../config/browser.yaml)

## Future Enhancements

- [ ] Puppeteer adapter implementation
- [ ] Selenium adapter implementation
- [ ] Video recording support
- [ ] Network request interception
- [ ] Cookie management helpers
- [ ] Browser extension support
- [ ] Lighthouse integration for audits
- [ ] Parallel execution support
- [ ] Remote browser support (BrowserStack, etc.)
