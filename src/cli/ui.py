"""Rich UI components for terminal output."""

from typing import Optional, Dict, Any
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.live import Live
from rich.layout import Layout

console = Console()


class StatusBar:
    """Status bar display."""

    def __init__(self, coordinator, tracking_manager, config=None):
        """Initialize status bar.

        Args:
            coordinator: Agent coordinator
            tracking_manager: Token tracking manager
            config: Configuration manager (optional)
        """
        self.coordinator = coordinator
        self.tracking_manager = tracking_manager
        self.config = config

    def display(self) -> None:
        """Display status bar."""
        # Get current state
        current_agent = getattr(self.coordinator, 'current_agent', 'chat')
        mode = self.config.get('mode', 'balanced') if self.config else 'balanced'

        # Get cost info
        stats = self.tracking_manager.get_session_stats()
        cost = stats.get('total_cost', 0)
        limit = self.config.get('budget.daily_limit', 10.0) if self.config else 10.0

        # Build status line
        status_parts = [
            f"🤖 [cyan]{current_agent.title()} Agent[/cyan]",
            f"🔄 [yellow]{mode.title()} Mode[/yellow]",
            f"💰 [green]${cost:.2f}/${limit:.0f}[/green]",
            "✓ [green]Online[/green]",
        ]

        status_line = " │ ".join(status_parts)

        console.print(Panel(
            status_line,
            style="bold",
            border_style="blue",
            padding=(0, 1),
        ))


class MessageFormatter:
    """Format and display messages."""

    def display_user_message(self, content: str) -> None:
        """Display user message.

        Args:
            content: Message content
        """
        console.print(f"\n[bold blue]You:[/bold blue] {content}\n")

    def display_assistant_message(self, content: str, agent: str = "assistant") -> None:
        """Display assistant message.

        Args:
            content: Message content
            agent: Agent name
        """
        # Try to render as markdown
        try:
            md = Markdown(content)
            console.print(Panel(
                md,
                title=f"[cyan]{agent.title()} Agent[/cyan]",
                border_style="cyan",
                padding=(1, 2),
            ))
        except Exception:
            # Fallback to plain text
            console.print(f"\n[cyan]{agent.title()}:[/cyan] {content}\n")

    def display_system_message(self, content: str) -> None:
        """Display system message.

        Args:
            content: Message content
        """
        console.print(f"[dim italic]{content}[/dim italic]")

    def display_error_message(self, content: str, suggestions: Optional[list] = None) -> None:
        """Display error message with suggestions.

        Args:
            content: Error message
            suggestions: Optional list of suggestions
        """
        error_text = f"[red]❌ Error: {content}[/red]"

        if suggestions:
            error_text += "\n\n[yellow]💡 Suggestions:[/yellow]"
            for suggestion in suggestions:
                error_text += f"\n  • {suggestion}"

        console.print(Panel(
            error_text,
            border_style="red",
            padding=(1, 2),
        ))

    def display_code_block(self, code: str, language: str = "python") -> None:
        """Display syntax-highlighted code block.

        Args:
            code: Code content
            language: Programming language
        """
        syntax = Syntax(code, language, theme="monokai", line_numbers=True)
        console.print(Panel(syntax, border_style="green"))


class ProgressTracker:
    """Progress indicators for operations."""

    def spinner(self, text: str = "Processing..."):
        """Create a spinner context manager.

        Args:
            text: Spinner text

        Returns:
            Progress context manager
        """
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ).task(description=text)

    def progress_bar(self, total: int, description: str = "Processing"):
        """Create a progress bar.

        Args:
            total: Total steps
            description: Progress description

        Returns:
            Progress context manager
        """
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
        )

    def show_streaming_indicator(self) -> None:
        """Show streaming response indicator."""
        console.print("[dim]Streaming response...[/dim]", end="")


