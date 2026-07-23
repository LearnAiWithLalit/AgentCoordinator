"""Help system for CLI commands."""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown

console = Console()


class HelpSystem:
    """Comprehensive help system."""

    def __init__(self):
        """Initialize help system."""
        self.command_help = {
            "/agents": {
                "description": "List all available agents",
                "usage": "/agents",
                "examples": ["/agents"],
                "notes": "Shows agent name, type, description, and status",
            },
            "/agent": {
                "description": "Switch to a specific agent",
                "usage": "/agent <name>",
                "examples": [
                    "/agent code",
                    "/agent chat",
                    "/agent browser",
                    "/agent memory",
                ],
                "notes": "Use /agents to see available agent names",
            },
            "/code": {
                "description": "Quick switch to Code Agent",
                "usage": "/code",
                "examples": ["/code"],
                "notes": "Shortcut for /agent code",
            },
            "/chat": {
                "description": "Quick switch to Chat Agent",
                "usage": "/chat",
                "examples": ["/chat"],
                "notes": "Shortcut for /agent chat",
            },
            "/browse": {
                "description": "Quick switch to Browser Agent",
                "usage": "/browse",
                "examples": ["/browse"],
                "notes": "Shortcut for /agent browser",
            },
            "/memory": {
                "description": "Quick switch to Memory Agent",
                "usage": "/memory",
                "examples": ["/memory"],
                "notes": "Shortcut for /agent memory",
            },
            "/auto": {
                "description": "Toggle automatic agent routing",
                "usage": "/auto [on|off]",
                "examples": [
                    "/auto",
                    "/auto on",
                    "/auto off",
                ],
                "notes": "Without arguments, toggles current state",
            },
            "/config": {
                "description": "Show or modify configuration",
                "usage": "/config [show|set|get] [key] [value]",
                "examples": [
                    "/config show",
                    "/config get mode",
                    "/config set mode performance",
                ],
                "notes": "Changes are saved to configuration file",
            },
            "/mode": {
                "description": "Switch operating mode",
                "usage": "/mode [mode_name]",
                "examples": [
                    "/mode",
                    "/mode balanced",
                    "/mode performance",
                    "/mode cost_optimized",
                    "/mode local_only",
                ],
                "notes": "Without arguments, shows current mode",
            },
            "/model": {
                "description": "Switch model",
                "usage": "/model <model_name>",
                "examples": [
                    "/model gpt-4",
                    "/model claude-3-opus",
                    "/model gemini-pro",
                ],
                "notes": "Available models depend on enabled providers",
            },
            "/provider": {
                "description": "Enable or disable a provider",
                "usage": "/provider <name> <enable|disable>",
                "examples": [
                    "/provider anthropic enable",
                    "/provider openai disable",
                ],
                "notes": "Use /status to see provider health",
            },
            "/cost": {
                "description": "Show current session cost",
                "usage": "/cost",
                "examples": ["/cost"],
                "notes": "Shows total cost, tokens, and request count",
            },
            "/budget": {
                "description": "Show budget status",
                "usage": "/budget",
                "examples": ["/budget"],
                "notes": "Shows daily and monthly budget usage",
            },
            "/usage": {
                "description": "Show detailed usage breakdown by provider",
                "usage": "/usage",
                "examples": ["/usage"],
                "notes": "Useful for understanding cost distribution",
            },
            "/limit": {
                "description": "Set daily cost limit",
                "usage": "/limit <amount>",
                "examples": [
                    "/limit 10",
                    "/limit 5.50",
                ],
                "notes": "Session will stop when limit is reached",
            },
            "/optimize": {
                "description": "Get cost optimization suggestions",
                "usage": "/optimize",
                "examples": ["/optimize"],
                "notes": "Based on your usage patterns",
            },
            "/history": {
                "description": "Show conversation history",
                "usage": "/history [n]",
                "examples": [
                    "/history",
                    "/history 10",
                    "/history 50",
                ],
                "notes": "Default shows last 20 messages",
            },
            "/search": {
                "description": "Search conversation history",
                "usage": "/search <query>",
                "examples": [
                    "/search error handling",
                    "/search database query",
                ],
                "notes": "Searches both user and assistant messages",
            },
            "/export": {
                "description": "Export conversation",
                "usage": "/export <format> [path]",
                "examples": [
                    "/export json",
                    "/export markdown conversation.md",
                ],
                "notes": "Supported formats: json, markdown, html",
            },
            "/clear": {
                "description": "Clear session (keeps history)",
                "usage": "/clear",
                "examples": ["/clear"],
                "notes": "Starts fresh context while preserving history",
            },
            "/status": {
                "description": "Show system status dashboard",
                "usage": "/status",
                "examples": ["/status"],
                "notes": "Shows providers, agents, budget, and session info",
            },
            "/help": {
                "description": "Show help information",
                "usage": "/help [command]",
                "examples": [
                    "/help",
                    "/help agent",
                    "/help cost",
                ],
                "notes": "Without arguments, shows general help",
            },
            "/version": {
                "description": "Show version information",
                "usage": "/version",
                "examples": ["/version"],
                "notes": "Shows version, build date, and dependencies",
            },
            "/exit": {
                "description": "Exit the session",
                "usage": "/exit",
                "examples": ["/exit"],
                "notes": "You can also use Ctrl-D",
            },
        }

    def show_general_help(self) -> None:
        """Display general help."""
        content = """
[bold cyan]AI Assistant - Command Reference[/bold cyan]

[bold]Agent Commands:[/bold]
  [cyan]/agents[/cyan]          List available agents
  [cyan]/agent <name>[/cyan]    Switch to specific agent
  [cyan]/code[/cyan]            Quick switch to Code Agent
  [cyan]/chat[/cyan]            Quick switch to Chat Agent
  [cyan]/browse[/cyan]          Quick switch to Browser Agent
  [cyan]/memory[/cyan]          Quick switch to Memory Agent
  [cyan]/auto[/cyan]            Toggle automatic routing

[bold]Configuration:[/bold]
  [cyan]/config[/cyan]          Show/modify configuration
  [cyan]/mode <mode>[/cyan]     Switch operating mode
  [cyan]/model <name>[/cyan]    Switch model
  [cyan]/provider[/cyan]        Toggle provider

[bold]Cost Management:[/bold]
  [cyan]/cost[/cyan]            Show session cost
  [cyan]/budget[/cyan]          Show budget status
  [cyan]/usage[/cyan]           Detailed usage breakdown
  [cyan]/limit <amount>[/cyan]  Set cost limit
  [cyan]/optimize[/cyan]        Get optimization suggestions

[bold]History:[/bold]
  [cyan]/history [n][/cyan]     Show conversation history
  [cyan]/search <query>[/cyan]  Search history
  [cyan]/export <format>[/cyan] Export conversation
  [cyan]/clear[/cyan]           Clear session

[bold]System:[/bold]
  [cyan]/status[/cyan]          System status dashboard
  [cyan]/help [command][/cyan]  Show help
  [cyan]/version[/cyan]         Version info
  [cyan]/exit[/cyan]            Exit session

[bold]Tips:[/bold]
  • Use [cyan]/help <command>[/cyan] for detailed help
  • Press [cyan]Ctrl-D[/cyan] to exit
  • Press [cyan]Ctrl-C[/cyan] to interrupt
  • Use [cyan]↑/↓[/cyan] arrow keys for history
  • Type normally to chat with current agent
        """

        console.print(Panel(
            content.strip(),
            title="[bold]Help[/bold]",
            border_style="yellow",
            padding=(1, 2),
        ))

    def show_command_help(self, command: str) -> None:
        """Display help for specific command.

        Args:
            command: Command name (with or without /)
        """
        # Normalize command name
        if not command.startswith("/"):
            command = f"/{command}"

        if command not in self.command_help:
            console.print(f"[red]No help available for: {command}[/red]")
            console.print("Use [cyan]/help[/cyan] to see all commands")
            return

        help_data = self.command_help[command]

        # Build help content
        content = f"[bold cyan]{command}[/bold cyan]\n\n"
        content += f"{help_data['description']}\n\n"
        content += f"[bold]Usage:[/bold]\n  {help_data['usage']}\n\n"

        if help_data.get("examples"):
            content += "[bold]Examples:[/bold]\n"
            for example in help_data["examples"]:
                content += f"  {example}\n"
            content += "\n"

        if help_data.get("notes"):
            content += f"[dim]{help_data['notes']}[/dim]"

        console.print(Panel(
            content.strip(),
            title=f"[bold]Help: {command}[/bold]",
            border_style="yellow",
            padding=(1, 2),
        ))

    def show_quick_start(self) -> None:
        """Display quick start guide."""
        content = """
[bold cyan]Quick Start Guide[/bold cyan]

[bold]1. Basic Usage[/bold]
   Just type your message and press Enter:
   [dim]> How do I create a Python class?[/dim]

[bold]2. Switch Agents[/bold]
   Use shortcuts to switch between agents:
   [dim]> /code        # For coding tasks
   > /chat        # For general chat
   > /browse      # For web browsing
   > /memory      # For knowledge management[/dim]

[bold]3. Track Costs[/bold]
   Monitor your spending:
   [dim]> /cost        # Current session cost
   > /budget      # Daily/monthly budget
   > /limit 10    # Set daily limit[/dim]

[bold]4. Configure[/bold]
   Customize your experience:
   [dim]> /mode performance    # Optimize for speed
   > /mode cost_optimized # Minimize costs
   > /auto on             # Enable smart routing[/dim]

[bold]5. Get Help[/bold]
   [dim]> /help           # Show all commands
   > /help agent     # Help for specific command
   > /status         # System status[/dim]

[bold]Common Workflows:[/bold]

[yellow]Coding Session:[/yellow]
  /code
  "Create a REST API with FastAPI"
  /diff
  /commit "Initial API implementation"

[yellow]Research:[/yellow]
  /browse
  "Research Python async best practices"
  /memory
  "Remember these async patterns"

[yellow]Cost Optimization:[/yellow]
  /usage
  /optimize
  /mode cost_optimized
        """

        console.print(Panel(
            content.strip(),
            title="[bold]Quick Start[/bold]",
            border_style="green",
            padding=(1, 2),
        ))

    def show_tips(self) -> None:
        """Display helpful tips."""
        tips = [
            "💡 Use /auto to enable smart agent routing based on your message",
            "💡 Press ↑/↓ to browse command history",
            "💡 Use /export markdown to save your conversation",
            "💡 Set a daily budget with /limit to avoid overspending",
            "💡 Check /status regularly to monitor provider health",
            "💡 Use /mode local_only to work offline with local models",
            "💡 The /search command helps find information from past conversations",
            "💡 Use /optimize to get personalized cost-saving suggestions",
        ]

        import random
        tip = random.choice(tips)
        console.print(f"[dim]{tip}[/dim]")
