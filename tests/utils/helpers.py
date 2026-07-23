"""Helper functions for testing."""

import asyncio
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from datetime import datetime


def create_test_file(path: Path, content: str) -> Path:
    """
    Create a test file with given content.

    Args:
        path: Path to the file
        content: Content to write

    Returns:
        Path to the created file
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def mock_llm_response(
    text: str,
    input_tokens: int = 10,
    output_tokens: int = 20,
    cost: float = 0.001,
    model: str = "test-model",
    provider: str = "test",
) -> Dict[str, Any]:
    """
    Create a mock LLM response.

    Args:
        text: Response text
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        cost: Cost of the request
        model: Model name
        provider: Provider name

    Returns:
        Mock response dictionary
    """
    return {
        "content": text,
        "tokens": {
            "input": input_tokens,
            "output": output_tokens,
            "total": input_tokens + output_tokens,
        },
        "cost": cost,
        "model": model,
        "provider": provider,
        "timestamp": datetime.utcnow().isoformat(),
    }


def assert_file_exists(path: Path, message: Optional[str] = None) -> None:
    """
    Assert that a file exists.

    Args:
        path: Path to check
        message: Optional error message
    """
    if not path.exists():
        msg = message or f"File does not exist: {path}"
        raise AssertionError(msg)


def assert_cost_within(
    actual: float,
    expected: float,
    tolerance: float = 0.0001,
    message: Optional[str] = None,
) -> None:
    """
    Assert that actual cost is within tolerance of expected.

    Args:
        actual: Actual cost
        expected: Expected cost
        tolerance: Acceptable difference
        message: Optional error message
    """
    diff = abs(actual - expected)
    if diff > tolerance:
        msg = message or (
            f"Cost {actual} not within {tolerance} of expected {expected} "
            f"(difference: {diff})"
        )
        raise AssertionError(msg)


async def wait_for_condition(
    condition: Callable[[], bool],
    timeout: float = 5.0,
    interval: float = 0.1,
    error_message: str = "Condition not met within timeout",
) -> None:
    """
    Wait for a condition to become true.

    Args:
        condition: Callable that returns True when condition is met
        timeout: Maximum time to wait in seconds
        interval: Check interval in seconds
        error_message: Error message if timeout is reached

    Raises:
        TimeoutError: If condition is not met within timeout
    """
    start_time = asyncio.get_event_loop().time()
    while True:
        if condition():
            return

        elapsed = asyncio.get_event_loop().time() - start_time
        if elapsed >= timeout:
            raise TimeoutError(error_message)

        await asyncio.sleep(interval)


def assert_tokens_counted(response: Dict[str, Any]) -> None:
    """
    Assert that a response has token counts.

    Args:
        response: Response dictionary
    """
    assert "tokens" in response, "Response missing tokens"
    assert "input" in response["tokens"], "Response missing input tokens"
    assert "output" in response["tokens"], "Response missing output tokens"
    assert response["tokens"]["input"] > 0, "Input tokens should be > 0"
    assert response["tokens"]["output"] > 0, "Output tokens should be > 0"


def assert_valid_conversation(conversation: Dict[str, Any]) -> None:
    """
    Assert that a conversation has required fields.

    Args:
        conversation: Conversation dictionary
    """
    required_fields = ["id", "title", "created_at", "messages"]
    for field in required_fields:
        assert field in conversation, f"Conversation missing {field}"

    assert isinstance(conversation["messages"], list), "Messages should be a list"
    assert len(conversation["messages"]) > 0, "Conversation should have messages"


def assert_valid_message(message: Dict[str, Any]) -> None:
    """
    Assert that a message has required fields.

    Args:
        message: Message dictionary
    """
    required_fields = ["role", "content", "timestamp"]
    for field in required_fields:
        assert field in message, f"Message missing {field}"

    assert message["role"] in ["user", "assistant", "system"], "Invalid message role"
    assert isinstance(message["content"], str), "Content should be a string"
