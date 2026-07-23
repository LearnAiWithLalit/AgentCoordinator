"""Command system for slash commands."""

import asyncio
from typing import List, Optional, Dict, Any
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

from ..agents.coordinator import AgentCoordinator
from ..config.manager import ConfigManager
from ..tracking.manager import TokenTrackingManager
from .help import HelpSystem

console = Console()


class CommandHandler:
    """Handler for slash commands."""

    def __init__(
        self,
        coordinator: AgentCoordinator,
        tracking_manager: TokenTrackingManager,
        config: ConfigManager,
    ):
        """Initialize command handler.

        Args:
            coordinator: Agent coordinator
            tracking_manager: Token tracking manager
            config: Configuration manager
        """
        self.coordinator = coordinator
        self.tracking_manager = tracking_manager
        self.config = config
        self.help_system = HelpSystem()

        # Command registry
        self.commands = {
            # Agent commands
            "/agents": self.cmd_list_agents,
            "/agent": self.cmd_switch_agent,
            "/code": lambda args: self.cmd_switch_agent(["code"]),
            "/chat": lambda args: self.cmd_switch_agent(["chat"]),
            "/browse": lambda args: self.cmd_switch_agent(["browser"]),
            "/memory": lambda args: self.cmd_switch_agent(["memory"]),
            "/auto": self.cmd_auto_routing,

            # Configuration commands
            "/config": self.cmd_config,
            "/mode": self.cmd_mode,
            "/model": self.cmd_model,
            "/provider": self.cmd_provider,

            # Cost commands
            "/cost": self.cmd_cost,
            "/budget": self.cmd_budget,
            "/usage": self.cmd_usage,
            "/limit": self.cmd_limit,
            "/optimize": self.cmd_optimize,

            # History commands
            "/history": self.cmd_history,
            "/search": self.cmd_search,
            "/export": self.cmd_export,
            "/clear": self.cmd_clear,

            # File commands (Code Agent)
            "/edit": self.cmd_edit,
            "/read": self.cmd_read,
            "/diff": self.cmd_diff,
            "/commit": self.cmd_commit,

            # Browser commands (Browser Agent)
            "/open": self.cmd_open,
            "/screenshot": self.cmd_screenshot,
            "/console": self.cmd_console_logs,
            "/reload": self.cmd_reload,

            # Memory commands (Memory Agent)
            "/remember": self.cmd_remember,
            "/recall": self.cmd_recall,
            "/memories": self.cmd_memories,
            "/forget": self.cmd_forget,

            # System commands
            "/help": self.cmd_help,
            "/status": self.cmd_status,
            "/version": self.cmd_version,
        }

    async def handle_command(self, command: str, args: List[str]) -> None:
        """Handle a command.

        Args:
            command: Command name
            args: Command arguments
        """
        handler = self.commands.get(command)

        if handler:
            try:
                await handler(args)
            except Exception as e:
                console.print(f"[red]✗ Command error: {e}[/red]")
        else:
            console.print(f"[red]✗ Unknown command: {command}[/red]")
            console.print("Use [cyan]/help[/cyan] to see available commands")

    # ==================== Agent Commands ====================

    async def cmd_list_agents(self, args: List[str]) -> None:
        """List available agents."""
        agents = self.coordinator.list_agents()

        table = Table(title="Available Agents", show_header=True, header_style="bold cyan")
        table.add_column("Name", style="cyan", width=12)
        table.add_column("Description", style="white")
        table.add_column("Status", style="green", width=12)

        for agent in agents:
            status = "✓ Ready" if agent.get("healthy", True) else "⚠ Not Ready"
            table.add_row(
                agent["name"],
                agent.get("description", ""),
                status,
            )

        console.print(table)

    async def cmd_switch_agent(self, args: List[str]) -> None:
        """Switch to specific agent."""
        if not args:
            console.print("[red]Usage: /agent <name>[/red]")
            return

        agent_name = args[0]
        result = await self.coordinator.switch_agent(agent_name)

        if result.get("success"):
            console.print(f"[green]✓ Switched to {agent_name} agent[/green]")
        else:
            console.print(f"[red]✗ Failed: {result.get('error')}[/red]")

    async def cmd_auto_routing(self, args: List[str]) -> None:
        """Toggle automatic agent routing."""
        if args and args[0].lower() in ("on", "enable", "true"):
            self.coordinator.enable_auto_routing()
            console.print("[green]✓ Auto-routing enabled[/green]")
        elif args and args[0].lower() in ("off", "disable", "false"):
            self.coordinator.disable_auto_routing()
            console.print("[yellow]Auto-routing disabled[/yellow]")
        else:
            # Toggle
            if self.coordinator.agent_manager.is_auto_routing_enabled():
                self.coordinator.disable_auto_routing()
                console.print("[yellow]Auto-routing disabled[/yellow]")
            else:
                self.coordinator.enable_auto_routing()
                console.print("[green]✓ Auto-routing enabled[/green]")

    # ==================== Configuration Commands ====================

    async def cmd_config(self, args: List[str]) -> None:
        """Show or modify configuration."""
        if not args:
            action = "show"
        else:
            action = args[0]

        if action == "show":
            from .config_cli import display_config
            display_config()
        elif action == "set" and len(args) >= 3:
            key = args[1]
            value = args[2]
            self.config.set(key, value)
            console.print(f"[green]✓ Set {key} = {value}[/green]")
        elif action == "get" and len(args) >= 2:
            key = args[1]
            value = self.config.get(key)
            console.print(f"[cyan]{key}:[/cyan] {value}")
        else:
            console.print("[red]Usage: /config [show|set|get] [key] [value][/red]")

    async def cmd_mode(self, args: List[str]) -> None:
        """Switch operating mode."""
        if not args:
            current = self.config.get("mode", "balanced")
            console.print(f"[cyan]Current mode:[/cyan] {current}")
            console.print("\n[bold]Available modes:[/bold]")
            console.print("  • balanced")
            console.print("  • performance")
            console.print("  • cost_optimized")
            console.print("  • local_only")
            return

        mode = args[0]
        self.config.set("mode", mode)
        console.print(f"[green]✓ Switched to {mode} mode[/green]")

    async def cmd_model(self, args: List[str]) -> None:
        """Switch model."""
        if not args:
            console.print("[red]Usage: /model <model_name>[/red]")
            return

        model = args[0]
        self.config.set("model", model)
        console.print(f"[green]✓ Switched to {model} model[/green]")

    async def cmd_provider(self, args: List[str]) -> None:
        """Toggle provider."""
        if len(args) < 2:
            console.print("[red]Usage: /provider <name> <enable|disable>[/red]")
            return

        provider = args[0]
        action = args[1].lower()

        if action in ("enable", "on"):
            self.config.set(f"providers.{provider}.enabled", True)
            console.print(f"[green]✓ Enabled {provider} provider[/green]")
        elif action in ("disable", "off"):
            self.config.set(f"providers.{provider}.enabled", False)
            console.print(f"[yellow]Disabled {provider} provider[/yellow]")

    # ==================== Cost Commands ====================

    async def cmd_cost(self, args: List[str]) -> None:
        """Show current session cost."""
        stats = self.tracking_manager.get_session_stats()

        console.print("\n[bold]Session Cost[/bold]\n")
        console.print(f"[cyan]Total:[/cyan] ${stats.get('total_cost', 0):.4f}")
        console.print(f"[cyan]Input tokens:[/cyan] {stats.get('total_input_tokens', 0):,}")
        console.print(f"[cyan]Output tokens:[/cyan] {stats.get('total_output_tokens', 0):,}")
        console.print(f"[cyan]Requests:[/cyan] {stats.get('request_count', 0)}")

    async def cmd_budget(self, args: List[str]) -> None:
        """Show budget status."""
        daily_stats = self.tracking_manager.get_daily_stats()
        monthly_stats = self.tracking_manager.get_monthly_stats()

        daily_limit = self.config.get("budget.daily_limit", 10.0)
        monthly_limit = self.config.get("budget.monthly_limit", 100.0)

        table = Table(title="Budget Status", show_header=True)
        table.add_column("Period", style="cyan")
        table.add_column("Used", style="yellow")
        table.add_column("Limit", style="green")
        table.add_column("Remaining", style="blue")

        daily_used = daily_stats.get("total_cost", 0)
        daily_remaining = daily_limit - daily_used
        table.add_row(
            "Daily",
            f"${daily_used:.2f}",
            f"${daily_limit:.2f}",
            f"${daily_remaining:.2f}",
        )

        monthly_used = monthly_stats.get("total_cost", 0)
        monthly_remaining = monthly_limit - monthly_used
        table.add_row(
            "Monthly",
            f"${monthly_used:.2f}",
            f"${monthly_limit:.2f}",
            f"${monthly_remaining:.2f}",
        )

        console.print(table)

    async def cmd_usage(self, args: List[str]) -> None:
        """Show detailed usage breakdown."""
        provider_stats = self.tracking_manager.get_provider_breakdown()

        table = Table(title="Provider Usage", show_header=True)
        table.add_column("Provider", style="cyan")
        table.add_column("Requests", style="yellow")
        table.add_column("Tokens", style="blue")
        table.add_column("Cost", style="green")

        for provider, stats in provider_stats.items():
            table.add_row(
                provider,
                str(stats.get("requests", 0)),
                f"{stats.get('total_tokens', 0):,}",
                f"${stats.get('cost', 0):.4f}",
            )

        console.print(table)

    async def cmd_limit(self, args: List[str]) -> None:
        """Set cost limit."""
        if not args:
            console.print("[red]Usage: /limit <amount>[/red]")
            return

        amount = float(args[0])
        self.config.set("budget.daily_limit", amount)
        console.print(f"[green]✓ Set daily limit to ${amount:.2f}[/green]")

    async def cmd_optimize(self, args: List[str]) -> None:
        """Show optimization suggestions."""
        suggestions = self.tracking_manager.get_optimization_suggestions()

        console.print("\n[bold]Cost Optimization Suggestions[/bold]\n")
        for i, suggestion in enumerate(suggestions, 1):
            console.print(f"{i}. {suggestion}")

    # ==================== History Commands ====================

    async def cmd_history(self, args: List[str]) -> None:
        """Show conversation history."""
        limit = int(args[0]) if args else 20
        history = await self.coordinator.get_conversation_history(limit=limit)

        if not history:
            console.print("[yellow]No conversation history[/yellow]")
            return

        console.print(f"\n[bold]Last {len(history)} messages[/bold]\n")

        for msg in history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:150]

            if role == "user":
                console.print(f"[blue]You:[/blue] {content}")
            else:
                agent = msg.get("agent", "assistant")
                console.print(f"[green]{agent.title()}:[/green] {content}")
            console.print()

    async def cmd_search(self, args: List[str]) -> None:
        """Search conversation history."""
        if not args:
            console.print("[red]Usage: /search <query>[/red]")
            return

        query = " ".join(args)
        results = await self.coordinator.search_history(query)

        if not results:
            console.print(f"[yellow]No results found for '{query}'[/yellow]")
            return

        console.print(f"\n[bold]Search results for '{query}'[/bold]\n")
        for result in results:
            console.print(Panel(
                result.get("content", ""),
                title=f"{result.get('role', 'unknown')} - {result.get('timestamp', '')}",
            ))

    async def cmd_export(self, args: List[str]) -> None:
        """Export conversation."""
        if not args:
            console.print("[red]Usage: /export <format> [path][/red]")
            return

        format = args[0]
        path = args[1] if len(args) > 1 else f"conversation.{format}"

        await self.coordinator.export_conversation(format, path)
        console.print(f"[green]✓ Exported to {path}[/green]")

    async def cmd_clear(self, args: List[str]) -> None:
        """Clear session (keep history)."""
        await self.coordinator.clear_session()
        console.print("[green]✓ Session cleared[/green]")

    # ==================== File Commands ====================

    async def cmd_edit(self, args: List[str]) -> None:
        """Open file for editing (Code Agent)."""
        if not args:
            console.print("[red]Usage: /edit <file>[/red]")
            return

        # Delegate to code agent
        await self.coordinator.send_message(f"Edit file: {args[0]}")

    async def cmd_read(self, args: List[str]) -> None:
        """Display file (Code Agent)."""
        if not args:
            console.print("[red]Usage: /read <file>[/red]")
            return

        await self.coordinator.send_message(f"Show file: {args[0]}")

    async def cmd_diff(self, args: List[str]) -> None:
        """Show changes (Code Agent)."""
        await self.coordinator.send_message("Show diff of changes")

    async def cmd_commit(self, args: List[str]) -> None:
        """Git commit (Code Agent)."""
        if not args:
            console.print("[red]Usage: /commit <message>[/red]")
            return

        message = " ".join(args)
        await self.coordinator.send_message(f"Commit changes with message: {message}")

    # ==================== Browser Commands ====================

    async def cmd_open(self, args: List[str]) -> None:
        """Open URL (Browser Agent)."""
        if not args:
            console.print("[red]Usage: /open <url>[/red]")
            return

        await self.coordinator.send_message(f"Open URL: {args[0]}")

    async def cmd_screenshot(self, args: List[str]) -> None:
        """Take screenshot (Browser Agent)."""
        selector = args[0] if args else None
        msg = f"Take screenshot of {selector}" if selector else "Take screenshot"
        await self.coordinator.send_message(msg)

    async def cmd_console_logs(self, args: List[str]) -> None:
        """Show console logs (Browser Agent)."""
        await self.coordinator.send_message("Show browser console logs")

    async def cmd_reload(self, args: List[str]) -> None:
        """Reload page (Browser Agent)."""
        await self.coordinator.send_message("Reload the page")

    # ==================== Memory Commands ====================

    async def cmd_remember(self, args: List[str]) -> None:
        """Store memory (Memory Agent)."""
        if not args:
            console.print("[red]Usage: /remember <text>[/red]")
            return

        text = " ".join(args)
        await self.coordinator.send_message(f"Remember: {text}")

    async def cmd_recall(self, args: List[str]) -> None:
        """Search memory (Memory Agent)."""
        if not args:
            console.print("[red]Usage: /recall <query>[/red]")
            return

        query = " ".join(args)
        await self.coordinator.send_message(f"Recall: {query}")

    async def cmd_memories(self, args: List[str]) -> None:
        """List memories (Memory Agent)."""
        await self.coordinator.send_message("List all memories")

    async def cmd_forget(self, args: List[str]) -> None:
        """Delete memory (Memory Agent)."""
        if not args:
            console.print("[red]Usage: /forget <id>[/red]")
            return

        await self.coordinator.send_message(f"Forget memory: {args[0]}")

    # ==================== System Commands ====================

    async def cmd_help(self, args: List[str]) -> None:
        """Show help."""
        if args:
            self.help_system.show_command_help(args[0])
        else:
            self.help_system.show_general_help()

    async def cmd_status(self, args: List[str]) -> None:
        """Show system status."""
        from .status_dashboard import show_status_dashboard
        show_status_dashboard(watch=False)

    async def cmd_version(self, args: List[str]) -> None:
        """Show version info."""
        from .startup import show_version
        show_version()
