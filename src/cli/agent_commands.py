"""CLI commands for agent system."""

import asyncio
from typing import Optional

from rich.console import Console
from rich.table import Table

from ..agents.coordinator import AgentCoordinator

console = Console()


class AgentCommands:
    """CLI commands for agent interaction."""

    def __init__(self, coordinator: AgentCoordinator):
        """Initialize agent commands.

        Args:
            coordinator: Agent coordinator instance
        """
        self.coordinator = coordinator

    async def list_agents(self) -> None:
        """Display list of available agents."""
        agents = self.coordinator.list_agents()

        table = Table(title="Available Agents")
        table.add_column("Name", style="cyan")
        table.add_column("Description", style="white")
        table.add_column("Status", style="green")

        for agent in agents:
            status = "✓ Ready" if agent["healthy"] else "⚠ Not Ready"
            table.add_row(
                agent["name"],
                agent["description"],
                status,
            )

        console.print(table)

    async def switch_agent(self, agent_name: str) -> None:
        """Switch to a specific agent.

        Args:
            agent_name: Target agent name
        """
        result = await self.coordinator.switch_agent(agent_name)

        if result.get("success"):
            console.print(f"[green]✓ Switched to {agent_name} agent[/green]")
        else:
            console.print(f"[red]✗ Failed to switch: {result.get('error')}[/red]")
            if "available_agents" in result:
                console.print("\nAvailable agents:")
                for agent in result["available_agents"]:
                    console.print(f"  - {agent['name']}")

    async def show_history(self, limit: Optional[int] = 20) -> None:
        """Display conversation history.

        Args:
            limit: Maximum number of messages to show
        """
        history = await self.coordinator.get_conversation_history(limit=limit)

        if not history:
            console.print("[yellow]No conversation history[/yellow]")
            return

        console.print(f"\n[bold]Conversation History (last {len(history)} messages)[/bold]\n")

        for msg in history:
            role = msg["role"]
            agent = msg.get("agent", "unknown")
            content = msg["content"][:100]  # Truncate long messages

            if role == "user":
                console.print(f"[blue]User:[/blue] {content}")
            elif role == "assistant":
                console.print(f"[green]{agent.title()}:[/green] {content}")
            else:
                console.print(f"[dim]{role}:[/dim] {content}")

    async def show_context(self) -> None:
        """Display current context state."""
        session_info = await self.coordinator.get_session_info()

        if "error" in session_info:
            console.print(f"[yellow]{session_info['error']}[/yellow]")
            return

        table = Table(title="Session Context")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="white")

        table.add_row("Session ID", session_info.get("session_id", "N/A"))
        table.add_row("Current Agent", session_info.get("current_agent", "N/A"))
        table.add_row("Messages", str(session_info.get("message_count", 0)))
        table.add_row("Agent Switches", str(session_info.get("agent_switches", 0)))
        table.add_row("Created", session_info.get("created_at", "N/A"))
        table.add_row("Updated", session_info.get("updated_at", "N/A"))

        console.print(table)

    async def toggle_auto_routing(self, enable: Optional[bool] = None) -> None:
        """Toggle automatic agent routing.

        Args:
            enable: Optional explicit enable/disable
        """
        if enable is None:
            # Toggle current state
            if self.coordinator.agent_manager.is_auto_routing_enabled():
                self.coordinator.disable_auto_routing()
                console.print("[yellow]Auto-routing disabled[/yellow]")
            else:
                self.coordinator.enable_auto_routing()
                console.print("[green]Auto-routing enabled[/green]")
        elif enable:
            self.coordinator.enable_auto_routing()
            console.print("[green]Auto-routing enabled[/green]")
        else:
            self.coordinator.disable_auto_routing()
            console.print("[yellow]Auto-routing disabled[/yellow]")

    async def show_stats(self) -> None:
        """Display system statistics."""
        stats = self.coordinator.get_stats()

        console.print("\n[bold]System Statistics[/bold]\n")

        # Agent stats
        console.print(f"[cyan]Agents:[/cyan] {stats['agent_count']}")
        console.print(f"[cyan]Auto-routing:[/cyan] {stats['auto_routing']}")
        console.print(f"[cyan]Current session:[/cyan] {stats['current_session'] or 'None'}")

        # Provider stats
        provider_stats = stats.get("provider_stats", {})
        console.print(f"\n[cyan]Total cost:[/cyan] ${provider_stats.get('total_cost', 0):.4f}")

        if provider_stats.get("providers"):
            console.print("\n[bold]Provider Details:[/bold]")
            for provider in provider_stats["providers"]:
                console.print(f"  - {provider['name']}: {provider['requests_made']} requests")


async def handle_agent_command(
    coordinator: AgentCoordinator,
    command: str,
    args: Optional[list[str]] = None,
) -> None:
    """Handle agent CLI commands.

    Args:
        coordinator: Agent coordinator
        command: Command name
        args: Optional command arguments
    """
    commands = AgentCommands(coordinator)
    args = args or []

    if command == "/agents":
        await commands.list_agents()

    elif command == "/agent":
        if not args:
            console.print("[red]Usage: /agent <agent_name>[/red]")
            return
        await commands.switch_agent(args[0])

    elif command in ["/code", "/chat", "/browse", "/browser", "/memory"]:
        agent_map = {
            "/code": "code",
            "/chat": "chat",
            "/browse": "browser",
            "/browser": "browser",
            "/memory": "memory",
        }
        await commands.switch_agent(agent_map[command])

    elif command == "/history":
        limit = int(args[0]) if args else 20
        await commands.show_history(limit)

    elif command == "/context":
        await commands.show_context()

    elif command == "/auto":
        enable = None
        if args:
            enable = args[0].lower() in ("on", "true", "yes", "1")
        await commands.toggle_auto_routing(enable)

    elif command == "/stats":
        await commands.show_stats()

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        console.print("\n[bold]Available commands:[/bold]")
        console.print("  /agents        - List available agents")
        console.print("  /agent <name>  - Switch to specific agent")
        console.print("  /code          - Switch to code agent")
        console.print("  /chat          - Switch to chat agent")
        console.print("  /browse        - Switch to browser agent")
        console.print("  /memory        - Switch to memory agent")
        console.print("  /history [n]   - Show conversation history")
        console.print("  /context       - Show current context")
        console.print("  /auto [on|off] - Toggle automatic routing")
        console.print("  /stats         - Show system statistics")
