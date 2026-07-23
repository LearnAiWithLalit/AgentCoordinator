"""Real-time cost dashboard for monitoring usage."""

from datetime import datetime, date
from typing import Optional, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, BarColumn, TextColumn
from rich.layout import Layout
from rich.live import Live
from rich import box

from .usage_tracker import UsageTracker
from .pricing import format_cost


class Dashboard:
    """Real-time cost and usage dashboard."""

    def __init__(
        self,
        tracker: UsageTracker,
        daily_limit: Optional[float] = None,
        monthly_limit: Optional[float] = None,
    ):
        """Initialize dashboard.

        Args:
            tracker: UsageTracker instance
            daily_limit: Optional daily cost limit
            monthly_limit: Optional monthly cost limit
        """
        self.tracker = tracker
        self.daily_limit = daily_limit
        self.monthly_limit = monthly_limit
        self.console = Console()

    def show_session_summary(self) -> None:
        """Display current session summary."""
        stats = self.tracker.get_session_stats()

        # Create summary table
        table = Table(title="Session Summary", box=box.ROUNDED)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        duration_mins = stats["duration_seconds"] / 60
        table.add_row("Session ID", stats["session_id"][:8])
        table.add_row("Duration", f"{duration_mins:.1f} minutes")
        table.add_row("Total Cost", format_cost(stats["total_cost"]))
        table.add_row("Total Tokens", f"{stats['total_tokens']:,}")
        table.add_row("Total Requests", str(stats["total_requests"]))
        table.add_row("Avg Cost/Request", format_cost(stats["avg_cost_per_request"]))
        table.add_row("Avg Tokens/Request", f"{stats['avg_tokens_per_request']:.0f}")

        self.console.print(table)

    def show_provider_breakdown(self) -> None:
        """Display provider usage breakdown."""
        provider_stats = self.tracker.get_provider_stats()

        if not provider_stats:
            self.console.print("[yellow]No provider usage yet[/yellow]")
            return

        # Create provider table
        table = Table(title="Provider Breakdown", box=box.ROUNDED)
        table.add_column("Provider", style="cyan")
        table.add_column("Cost", style="green", justify="right")
        table.add_column("Tokens", style="blue", justify="right")
        table.add_column("Requests", style="magenta", justify="right")
        table.add_column("Success Rate", style="yellow", justify="right")
        table.add_column("Avg Response", style="white", justify="right")

        # Sort by cost (descending)
        sorted_providers = sorted(
            provider_stats.items(),
            key=lambda x: x[1]["total_cost"],
            reverse=True,
        )

        for provider, stats in sorted_providers:
            table.add_row(
                provider.capitalize(),
                format_cost(stats["total_cost"]),
                f"{stats['total_tokens']:,}",
                str(stats["request_count"]),
                f"{stats['success_rate']:.1f}%",
                f"{stats['avg_response_time']:.2f}s",
            )

        self.console.print(table)

    def show_agent_breakdown(self) -> None:
        """Display agent usage breakdown."""
        agent_stats = self.tracker.get_agent_stats()

        if not agent_stats:
            self.console.print("[yellow]No agent usage yet[/yellow]")
            return

        # Create agent table
        table = Table(title="Agent Breakdown", box=box.ROUNDED)
        table.add_column("Agent", style="cyan")
        table.add_column("Cost", style="green", justify="right")
        table.add_column("Tokens", style="blue", justify="right")
        table.add_column("Requests", style="magenta", justify="right")
        table.add_column("Avg Cost/Req", style="yellow", justify="right")

        # Sort by cost (descending)
        sorted_agents = sorted(
            agent_stats.items(),
            key=lambda x: x[1]["total_cost"],
            reverse=True,
        )

        for agent, stats in sorted_agents:
            table.add_row(
                agent.capitalize(),
                format_cost(stats["total_cost"]),
                f"{stats['total_tokens']:,}",
                str(stats["request_count"]),
                format_cost(stats["avg_cost_per_request"]),
            )

        self.console.print(table)

    def show_budget_status(
        self,
        daily_cost: float,
        monthly_cost: float,
    ) -> None:
        """Display budget status with progress bars.

        Args:
            daily_cost: Current daily cost
            monthly_cost: Current monthly cost
        """
        self.console.print("\n[bold]Budget Status[/bold]\n")

        # Daily budget
        if self.daily_limit:
            daily_percent = min((daily_cost / self.daily_limit) * 100, 100)
            daily_remaining = max(self.daily_limit - daily_cost, 0)

            # Color based on usage
            if daily_percent >= 90:
                color = "red"
            elif daily_percent >= 80:
                color = "yellow"
            else:
                color = "green"

            self.console.print(f"[bold]Daily Limit:[/bold] {format_cost(self.daily_limit)}")
            self.console.print(f"Used: {format_cost(daily_cost)} ({daily_percent:.1f}%)")
            self.console.print(f"Remaining: {format_cost(daily_remaining)}")

            # Progress bar
            with Progress(
                TextColumn("[progress.description]{task.description}"),
                BarColumn(complete_style=color, finished_style=color),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                progress.add_task("", completed=daily_percent, total=100)

        else:
            self.console.print("[dim]No daily limit set[/dim]")

        self.console.print()

        # Monthly budget
        if self.monthly_limit:
            monthly_percent = min((monthly_cost / self.monthly_limit) * 100, 100)
            monthly_remaining = max(self.monthly_limit - monthly_cost, 0)

            # Color based on usage
            if monthly_percent >= 90:
                color = "red"
            elif monthly_percent >= 80:
                color = "yellow"
            else:
                color = "green"

            self.console.print(f"[bold]Monthly Limit:[/bold] {format_cost(self.monthly_limit)}")
            self.console.print(f"Used: {format_cost(monthly_cost)} ({monthly_percent:.1f}%)")
            self.console.print(f"Remaining: {format_cost(monthly_remaining)}")

            # Progress bar
            with Progress(
                TextColumn("[progress.description]{task.description}"),
                BarColumn(complete_style=color, finished_style=color),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                progress.add_task("", completed=monthly_percent, total=100)

        else:
            self.console.print("[dim]No monthly limit set[/dim]")

    def show_full_dashboard(
        self,
        daily_cost: Optional[float] = None,
        monthly_cost: Optional[float] = None,
    ) -> None:
        """Display complete dashboard.

        Args:
            daily_cost: Optional current daily cost (from storage)
            monthly_cost: Optional current monthly cost (from storage)
        """
        self.console.clear()
        self.console.print("\n[bold blue]═══ AI Assistant Cost Dashboard ═══[/bold blue]\n")

        # Session summary
        self.show_session_summary()
        self.console.print()

        # Provider breakdown
        self.show_provider_breakdown()
        self.console.print()

        # Agent breakdown
        self.show_agent_breakdown()
        self.console.print()

        # Budget status
        if daily_cost is not None or monthly_cost is not None:
            session_stats = self.tracker.get_session_stats()
            daily = daily_cost or session_stats["total_cost"]
            monthly = monthly_cost or session_stats["total_cost"]
            self.show_budget_status(daily, monthly)

    def show_compact_stats(self) -> None:
        """Display compact inline stats (for command prompt)."""
        stats = self.tracker.get_session_stats()

        cost_str = format_cost(stats["total_cost"])
        tokens_str = f"{stats['total_tokens']:,}"

        self.console.print(
            f"[dim]Session: {cost_str} | {tokens_str} tokens | {stats['total_requests']} requests[/dim]"
        )

    def show_cost_comparison(self, provider_stats: Dict[str, Any]) -> None:
        """Show cost comparison across providers.

        Args:
            provider_stats: Provider statistics dictionary
        """
        if not provider_stats:
            self.console.print("[yellow]No data for comparison[/yellow]")
            return

        table = Table(title="Provider Cost Efficiency", box=box.ROUNDED)
        table.add_column("Provider", style="cyan")
        table.add_column("Total Cost", style="green", justify="right")
        table.add_column("Cost/Request", style="yellow", justify="right")
        table.add_column("Cost/1K Tokens", style="blue", justify="right")

        for provider, stats in provider_stats.items():
            cost_per_1k = (
                (stats["total_cost"] / stats["total_tokens"]) * 1000
                if stats["total_tokens"] > 0
                else 0
            )

            table.add_row(
                provider.capitalize(),
                format_cost(stats["total_cost"]),
                format_cost(stats["avg_cost_per_request"]),
                format_cost(cost_per_1k),
            )

        self.console.print(table)
