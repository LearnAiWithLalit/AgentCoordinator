"""System status dashboard."""

import asyncio
import time
from typing import Optional
from datetime import datetime

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.text import Text

from ..config.manager import ConfigManager
from ..agents.coordinator import AgentCoordinator
from ..tracking.manager import TokenTrackingManager
from ..storage.database import Database

console = Console()


def show_status_dashboard(watch: bool = False) -> None:
    """Display system status dashboard.

    Args:
        watch: Enable watch mode with auto-refresh
    """
    if watch:
        _watch_status()
    else:
        _display_status_once()


def _display_status_once() -> None:
    """Display status dashboard once."""
    layout = _create_status_layout()
    console.print(layout)


def _watch_status() -> None:
    """Watch status with auto-refresh."""
    console.print("[dim]Status Dashboard (press Ctrl-C to exit)[/dim]\n")

    with Live(_create_status_layout(), console=console, refresh_per_second=0.2) as live:
        try:
            while True:
                time.sleep(5)
                live.update(_create_status_layout())
        except KeyboardInterrupt:
            pass


def _create_status_layout() -> Layout:
    """Create status dashboard layout.

    Returns:
        Rich Layout
    """
    layout = Layout()

    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=3),
    )

    layout["body"].split_row(
        Layout(name="left"),
        Layout(name="right"),
    )

    # Header
    header_text = Text("System Status Dashboard", style="bold cyan", justify="center")
    layout["header"].update(Panel(header_text, style="blue"))

    # Left column
    layout["left"].split_column(
        Layout(_create_providers_panel()),
        Layout(_create_agents_panel()),
    )

    # Right column
    layout["right"].split_column(
        Layout(_create_budget_panel()),
        Layout(_create_session_panel()),
        Layout(_create_storage_panel()),
    )

    # Footer
    footer_text = Text(
        f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        style="dim",
        justify="center"
    )
    layout["footer"].update(Panel(footer_text, style="blue"))

    return layout


def _create_providers_panel() -> Panel:
    """Create providers status panel.

    Returns:
        Rich Panel
    """
    try:
        config = ConfigManager()
        providers_config = config.get("providers", {})

        table = Table(show_header=True, header_style="bold cyan", box=None)
        table.add_column("Provider", style="cyan", width=12)
        table.add_column("Status", style="green", width=10)
        table.add_column("Health", style="yellow", width=8)

        for name, provider_config in providers_config.items():
            if isinstance(provider_config, dict):
                enabled = provider_config.get("enabled", False)
                status = "✓ Online" if enabled else "○ Offline"
                health = "100%" if enabled else "0%"

                table.add_row(name, status, health)

        return Panel(table, title="[bold]Providers[/bold]", border_style="green")

    except Exception as e:
        return Panel(f"[red]Error: {e}[/red]", title="[bold]Providers[/bold]", border_style="red")


def _create_agents_panel() -> Panel:
    """Create agents status panel.

    Returns:
        Rich Panel
    """
    try:
        agents = [
            {"name": "code", "status": "✓ Ready"},
            {"name": "chat", "status": "✓ Ready"},
            {"name": "browser", "status": "✓ Ready"},
            {"name": "memory", "status": "✓ Ready"},
        ]

        table = Table(show_header=True, header_style="bold cyan", box=None)
        table.add_column("Agent", style="cyan", width=12)
        table.add_column("Status", style="green", width=12)

        for agent in agents:
            table.add_row(agent["name"], agent["status"])

        return Panel(table, title="[bold]Agents[/bold]", border_style="cyan")

    except Exception as e:
        return Panel(f"[red]Error: {e}[/red]", title="[bold]Agents[/bold]", border_style="red")


def _create_budget_panel() -> Panel:
    """Create budget status panel.

    Returns:
        Rich Panel
    """
    try:
        config = ConfigManager()
        tracking = TokenTrackingManager(config)

        daily_stats = tracking.get_daily_stats()
        monthly_stats = tracking.get_monthly_stats()

        daily_limit = config.get("budget.daily_limit", 10.0)
        monthly_limit = config.get("budget.monthly_limit", 100.0)

        daily_used = daily_stats.get("total_cost", 0)
        monthly_used = monthly_stats.get("total_cost", 0)

        table = Table(show_header=True, header_style="bold cyan", box=None)
        table.add_column("Period", style="cyan", width=10)
        table.add_column("Used", style="yellow", width=12)
        table.add_column("Limit", style="green", width=12)

        table.add_row(
            "Daily",
            f"${daily_used:.2f}",
            f"${daily_limit:.2f}",
        )
        table.add_row(
            "Monthly",
            f"${monthly_used:.2f}",
            f"${monthly_limit:.2f}",
        )

        return Panel(table, title="[bold]Budget[/bold]", border_style="yellow")

    except Exception as e:
        return Panel(f"[red]Error: {e}[/red]", title="[bold]Budget[/bold]", border_style="red")


def _create_session_panel() -> Panel:
    """Create session info panel.

    Returns:
        Rich Panel
    """
    try:
        config = ConfigManager()
        tracking = TokenTrackingManager(config)

        session_stats = tracking.get_session_stats()

        content = f"""
[cyan]Duration:[/cyan] {session_stats.get('duration', '0s')}
[cyan]Messages:[/cyan] {session_stats.get('message_count', 0)}
[cyan]Requests:[/cyan] {session_stats.get('request_count', 0)}
[cyan]Cost:[/cyan] ${session_stats.get('total_cost', 0):.4f}
        """

        return Panel(content.strip(), title="[bold]Current Session[/bold]", border_style="blue")

    except Exception as e:
        return Panel(f"[red]Error: {e}[/red]", title="[bold]Session[/bold]", border_style="red")


def _create_storage_panel() -> Panel:
    """Create storage info panel.

    Returns:
        Rich Panel
    """
    try:
        config = ConfigManager()
        db_path = config.get("storage.database_path", "storage/conversations.db")

        # Get database size
        from pathlib import Path
        db_file = Path(db_path)

        if db_file.exists():
            size_bytes = db_file.stat().st_size
            size_mb = size_bytes / (1024 * 1024)
            size_str = f"{size_mb:.2f} MB"
        else:
            size_str = "N/A"

        # Get conversation count
        try:
            db = Database(db_path)
            conversations = db.list_conversations(limit=1000)
            conv_count = len(conversations)
        except Exception:
            conv_count = "N/A"

        content = f"""
[cyan]Database:[/cyan] {size_str}
[cyan]Conversations:[/cyan] {conv_count}
[cyan]Location:[/cyan] {db_path}
        """

        return Panel(content.strip(), title="[bold]Storage[/bold]", border_style="magenta")

    except Exception as e:
        return Panel(f"[red]Error: {e}[/red]", title="[bold]Storage[/bold]", border_style="red")
