# Testing Suite

Comprehensive testing suite for the AI Assistant project with unit tests, integration tests, and end-to-end tests.

## Overview

This testing suite provides:
- **Unit Tests**: Test individual components in isolation
- **Integration Tests**: Test component interactions
- **End-to-End Tests**: Test complete user workflows
- **Performance Tests**: Benchmark critical operations
- **Fixtures & Utilities**: Shared test helpers

## Quick Start

### Install Testing Dependencies

```bash
pip install pytest pytest-asyncio pytest-cov pytest-mock pytest-timeout
```

### Run All Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=src --cov-report=html
```

## Test Organization

```
tests/
├── unit/                    # Unit tests
│   ├── test_providers/      # Provider tests
│   ├── test_agents/         # Agent tests
│   ├── test_tracking/       # Tracking tests
│   ├── test_storage/        # Storage tests
│   ├── test_config/         # Configuration tests
│   └── test_utils/          # Utility tests
├── integration/             # Integration tests
│   ├── test_agent_provider/ # Agent-provider integration
│   ├── test_workflows/      # Workflow tests
│   └── test_system/         # System integration
├── e2e/                     # End-to-end tests
│   ├── test_cli/            # CLI tests
│   └── test_scenarios/      # Real scenario tests
├── performance/             # Performance benchmarks
├── utils/                   # Test utilities
├── conftest.py              # Shared fixtures
└── README.md                # This file
```

## Running Tests

### By Type

```bash
# Unit tests only (fast)
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# End-to-end tests (slow)
pytest tests/e2e -v

# Exclude slow tests
pytest -m "not slow"
```

### By Component

```bash
# Provider tests
pytest tests/unit/test_providers/ -v

# Agent tests
pytest tests/unit/test_agents/ -v

# Tracking tests
pytest tests/unit/test_tracking/ -v

# Specific test file
pytest tests/unit/test_providers/test_ollama_provider.py -v

# Specific test
pytest tests/unit/test_providers/test_ollama_provider.py::TestOllamaProvider::test_chat_completion -v
```

### With Coverage

```bash
# Generate coverage report
pytest --cov=src --cov-report=html

# View HTML report
open htmlcov/index.html

# Generate terminal report
pytest --cov=src --cov-report=term-missing

# Minimum coverage threshold
pytest --cov=src --cov-fail-under=80
```

### Parallel Execution

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel
pytest -n auto
```

## Test Markers

Tests are marked with custom markers for selective execution:

- `@pytest.mark.unit` - Unit tests
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.e2e` - End-to-end tests
- `@pytest.mark.slow` - Slow tests
- `@pytest.mark.requires_ollama` - Needs Ollama running
- `@pytest.mark.requires_api` - Needs API keys

### Using Markers

```bash
# Run only unit tests
pytest -m unit

# Run integration and e2e tests
pytest -m "integration or e2e"

# Skip tests that require Ollama
pytest -m "not requires_ollama"

# Skip tests that require API keys
pytest -m "not requires_api"
```

## Fixtures

Common fixtures are defined in `conftest.py`:

### Temporary Resources
- `temp_dir` - Temporary directory
- `temp_db` - Temporary test database

### Configuration
- `test_config` - Test configuration
- `code_agent_config` - Code agent config
- `ollama_config` - Ollama config
- `anthropic_config` - Anthropic config
- `openai_config` - OpenAI config

### Mock Providers
- `mock_ollama_provider` - Mock Ollama
- `mock_anthropic_provider` - Mock Anthropic
- `mock_openai_provider` - Mock OpenAI

### Mock Responses
- `mock_ollama_response` - Mock Ollama API response
- `mock_anthropic_response` - Mock Anthropic API response
- `mock_openai_response` - Mock OpenAI API response

### Sample Data
- `sample_conversation` - Sample conversation
- `sample_code_file` - Sample Python file
- `sample_project` - Sample project structure

### Factories
- `mock_llm_response` - Factory for creating mock responses

## Writing Tests

### Unit Test Example

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.unit
class TestMyComponent:
    """Test MyComponent functionality."""
    
    @pytest.mark.asyncio
    async def test_something(self, temp_dir):
        """Test something specific."""
        # Arrange
        component = MyComponent(str(temp_dir))
        
        # Act
        result = await component.do_something()
        
        # Assert
        assert result is not None
```

### Integration Test Example

```python
import pytest

@pytest.mark.integration
class TestComponentIntegration:
    """Test component integration."""
    
    @pytest.mark.asyncio
    async def test_components_work_together(
        self,
        mock_provider,
        temp_db
    ):
        """Test components working together."""
        # Test integration logic
        pass
```

### E2E Test Example

```python
import pytest

@pytest.mark.e2e
@pytest.mark.slow
class TestUserWorkflow:
    """Test complete user workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_workflow(self, temp_dir):
        """Test end-to-end workflow."""
        # Test complete workflow
        pass
```

