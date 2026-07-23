"""Main CLI application using Typer."""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from .startup import startup_sequence, show_version
from .interactive import InteractiveSession
from .config_cli import config_app
from .status_dashboard import show_status_dashboard
from .error_handler import handle_cli_error
from .models import models_cli
from .setup import setup_wizard

# Create main Typer app
app = typer.Typer(
    name="ai-assistant",
    help="Multi-Provider AI Coding Assistant",
    add_completion=True,
    rich_markup_mode="rich",
)

# Add config subcommand
app.add_typer(config_app, name="config")

# Add models subcommand
app.add_typer(models_cli, name="models")

console = Console()


@app.command()
def start(
    agent: Optional[str] = typer.Option(
        None,
        "--agent",
        "-a",
        help="Start with specific agent (code/chat/browser/memory)",
    ),
    mode: Optional[str] = typer.Option(
        None,
        "--mode",
        "-m",
        help="Operating mode (balanced/performance/cost_optimized/local_only)",
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        help="Override model selection",
    ),
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to custom configuration file",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose output",
    ),
    no_stream: bool = typer.Option(
        False,
        "--no-stream",
        help="Disable streaming responses",
    ),
) -> None:
    """Start interactive AI assistant session."""
    try:
        # Run startup sequence
        config = startup_sequence(
            config_path=config_path,
            mode=mode,
            verbose=verbose,
        )

        # Start interactive session
        session = InteractiveSession(
            config=config,
            initial_agent=agent,
            initial_model=model,
            stream_responses=not no_stream,
            verbose=verbose,
        )

        asyncio.run(session.run())

    except KeyboardInterrupt:
        console.print("\n[yellow]Session interrupted by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        handle_cli_error(e, verbose=verbose)
        sys.exit(1)


@app.command()
def chat(
    message: str = typer.Argument(..., help="Message to send"),
    agent: Optional[str] = typer.Option(
        "chat",
        "--agent",
        "-a",
        help="Agent to use",
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        help="Model to use",
    ),
    mode: Optional[str] = typer.Option(
        None,
        "--mode",
        "-m",
        help="Operating mode",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose output",
    ),
) -> None:
    """Send a one-shot chat message."""
    try:
        from .one_shot import execute_one_shot

        result = asyncio.run(
            execute_one_shot(
                message=message,
                agent_name=agent,
                model=model,
                mode=mode,
                verbose=verbose,
            )
        )

        console.print(result)

    except Exception as e:
        handle_cli_error(e, verbose=verbose)
        sys.exit(1)


@app.command()
def code(
    task: str = typer.Argument(..., help="Coding task description"),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        help="Model to use",
    ),
    mode: Optional[str] = typer.Option(
        None,
        "--mode",
        "-m",
        help="Operating mode",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose output",
    ),
) -> None:
    """Execute a one-shot coding task."""
    try:
        from .one_shot import execute_one_shot

        result = asyncio.run(
            execute_one_shot(
                message=task,
                agent_name="code",
                model=model,
                mode=mode,
                verbose=verbose,
            )
        )

        console.print(result)

    except Exception as e:
        handle_cli_error(e, verbose=verbose)
        sys.exit(1)


@app.command()
def status(
    watch: bool = typer.Option(
        False,
        "--watch",
        "-w",
        help="Watch mode with auto-refresh",
    ),
) -> None:
    """Show system status dashboard."""
    try:
        show_status_dashboard(watch=watch)
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting status dashboard[/yellow]")
    except Exception as e:
        handle_cli_error(e)
        sys.exit(1)


@app.command()
def history(
    limit: int = typer.Option(
        20,
        "--limit",
        "-n",
        help="Number of messages to show",
    ),
    search: Optional[str] = typer.Option(
        None,
        "--search",
        "-s",
        help="Search for specific text",
    ),
    export_path: Optional[Path] = typer.Option(
        None,
        "--export",
        "-e",
        help="Export history to file",
    ),
) -> None:
    """Show conversation history."""
    try:
        from .history import show_history

        asyncio.run(
            show_history(
                limit=limit,
                search=search,
                export_path=export_path,
            )
        )

    except Exception as e:
        handle_cli_error(e)
        sys.exit(1)


@app.command()
def export(
    format: str = typer.Argument(
        ...,
        help="Export format (json/markdown/html)",
    ),
    output: Path = typer.Argument(
        ...,
        help="Output file path",
    ),
    session_id: Optional[str] = typer.Option(
        None,
        "--session",
        "-s",
        help="Specific session ID to export",
    ),
) -> None:
    """Export conversation data."""
    try:
        from .export import export_data

        asyncio.run(
            export_data(
                format=format,
                output_path=output,
                session_id=session_id,
            )
        )

        console.print(f"[green]✓ Exported to {output}[/green]")

    except Exception as e:
        handle_cli_error(e)
        sys.exit(1)


@app.command()
def version(
    check_updates: bool = typer.Option(
        False,
        "--check-updates",
        help="Check for available updates",
    ),
) -> None:
    """Show version information."""
    show_version(check_updates=check_updates)


@app.command()
def setup() -> None:
    """Run the interactive setup wizard for first-time configuration."""
    try:
        setup_wizard()
    except KeyboardInterrupt:
        console.print("\n[yellow]Setup cancelled by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Setup error: {e}[/red]")
        sys.exit(1)


@app.callback()
def main_callback() -> None:
    """AI Assistant - Multi-Provider AI Coding Assistant."""
    pass


def main() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