class TableBuilder:
    """Builder for rich tables."""

    @staticmethod
    def create_agents_table(agents: list) -> Table:
        """Create agents table.

        Args:
            agents: List of agent info

        Returns:
            Rich table
        """
        table = Table(title="Available Agents", show_header=True, header_style="bold cyan")
        table.add_column("Name", style="cyan", width=12)
        table.add_column("Type", style="yellow", width=10)
        table.add_column("Description", style="white")
        table.add_column("Status", style="green", width=12)

        for agent in agents:
            status = "✓ Ready" if agent.get("healthy", True) else "⚠ Not Ready"
            table.add_row(
                agent.get("name", "unknown"),
                agent.get("type", "generic"),
                agent.get("description", ""),
                status,
            )

        return table

    @staticmethod
    def create_providers_table(providers: Dict[str, Any]) -> Table:
        """Create providers table.

        Args:
            providers: Provider status info

        Returns:
            Rich table
        """
        table = Table(title="Provider Status", show_header=True, header_style="bold cyan")
        table.add_column("Provider", style="cyan", width=12)
        table.add_column("Status", style="green", width=12)
        table.add_column("Health", style="yellow", width=10)
        table.add_column("Last Used", style="white")

        for name, info in providers.items():
            status = "✓ Online" if info.get("enabled") else "○ Offline"
            health = f"{info.get('health_score', 0):.0%}"
            last_used = info.get("last_used", "Never")

            table.add_row(name, status, health, last_used)

        return table

    @staticmethod
    def create_cost_table(stats: Dict[str, Any]) -> Table:
        """Create cost breakdown table.

        Args:
            stats: Cost statistics

        Returns:
            Rich table
        """
        table = Table(title="Cost Breakdown", show_header=True, header_style="bold cyan")
        table.add_column("Provider", style="cyan")
        table.add_column("Requests", style="yellow", justify="right")
        table.add_column("Input Tokens", style="blue", justify="right")
        table.add_column("Output Tokens", style="blue", justify="right")
        table.add_column("Cost", style="green", justify="right")

        for provider, data in stats.items():
            table.add_row(
                provider,
                str(data.get("requests", 0)),
                f"{data.get('input_tokens', 0):,}",
                f"{data.get('output_tokens', 0):,}",
                f"${data.get('cost', 0):.4f}",
            )

        return table


class PanelBuilder:
    """Builder for rich panels."""

    @staticmethod
    def welcome_panel() -> Panel:
        """Create welcome panel.

        Returns:
            Rich panel
        """
        content = """
[bold cyan]╔══════════════════════════════════════════════════════╗
║         AI Assistant v1.0.0                          ║
║  Multi-Provider AI Coding Assistant                  ║
╚══════════════════════════════════════════════════════╝[/bold cyan]

[bold]Quick Start:[/bold]
  • Type your message to chat
  • Use [cyan]/help[/cyan] for commands
  • Use [cyan]/agents[/cyan] to see available agents
  • Use [cyan]/cost[/cyan] to track spending

Ready! Type a message or [cyan]/help[/cyan] to begin.
        """
        return Panel(content.strip(), border_style="blue", padding=(1, 2))

    @staticmethod
    def help_panel(command: Optional[str] = None) -> Panel:
        """Create help panel.

        Args:
            command: Specific command to show help for

        Returns:
            Rich panel
        """
        if command:
            # Command-specific help
            content = f"[bold]Help: {command}[/bold]\n\n"
            content += "Command description goes here..."
        else:
            # General help
            content = """
[bold]Available Commands:[/bold]

[cyan]Agent Commands:[/cyan]
  /agents          List available agents
  /agent <name>    Switch to specific agent
  /code            Switch to Code Agent
  /chat            Switch to Chat Agent
  /browse          Switch to Browser Agent
  /memory          Switch to Memory Agent

[cyan]Configuration:[/cyan]
  /config          Show/modify configuration
  /mode <mode>     Switch operating mode
  /model <name>    Switch model
  /provider        Toggle provider

[cyan]Cost Management:[/cyan]
  /cost            Show session cost
  /budget          Show budget status
  /usage           Detailed usage breakdown
  /limit <amount>  Set cost limit

[cyan]System:[/cyan]
  /help [command]  Show this help
  /status          System status
  /version         Version info
  /exit            Exit session

Type [cyan]/help <command>[/cyan] for detailed help on a specific command.
            """

        return Panel(content.strip(), title="Help", border_style="yellow", padding=(1, 2))

    @staticmethod
    def error_panel(error: str, suggestions: Optional[list] = None) -> Panel:
        """Create error panel.

        Args:
            error: Error message
            suggestions: Optional suggestions

        Returns:
            Rich panel
        """
        content = f"[red]❌ {error}[/red]"

        if suggestions:
            content += "\n\n[yellow]💡 Suggestions:[/yellow]"
            for suggestion in suggestions:
                content += f"\n  • {suggestion}"

        return Panel(content, title="Error", border_style="red", padding=(1, 2))


class LiveDisplay:
    """Live updating display."""

    def __init__(self):
        """Initialize live display."""
        self.live = None

    def start(self, initial_content: str = "") -> None:
        """Start live display.

        Args:
            initial_content: Initial content to display
        """
        self.live = Live(initial_content, console=console, refresh_per_second=10)
        self.live.start()

    def update(self, content: str) -> None:
        """Update display content.

        Args:
            content: New content
        """
        if self.live:
            self.live.update(content)

    def stop(self) -> None:
        """Stop live display."""
        if self.live:
            self.live.stop()