## Mocking Guidelines

### Mock External APIs

Always mock external API calls to:
- Avoid hitting rate limits
- Ensure tests run offline
- Keep tests fast and deterministic

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_with_mocked_api(self):
    with patch('aiohttp.ClientSession.post') as mock_post:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {"result": "ok"}
        mock_post.return_value.__aenter__.return_value = mock_response
        
        # Test code here
```

### Mock File Operations

Use temporary directories and files:

```python
@pytest.mark.asyncio
async def test_file_operation(self, temp_dir):
    test_file = temp_dir / "test.txt"
    test_file.write_text("test content")
    
    # Test file operations
```

### Mock Database

Use temporary databases:

```python
@pytest.mark.asyncio
async def test_database_operation(self, temp_db):
    db = Database(temp_db)
    await db.initialize()
    
    # Test database operations
```

## Test Utilities

Helper functions in `tests/utils/helpers.py`:

```python
from tests.utils import (
    create_test_file,
    mock_llm_response,
    assert_file_exists,
    assert_cost_within,
    wait_for_condition,
)

# Create test file
test_file = create_test_file(path, content)

# Create mock response
response = mock_llm_response("Test response", cost=0.001)

# Assertions
assert_file_exists(path)
assert_cost_within(actual=0.0015, expected=0.001, tolerance=0.001)

# Wait for condition
await wait_for_condition(lambda: condition_met, timeout=5.0)
```

## Coverage Expectations

Target coverage levels:
- **Overall**: 80%+
- **Providers**: 85%+
- **Agents**: 80%+
- **Tracking**: 90%+
- **Storage**: 85%+

Areas excluded from coverage:
- `__main__` blocks
- Abstract methods
- Debug/logging code
- Type checking blocks

## CI/CD Integration

### GitHub Actions

See `.github/workflows/test.yml` for CI configuration.

Tests run on:
- Pull requests
- Push to main branch
- Daily schedule

### Local Pre-commit

Run tests before committing:

```bash
# Add to .git/hooks/pre-commit
#!/bin/bash
pytest tests/unit -x
```

## Performance Testing

### Running Benchmarks

```bash
# Run performance tests
pytest tests/performance/ -v

# With benchmarking output
pytest tests/performance/ --benchmark-only
```

### Writing Performance Tests

```python
import pytest
import time

@pytest.mark.slow
def test_performance_benchmark():
    start = time.time()
    
    # Code to benchmark
    result = expensive_operation()
    
    elapsed = time.time() - start
    assert elapsed < 1.0  # Should complete in under 1 second
```

## Debugging Tests

### Run with Debug Output

```bash
# Show print statements
pytest -s

# Show local variables on failure
pytest -l

# Enter debugger on failure
pytest --pdb

# Stop after first failure
pytest -x
```

### Debug Specific Test

```python
# Add breakpoint in test
def test_something():
    import pdb; pdb.set_trace()
    # Test code
```

## Common Issues

### Tests Timing Out

If tests timeout, increase the timeout:

```python
@pytest.mark.timeout(60)  # 60 seconds
async def test_slow_operation():
    pass
```

### Async Tests Not Running

Ensure `pytest-asyncio` is installed and tests are marked:

```python
@pytest.mark.asyncio
async def test_async_function():
    result = await async_operation()
    assert result is not None
```

### Database Locked Errors

Use separate database for each test:

```python
@pytest.mark.asyncio
async def test_database(self, temp_db):
    # Each test gets its own temp_db
    pass
```

### Import Errors

Ensure project is installed in development mode:

```bash
pip install -e .
```

## Best Practices

1. **Isolate Tests**: Each test should be independent
2. **Mock External Services**: Don't hit real APIs
3. **Use Fixtures**: Share setup code via fixtures
4. **Clear Names**: Use descriptive test names
5. **Arrange-Act-Assert**: Follow AAA pattern
6. **Test One Thing**: Each test should verify one behavior
7. **Fast Tests**: Keep unit tests under 1 second
8. **Cleanup**: Clean up resources in fixtures
9. **Deterministic**: Tests should always produce same results
10. **Document**: Add docstrings to explain test purpose

## Contributing

When adding new tests:

1. Place in appropriate directory (unit/integration/e2e)
2. Use existing fixtures when possible
3. Add new fixtures to `conftest.py` if reusable
4. Mark tests appropriately (`@pytest.mark.unit`, etc.)
5. Mock external dependencies
6. Ensure tests pass: `pytest tests/`
7. Check coverage: `pytest --cov=src`

## Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [pytest-asyncio Documentation](https://pytest-asyncio.readthedocs.io/)
- [pytest-cov Documentation](https://pytest-cov.readthedocs.io/)
- [unittest.mock Documentation](https://docs.python.org/3/library/unittest.mock.html)
