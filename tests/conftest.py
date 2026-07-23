"""
Pytest configuration and shared fixtures for all tests.
"""

import asyncio
import os
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Dict, Any
from unittest.mock import Mock, AsyncMock

import pytest
import pytest_asyncio
from datetime import datetime


# Configure pytest
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "e2e: End-to-end tests")
    config.addinivalue_line("markers", "slow: Slow tests")
    config.addinivalue_line("markers", "requires_ollama: Tests that need Ollama running")
    config.addinivalue_line("markers", "requires_api: Tests that need API keys")


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def temp_dir() -> AsyncGenerator[Path, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest_asyncio.fixture
async def temp_db(temp_dir: Path) -> AsyncGenerator[Path, None]:
    """Create a temporary test database."""
    db_path = temp_dir / "test.db"
    yield db_path
    # Cleanup
    if db_path.exists():
        db_path.unlink()


@pytest_asyncio.fixture
async def test_config(temp_dir: Path) -> Dict[str, Any]:
    """Create test configuration."""
    return {
        "storage": {
            "db_path": str(temp_dir / "test.db"),
            "backup_dir": str(temp_dir / "backups"),
            "export_dir": str(temp_dir / "exports"),
        },
        "providers": {
            "ollama": {
                "base_url": "http://localhost:11434",
                "default_model": "hermes3",
                "enabled": False,  # Disabled by default for tests
            },
            "anthropic": {
                "enabled": False,  # Disabled by default for tests
                "default_model": "claude-3-5-sonnet-20241022",
            },
            "openai": {
                "enabled": False,  # Disabled by default for tests
                "default_model": "gpt-4",
            },
        },
        "tracking": {
            "enabled": True,
            "daily_budget": 10.0,
            "alert_threshold": 0.8,
        },
        "agents": {
            "code": {"enabled": True},
            "chat": {"enabled": True},
            "browser": {"enabled": True},
            "memory": {"enabled": True},
        },
    }


@pytest_asyncio.fixture
async def mock_ollama_response() -> Dict[str, Any]:
    """Create a mock Ollama API response."""
    return {
        "model": "hermes3",
        "created_at": datetime.utcnow().isoformat(),
        "message": {
            "role": "assistant",
            "content": "This is a test response from Ollama.",
        },
        "done": True,
        "total_duration": 1000000000,
        "load_duration": 500000000,
        "prompt_eval_count": 10,
        "eval_count": 20,
    }


@pytest_asyncio.fixture
async def mock_anthropic_response() -> Dict[str, Any]:
    """Create a mock Anthropic API response."""
    return {
        "id": "msg_test123",
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": "This is a test response from Claude.",
            }
        ],
        "model": "claude-3-5-sonnet-20241022",
        "stop_reason": "end_turn",
        "usage": {
            "input_tokens": 10,
            "output_tokens": 20,
        },
    }


@pytest_asyncio.fixture
async def mock_openai_response() -> Dict[str, Any]:
    """Create a mock OpenAI API response."""
    return {
        "id": "chatcmpl-test123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "This is a test response from GPT-4.",
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30,
        },
    }


@pytest_asyncio.fixture
async def mock_ollama_provider():
    """Create a mock Ollama provider."""
    from unittest.mock import AsyncMock

    provider = AsyncMock()
    provider.name = "ollama"
    provider.is_available = AsyncMock(return_value=True)
    provider.chat = AsyncMock(return_value={
        "content": "Test response",
        "tokens": {"input": 10, "output": 20},
        "cost": 0.0,
        "model": "hermes3",
    })
    provider.list_models = AsyncMock(return_value=["hermes3", "llama3"])
    return provider


@pytest_asyncio.fixture
async def mock_anthropic_provider():
    """Create a mock Anthropic provider."""
    from unittest.mock import AsyncMock

    provider = AsyncMock()
    provider.name = "anthropic"
    provider.is_available = AsyncMock(return_value=True)
    provider.chat = AsyncMock(return_value={
        "content": "Test response from Claude",
        "tokens": {"input": 10, "output": 20},
        "cost": 0.003,
        "model": "claude-3-5-sonnet-20241022",
    })
    return provider


@pytest_asyncio.fixture
async def mock_openai_provider():
    """Create a mock OpenAI provider."""
    from unittest.mock import AsyncMock

    provider = AsyncMock()
    provider.name = "openai"
    provider.is_available = AsyncMock(return_value=True)
    provider.chat = AsyncMock(return_value={
        "content": "Test response from GPT",
        "tokens": {"input": 10, "output": 20},
        "cost": 0.006,
        "model": "gpt-4",
    })
    return provider


@pytest_asyncio.fixture
async def sample_conversation() -> Dict[str, Any]:
    """Create a sample conversation for testing."""
    return {
        "id": "conv_test123",
        "title": "Test Conversation",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "messages": [
            {
                "role": "user",
                "content": "Hello, how are you?",
                "timestamp": datetime.utcnow().isoformat(),
            },
            {
                "role": "assistant",
                "content": "I'm doing well, thank you!",
                "timestamp": datetime.utcnow().isoformat(),
            },
        ],
        "metadata": {
            "agent": "chat",
            "mode": "friendly",
            "tokens": {"input": 15, "output": 25},
            "cost": 0.002,
        },
    }


@pytest.fixture
def sample_code_file(temp_dir: Path) -> Path:
    """Create a sample code file for testing."""
    code_file = temp_dir / "sample.py"
    code_file.write_text("""
def hello_world():
    '''Print hello world.'''
    print("Hello, World!")

def add(a: int, b: int) -> int:
    '''Add two numbers.'''
    return a + b

class Calculator:
    def multiply(self, a: int, b: int) -> int:
        return a * b
""")
    return code_file


@pytest.fixture
def sample_project(temp_dir: Path) -> Path:
    """Create a sample project structure for testing."""
    project_dir = temp_dir / "project"
    project_dir.mkdir()

    # Create main.py
    (project_dir / "main.py").write_text("""
from utils import helper

def main():
    print("Main application")
    helper.do_something()

if __name__ == "__main__":
    main()
""")

    # Create utils directory
    utils_dir = project_dir / "utils"
    utils_dir.mkdir()
    (utils_dir / "__init__.py").write_text("")
    (utils_dir / "helper.py").write_text("""
def do_something():
    print("Doing something")
""")

    # Create tests directory
    tests_dir = project_dir / "tests"
    tests_dir.mkdir()
    (tests_dir / "__init__.py").write_text("")
    (tests_dir / "test_main.py").write_text("""
def test_main():
    assert True
""")

    return project_dir


@pytest.fixture
def mock_llm_response():
    """Factory for creating mock LLM responses."""
    def _create_response(
        content: str,
        input_tokens: int = 10,
        output_tokens: int = 20,
        cost: float = 0.001,
        model: str = "test-model",
    ) -> Dict[str, Any]:
        return {
            "content": content,
            "tokens": {
                "input": input_tokens,
                "output": output_tokens,
                "total": input_tokens + output_tokens,
            },
            "cost": cost,
            "model": model,
        }
    return _create_response
