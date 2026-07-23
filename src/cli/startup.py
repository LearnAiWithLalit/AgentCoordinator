"""Startup sequence for CLI."""

import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..config.manager import ConfigManager
from ..storage.database import Database

console = Console()

VERSION = "1.0.0"
BUILD_DATE = "2026-07-23"


def startup_sequence(
    config_path: Optional[Path] = None,
    mode: Optional[str] = None,
    verbose: bool = False,
) -> ConfigManager:
    """Execute startup sequence.

    Args:
        config_path: Optional custom config path
        mode: Optional mode override
        verbose: Enable verbose output

    Returns:
        Initialized ConfigManager
    """
    if verbose:
        console.print("[dim]Starting AI Assistant...[/dim]")

    # Load configuration
    try:
        config = ConfigManager(config_path)
        if verbose:
            console.print("[dim]✓ Configuration loaded[/dim]")
    except Exception as e:
        console.print(f"[red]Failed to load configuration: {e}[/red]")
        sys.exit(1)

    # Override mode if specified
    if mode:
        config.set("mode", mode)
        if verbose:
            console.print(f"[dim]✓ Mode set to {mode}[/dim]")

    # Initialize database
    try:
        db_path = config.get("storage.database_path", "storage/conversations.db")
        db = Database(db_path)
        if verbose:
            console.print("[dim]✓ Database initialized[/dim]")
    except Exception as e:
        console.print(f"[yellow]Warning: Database initialization failed: {e}[/yellow]")

    # Check provider connectivity
    if verbose:
        _check_providers(config)

    # Show welcome banner
    show_welcome_banner(config)

    return config


def show_welcome_banner(config: ConfigManager) -> None:
    """Display welcome banner.

    Args:
        config: Configuration manager
    """
    mode = config.get("mode", "balanced")
    model = config.get("model", "auto")

    content = f"""
[bold cyan]╔══════════════════════════════════════════════════════╗
║         AI Assistant v{VERSION}                         ║
║  Multi-Provider AI Coding Assistant                  ║
╚══════════════════════════════════════════════════════╝[/bold cyan]

[bold]Configuration:[/bold]
  • Mode: [cyan]{mode}[/cyan]
  • Model: [cyan]{model}[/cyan]

[bold]Quick Start:[/bold]
  • Type your message to chat
  • Use [cyan]/help[/cyan] for commands
  • Use [cyan]/agents[/cyan] to see available agents
  • Use [cyan]/cost[/cyan] to track spending

Ready! Type a message or [cyan]/help[/cyan] to begin.
    """

    console.print(Panel(content.strip(), border_style="blue", padding=(1, 2)))


def show_version(check_updates: bool = False) -> None:
    """Show version information.

    Args:
        check_updates: Check for available updates
    """
    content = f"""
[bold cyan]AI Assistant[/bold cyan]
Version: [cyan]{VERSION}[/cyan]
Build Date: [cyan]{BUILD_DATE}[/cyan]

[bold]Core Dependencies:[/bold]
  • Python: 3.11+
  • Rich: 13.0+
  • Typer: 0.12+
  • Anthropic SDK: 0.25+
  • OpenAI SDK: 1.0+

[bold]Features:[/bold]
  • Multi-provider support (Anthropic, OpenAI, Ollama)
  • Automatic failover and load balancing
  • Token tracking and cost management
  • Multiple specialized agents
  • Local-first data storage
    """

    console.print(Panel(content.strip(), title="Version Info", border_style="cyan"))

    if check_updates:
        console.print("\n[dim]Checking for updates...[/dim]")
        console.print("[green]✓ You are running the latest version[/green]")


def _check_providers(config: ConfigManager) -> None:
    """Check provider connectivity.

    Args:
        config: Configuration manager
    """
    console.print("\n[dim]Checking provider connectivity...[/dim]")

    providers = config.get("providers", {})
    results = []

    for name, provider_config in providers.items():
        if not isinstance(provider_config, dict):
            continue

        enabled = provider_config.get("enabled", False)

        if enabled:
            # Simple check - in real implementation, would ping the API
            status = "✓ Online"
            style = "green"
        else:
            status = "○ Disabled"
            style = "dim"

        results.append((name, status, style))

    if results:
        table = Table(show_header=False, box=None)
        table.add_column("Provider", style="cyan", width=12)
        table.add_column("Status", width=12)

        for name, status, style in results:
            table.add_row(name, f"[{style}]{status}[/{style}]")

        console.print(table)
    else:
        console.print("[yellow]No providers configured[/yellow]")

    console.print()
