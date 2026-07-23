# Contributing to AI Assistant

Thank you for your interest in contributing to AI Assistant! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Coding Standards](#coding-standards)
- [Testing Requirements](#testing-requirements)
- [Pull Request Process](#pull-request-process)
- [Release Process](#release-process)

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors, regardless of:
- Experience level
- Gender identity and expression
- Sexual orientation
- Disability
- Personal appearance
- Body size
- Race
- Ethnicity
- Age
- Religion
- Nationality

### Our Standards

**Positive behaviors**:
- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Accepting constructive criticism gracefully
- Focusing on what's best for the community
- Showing empathy towards other contributors

**Unacceptable behaviors**:
- Harassment, trolling, or insulting comments
- Personal or political attacks
- Publishing others' private information
- Any conduct inappropriate in a professional setting

### Enforcement

Violations can be reported to the project maintainers. All complaints will be reviewed and investigated promptly and fairly.

## Getting Started

### Ways to Contribute

1. **Report Bugs**: Submit detailed bug reports
2. **Suggest Features**: Propose new features or improvements
3. **Fix Issues**: Pick up open issues and submit fixes
4. **Improve Documentation**: Enhance docs, add examples
5. **Write Tests**: Increase test coverage
6. **Code Review**: Review pull requests from others

### Before You Start

1. **Check existing issues**: Avoid duplicates
2. **Discuss major changes**: Open an issue first for significant changes
3. **Read the docs**: Familiarize yourself with the architecture
4. **Review coding standards**: Follow project conventions

## Development Setup

### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant

# Add upstream remote
git remote add upstream https://github.com/ORIGINAL_OWNER/ai-assistant.git
```

### 2. Set Up Development Environment

```bash
# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### 3. Configure for Development

```bash
# Copy example config
cp config/default.yaml ~/.config/ai-assistant/config.yaml

# Set up development database
python scripts/init_dev_db.py

# Run tests to verify setup
pytest tests/ -v
```

### 4. Create a Branch

```bash
# Update main branch
git checkout main
git pull upstream main

# Create feature branch
git checkout -b feature/your-feature-name

# Or for bug fixes
git checkout -b fix/bug-description
```

## Coding Standards

### Python Style Guide

We follow **PEP 8** with some modifications:

- **Line length**: 100 characters (not 79)
- **Imports**: Sorted with `isort`
- **Formatting**: Automated with `black`
- **Type hints**: Required for all functions
- **Docstrings**: Required for all public APIs

### Code Formatting

```bash
# Format code with black
black src/ tests/

# Sort imports
isort src/ tests/

# Check style
ruff src/ tests/

# Type checking
mypy src/
```

### Type Hints

Always use type hints:

```python
# Good
def process_message(message: str, max_length: int = 100) -> Dict[str, Any]:
    """Process a message and return metadata."""
    return {"content": message[:max_length], "truncated": len(message) > max_length}

# Bad
def process_message(message, max_length=100):
    return {"content": message[:max_length], "truncated": len(message) > max_length}
```

### Docstrings

Use Google-style docstrings:

```python
def calculate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    """Calculate the cost for token usage.
    
    Args:
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        model: Model identifier (e.g., 'claude-3-5-sonnet-20241022')
    
    Returns:
        Total cost in USD
    
    Raises:
        ValueError: If token counts are negative
        KeyError: If model is not found in pricing table
    
    Example:
        >>> calculate_cost(1000, 500, 'gpt-4o-mini')
        0.00045
    """
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts must be non-negative")
    
    # Implementation...
```

### Error Handling

Be explicit with error handling:

```python
# Good
try:
    response = await provider.chat(messages)
except ProviderError as e:
    logger.error(f"Provider error: {e}", exc_info=True)
    raise
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
    raise ProviderError(f"Failed to complete request: {e}") from e

# Bad
try:
    response = await provider.chat(messages)
except:
    pass
```

### Logging

Use structured logging:

```python
import logging

logger = logging.getLogger(__name__)

# Good
logger.info(
    "Provider request completed",
    extra={
        "provider": provider.name,
        "model": model,
        "tokens": tokens,
        "cost": cost,
        "duration_ms": duration
    }
)

# Bad
logger.info(f"Request done: {provider.name} {model} {tokens} {cost}")
```

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Files | `snake_case.py` | `provider_router.py` |
| Classes | `PascalCase` | `ProviderRouter` |
| Functions | `snake_case()` | `calculate_cost()` |
| Variables | `snake_case` | `total_cost` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT` |
| Private | `_leading_underscore` | `_internal_method()` |

### Async/Await

Use async consistently:

```python
# Good - async all the way
async def process_request(message: str) -> Response:
    result = await provider.chat([{"role": "user", "content": message}])
    await storage.save(result)
    return result

# Bad - mixing sync and async
def process_request(message: str) -> Response:
    result = asyncio.run(provider.chat([{"role": "user", "content": message}]))
    storage.save(result)  # Blocking!
    return result
```

## Testing Requirements

### Test Structure

```
tests/
├── unit/                  # Unit tests (fast, isolated)
│   ├── providers/
│   ├── agents/
│   └── utils/
├── integration/           # Integration tests (slower, multiple components)
│   ├── test_failover.py
│   └── test_end_to_end.py
└── fixtures/              # Test fixtures and mocks
    └── conftest.py
```

### Writing Tests

Use `pytest` with `pytest-asyncio`:

```python
import pytest
from src.providers import OllamaProvider

class TestOllamaProvider:
    """Test suite for OllamaProvider."""
    
    @pytest.fixture
    async def provider(self):
        """Create a test provider instance."""
        config = {"endpoint": "http://localhost:11434", "model": "codellama"}
        provider = OllamaProvider(config)
        yield provider
        await provider.close()
    
    @pytest.mark.asyncio
    async def test_health_check_success(self, provider):
        """Test successful health check."""
        # Arrange
        # (provider is set up by fixture)
        
        # Act
        is_healthy = await provider.health_check()
        
        # Assert
        assert is_healthy is True
    
    @pytest.mark.asyncio
    async def test_chat_returns_response(self, provider):
        """Test chat returns valid response."""
        # Arrange
        messages = [{"role": "user", "content": "Hello"}]
        
        # Act
        response = await provider.chat(messages)
        
        # Assert
        assert response.content
        assert response.provider == "ollama"
        assert response.tokens_used > 0
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/providers/test_ollama.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run only fast tests (skip integration)
pytest tests/unit/ -v

# Run with specific markers
pytest -m "not slow" -v
```

### Test Coverage Requirements

- **Minimum coverage**: 80% overall
- **Critical modules**: 90%+ (providers, agents, router)
- **New code**: Must maintain or improve coverage

### Mocking

Use `pytest-mock` for mocking:

```python
@pytest.mark.asyncio
async def test_failover_on_error(mocker):
    """Test failover when primary provider fails."""
    # Mock primary provider to fail
    mock_ollama = mocker.Mock()
    mock_ollama.chat.side_effect = ProviderError("Connection failed")
    
    # Mock secondary provider to succeed
    mock_anthropic = mocker.Mock()
    mock_anthropic.chat.return_value = Response(content="Success", provider="anthropic")
    
    # Create router with mocked providers
    router = ProviderRouter(providers=[mock_ollama, mock_anthropic])
    
    # Test failover
    response = await router.chat(messages)
    
    assert response.provider == "anthropic"
    assert mock_ollama.chat.called
    assert mock_anthropic.chat.called
```

## Pull Request Process

### 1. Before Submitting

- [ ] Tests pass: `pytest tests/ -v`
- [ ] Code formatted: `black src/ tests/`
- [ ] Imports sorted: `isort src/ tests/`
- [ ] Linting passes: `ruff src/ tests/`
- [ ] Type checking passes: `mypy src/`
- [ ] Documentation updated
- [ ] Changelog updated (for significant changes)

### 2. Commit Messages

Follow conventional commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples**:

```
feat(providers): add Google Gemini provider support

- Implement GeminiProvider class
- Add configuration for Gemini API
- Update router to include Gemini in fallback chain
- Add integration tests

Closes #123
```

```
fix(router): handle rate limit errors correctly

Previously, rate limit errors were treated as permanent failures.
Now they trigger retry with exponential backoff.

Fixes #456
```

### 3. Pull Request Template

When creating a PR, include:

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing performed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex logic
- [ ] Documentation updated
- [ ] Tests pass locally
- [ ] No new warnings

## Related Issues
Closes #issue_number
```

### 4. Review Process

1. **Automated checks**: CI runs tests, linting, type checking
2. **Code review**: At least one maintainer reviews
3. **Feedback**: Address review comments
4. **Approval**: Once approved, PR can be merged
5. **Merge**: Squash and merge (maintains clean history)

### 5. After Merge

1. **Delete branch**: Clean up your feature branch
2. **Update fork**: Sync with upstream
3. **Close issues**: Linked issues are auto-closed

## Release Process

### Versioning

We use [Semantic Versioning](https://semver.org/):

- **MAJOR**: Breaking changes (e.g., 1.0.0 → 2.0.0)
- **MINOR**: New features, backward compatible (e.g., 1.0.0 → 1.1.0)
- **PATCH**: Bug fixes, backward compatible (e.g., 1.0.0 → 1.0.1)

### Release Checklist

For maintainers:

1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Create release branch: `release/v1.2.0`
4. Run full test suite
5. Build and test package
6. Create GitHub release with notes
7. Publish to PyPI
8. Merge to main
9. Tag release: `git tag v1.2.0`

## Development Tips

### Running in Development Mode

```bash
# Install in editable mode
pip install -e .

# Run with development config
export AI_ASSISTANT_ENV=development
python -m src.cli.agent_commands
```

### Debugging

```bash
# Enable debug logging
export AI_ASSISTANT_LOG_LEVEL=DEBUG

# Use ipdb for debugging
pip install ipdb
# Add breakpoint in code:
import ipdb; ipdb.set_trace()
```

### Performance Profiling

```bash
# Profile code
python -m cProfile -o profile.stats your_script.py

# Analyze with snakeviz
pip install snakeviz
snakeviz profile.stats
```

## Questions or Issues?

- **Questions**: Open a discussion on GitHub Discussions
- **Bugs**: Open an issue with bug template
- **Features**: Open an issue with feature request template
- **Security**: Email security@example.com (private disclosure)

## Recognition

Contributors are recognized in:
- `CONTRIBUTORS.md` file
- GitHub contributors page
- Release notes for significant contributions

Thank you for contributing! 🎉

---

**Happy coding!** For more information, see:
- [Developer Guide](docs/DEVELOPER_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
