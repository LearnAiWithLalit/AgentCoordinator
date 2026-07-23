"""Error handling for CLI."""

import sys
import traceback
from typing import Optional, List

from rich.console import Console
from rich.panel import Panel

console = Console()


def handle_cli_error(error: Exception, verbose: bool = False) -> None:
    """Handle CLI errors with user-friendly messages.

    Args:
        error: Exception that occurred
        verbose: Show detailed error information
    """
    error_type = type(error).__name__
    error_msg = str(error)

    # Get suggestions based on error type
    suggestions = _get_error_suggestions(error_type, error_msg)

    # Display error
    content = f"[red]❌ Error: {error_msg}[/red]"

    if suggestions:
        content += "\n\n[yellow]💡 Suggestions:[/yellow]"
        for suggestion in suggestions:
            content += f"\n  • {suggestion}"

    if verbose:
        content += f"\n\n[dim]Error type: {error_type}[/dim]"
        content += f"\n[dim]Traceback:\n{traceback.format_exc()}[/dim]"

    console.print(Panel(
        content,
        title="[bold red]Error[/bold red]",
        border_style="red",
        padding=(1, 2),
    ))


def _get_error_suggestions(error_type: str, error_msg: str) -> List[str]:
    """Get suggestions based on error type.

    Args:
        error_type: Type of error
        error_msg: Error message

    Returns:
        List of suggestions
    """
    suggestions = []

    # Connection errors
    if "connection" in error_msg.lower() or "network" in error_msg.lower():
        suggestions.extend([
            "Check your internet connection",
            "Verify provider API endpoints are accessible",
            "Try using a different provider with /provider <name> enable",
            "Use /mode local_only to work offline",
        ])

    # Authentication errors
    elif "api key" in error_msg.lower() or "unauthorized" in error_msg.lower() or "401" in error_msg:
        suggestions.extend([
            "Check your API keys are set correctly",
            "Verify API key environment variables: ANTHROPIC_API_KEY, OPENAI_API_KEY, etc.",
            "Use /config show to view current configuration",
            "Try a different provider with valid credentials",
        ])

    # Rate limit errors
    elif "rate limit" in error_msg.lower() or "429" in error_msg:
        suggestions.extend([
            "Wait a few moments and try again",
            "Switch to a different provider with /provider",
            "Use /mode cost_optimized to reduce request frequency",
            "Check your quota with /usage",
        ])

    # Budget errors
    elif "budget" in error_msg.lower() or "limit" in error_msg.lower():
        suggestions.extend([
            "Check your current budget with /budget",
            "Increase your limit with /limit <amount>",
            "View usage breakdown with /usage",
            "Get cost optimization tips with /optimize",
        ])

    # Model errors
    elif "model" in error_msg.lower() or "not found" in error_msg.lower():
        suggestions.extend([
            "Check available models with /config show",
            "Try a different model with /model <name>",
            "Use /mode balanced for automatic model selection",
            "Verify the provider supports this model",
        ])

    # File errors
    elif "file" in error_msg.lower() or "path" in error_msg.lower():
        suggestions.extend([
            "Check the file path is correct",
            "Verify you have permission to access the file",
            "Use absolute paths instead of relative paths",
            "Check if the file exists",
        ])

    # Agent errors
    elif "agent" in error_msg.lower():
        suggestions.extend([
            "List available agents with /agents",
            "Switch to a specific agent with /agent <name>",
            "Try /code, /chat, /browse, or /memory shortcuts",
            "Enable auto-routing with /auto on",
        ])

    # Configuration errors
    elif "config" in error_msg.lower():
        suggestions.extend([
            "Validate your configuration with: ai-assistant config validate",
            "Reset to defaults with: ai-assistant config reset",
            "Check configuration with /config show",
            "Edit configuration interactively with: ai-assistant config edit",
        ])

    # Generic fallback
    if not suggestions:
        suggestions.extend([
            "Check system status with /status",
            "View help with /help",
            "Try running with --verbose for more details",
            "Check the documentation for troubleshooting",
        ])

    return suggestions


class CLIException(Exception):
    """Base exception for CLI errors."""

    def __init__(self, message: str, suggestions: Optional[List[str]] = None):
        """Initialize CLI exception.

        Args:
            message: Error message
            suggestions: Optional list of suggestions
        """
        super().__init__(message)
        self.suggestions = suggestions or []


class ProviderError(CLIException):
    """Provider-related error."""
    pass


class ConfigurationError(CLIException):
    """Configuration-related error."""
    pass


class BudgetExceededError(CLIException):
    """Budget limit exceeded error."""
    pass


class AgentError(CLIException):
    """Agent-related error."""
    pass
