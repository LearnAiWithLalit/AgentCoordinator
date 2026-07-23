"""Token counting utilities with provider-specific accuracy."""

from typing import Optional, List, Dict, Any
import re


def estimate_tokens(text: str) -> int:
    """Estimate tokens in text using character count.

    This is a rough approximation: ~4 characters per token.

    Args:
        text: Input text

    Returns:
        Estimated token count
    """
    return len(text) // 4


def estimate_message_tokens(messages: list[dict[str, str]]) -> int:
    """Estimate tokens in a list of messages.

    Args:
        messages: List of message dicts with 'role' and 'content'

    Returns:
        Estimated total token count
    """
    total = 0
    for msg in messages:
        # Count role and content
        total += estimate_tokens(msg.get("role", ""))
        total += estimate_tokens(msg.get("content", ""))
        # Add overhead for message structure
        total += 4

    # Add overhead for conversation structure
    total += 3
    return total


class TokenCounter:
    """Provider-specific token counting."""

    def __init__(self):
        """Initialize token counter."""
        self._tiktoken_cache = {}
        self._anthropic_client = None

    def count_tokens_anthropic(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-3-5-sonnet-20241022",
    ) -> int:
        """Count tokens using Anthropic's API.

        Args:
            messages: List of message dicts
            model: Model name

        Returns:
            Token count
        """
        try:
            # Try to use Anthropic's token counting API
            from anthropic import Anthropic
            import os

            if self._anthropic_client is None:
                api_key = os.environ.get("ANTHROPIC_API_KEY")
                if api_key:
                    self._anthropic_client = Anthropic(api_key=api_key)

            if self._anthropic_client:
                # Use count_tokens API
                result = self._anthropic_client.messages.count_tokens(
                    model=model,
                    messages=messages,
                )
                return result.input_tokens

        except Exception:
            pass

        # Fallback to estimation
        return estimate_message_tokens(messages)

    def count_tokens_openai(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4o-mini",
    ) -> int:
        """Count tokens using tiktoken library.

        Args:
            messages: List of message dicts
            model: Model name

        Returns:
            Token count
        """
        try:
            import tiktoken

            # Get encoding for model
            try:
                encoding = tiktoken.encoding_for_model(model)
            except KeyError:
                # Default to cl100k_base for GPT-4 and GPT-3.5-turbo
                encoding = tiktoken.get_encoding("cl100k_base")

            # Count tokens
            num_tokens = 0

            # Message overhead tokens
            tokens_per_message = 3
            tokens_per_name = 1

            for message in messages:
                num_tokens += tokens_per_message

                for key, value in message.items():
                    if isinstance(value, str):
                        num_tokens += len(encoding.encode(value))

                    if key == "name":
                        num_tokens += tokens_per_name

            # Every reply is primed with assistant message
            num_tokens += 3

            return num_tokens

        except ImportError:
            # tiktoken not installed - fallback to estimation
            return estimate_message_tokens(messages)

    def count_tokens_ollama(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama3.1",
    ) -> int:
        """Estimate tokens for Ollama (no official API).

        Args:
            messages: List of message dicts
            model: Model name

        Returns:
            Estimated token count
        """
        # Ollama doesn't provide token counting API
        # Use character-based estimation
        total_chars = 0

        for message in messages:
            total_chars += len(message.get("role", ""))
            total_chars += len(message.get("content", ""))

        # Llama models typically ~3.5 chars per token
        return int(total_chars / 3.5)

    def count_tokens(
        self,
        messages: List[Dict[str, str]],
        provider: str,
        model: str,
    ) -> int:
        """Count tokens for any provider.

        Args:
            messages: List of message dicts
            provider: Provider name
            model: Model name

        Returns:
            Token count (accurate or estimated)
        """
        provider = provider.lower()

        if provider == "anthropic":
            return self.count_tokens_anthropic(messages, model)
        elif provider == "openai":
            return self.count_tokens_openai(messages, model)
        elif provider == "ollama":
            return self.count_tokens_ollama(messages, model)
        else:
            # Unknown provider - use generic estimation
            return estimate_message_tokens(messages)

    def count_text_tokens(
        self,
        text: str,
        provider: str,
        model: str,
    ) -> int:
        """Count tokens in plain text.

        Args:
            text: Input text
            provider: Provider name
            model: Model name

        Returns:
            Token count
        """
        # Convert to message format
        messages = [{"role": "user", "content": text}]
        return self.count_tokens(messages, provider, model)


# Global instance
_token_counter: Optional[TokenCounter] = None


def get_token_counter() -> TokenCounter:
    """Get global token counter instance.

    Returns:
        TokenCounter instance
    """
    global _token_counter

    if _token_counter is None:
        _token_counter = TokenCounter()

    return _token_counter


def format_token_count(count: int) -> str:
    """Format token count for display.

    Args:
        count: Token count

    Returns:
        Formatted string (e.g., "1.2K", "45")
    """
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)


def format_cost(cost: float, currency: str = "USD") -> str:
    """Format cost for display.

    Args:
        cost: Cost amount
        currency: Currency code

    Returns:
        Formatted string (e.g., "$0.0023", "$1.50")
    """
    if currency == "USD":
        symbol = "$"
    else:
        symbol = currency + " "

    if cost < 0.01:
        return f"{symbol}{cost:.4f}"
    return f"{symbol}{cost:.2f}"


class TokenBudget:
    """Track token usage against a budget."""

    def __init__(self, max_tokens: Optional[int] = None):
        """Initialize token budget.

        Args:
            max_tokens: Maximum tokens allowed (None for unlimited)
        """
        self.max_tokens = max_tokens
        self.used_tokens = 0

    def can_spend(self, tokens: int) -> bool:
        """Check if tokens can be spent.

        Args:
            tokens: Number of tokens to spend

        Returns:
            True if within budget
        """
        if self.max_tokens is None:
            return True
        return self.used_tokens + tokens <= self.max_tokens

    def spend(self, tokens: int) -> None:
        """Record token usage.

        Args:
            tokens: Number of tokens used

        Raises:
            ValueError: If exceeds budget
        """
        if not self.can_spend(tokens):
            raise ValueError(
                f"Token budget exceeded: {self.used_tokens + tokens} > {self.max_tokens}"
            )
        self.used_tokens += tokens

    def remaining(self) -> Optional[int]:
        """Get remaining tokens.

        Returns:
            Remaining tokens or None if unlimited
        """
        if self.max_tokens is None:
            return None
        return max(0, self.max_tokens - self.used_tokens)

    def reset(self) -> None:
        """Reset token counter."""
        self.used_tokens = 0

    def get_usage_percentage(self) -> Optional[float]:
        """Get usage as percentage.

        Returns:
            Usage percentage (0-100) or None if unlimited
        """
        if self.max_tokens is None:
            return None
        return (self.used_tokens / self.max_tokens) * 100
