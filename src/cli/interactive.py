"""Interactive REPL session with rich features."""

import asyncio
from typing import Optional, Dict, Any
from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.key_binding import KeyBindings
from rich.console import Console
from rich.markdown import Markdown
from rich.live import Live
from rich.panel import Panel
from rich.syntax import Syntax

from ..agents.coordinator import AgentCoordinator
from ..config.manager import ConfigManager
from ..tracking.manager import TokenTrackingManager
from .commands import CommandHandler
from .ui import StatusBar, MessageFormatter, ProgressTracker
from .error_handler import handle_cli_error
from .provider_helpers import build_provider_router

console = Console()


class InteractiveSession:
    """Interactive REPL-style session."""

    def __init__(
        self,
        config: ConfigManager,
        initial_agent: Optional[str] = None,
        initial_model: Optional[str] = None,
        stream_responses: bool = True,
        verbose: bool = False,
    ):
        """Initialize interactive session.

        Args:
            config: Configuration manager
            initial_agent: Initial agent to use
            initial_model: Initial model to use
            stream_responses: Enable streaming responses
            verbose: Enable verbose output
        """
        self.config = config
        self.stream_responses = stream_responses
        self.verbose = verbose

        # Initialize components
        # build_provider_router ensures config.settings is loaded
        provider_router = build_provider_router(config)
        self.coordinator = AgentCoordinator(config.settings, provider_router)  # type: ignore[arg-type]
        self.tracking_manager = TokenTrackingManager(config)
        self.command_handler = CommandHandler(self.coordinator, self.tracking_manager, config)

        # UI components
        self.status_bar = StatusBar(self.coordinator, self.tracking_manager, config)
        self.message_formatter = MessageFormatter()
        self.progress_tracker = ProgressTracker()

        # Session state
        self.running = True
        self.current_agent = initial_agent or "chat"
        self.current_model = initial_model

        # Setup prompt
        history_file = Path.home() / ".ai-assistant" / "history.txt"
        history_file.parent.mkdir(parents=True, exist_ok=True)

        self.prompt_session = PromptSession(
            history=FileHistory(str(history_file)),
            auto_suggest=AutoSuggestFromHistory(),
            completer=self._create_completer(),
            key_bindings=self._create_key_bindings(),
            multiline=False,
            enable_history_search=True,
        )

    def _create_completer(self) -> WordCompleter:
        """Create command completer."""
        commands = [
            "/agents", "/agent", "/code", "/chat", "/browse", "/memory", "/auto",
            "/config", "/mode", "/model", "/provider",
            "/cost", "/budget", "/usage", "/limit", "/optimize",
            "/history", "/search", "/export", "/clear",
            "/edit", "/read", "/diff", "/commit",
            "/open", "/screenshot", "/console", "/reload",
            "/remember", "/recall", "/memories", "/forget",
            "/help", "/status", "/version", "/exit",
        ]
        return WordCompleter(commands, ignore_case=True)

    def _create_key_bindings(self) -> KeyBindings:
        """Create custom key bindings."""
        kb = KeyBindings()

        @kb.add("c-d")
        def _(event):
            """Exit on Ctrl-D."""
            event.app.exit()

        @kb.add("c-c")
        def _(event):
            """Interrupt current operation."""
            raise KeyboardInterrupt()

        return kb

    async def run(self) -> None:
        """Run the interactive session."""
        # Show welcome
        self._show_welcome()

        # Switch to initial agent if specified
        if self.current_agent:
            await self.command_handler.handle_command(f"/agent {self.current_agent}", [])

        # Main loop
        while self.running:
            try:
                # Show status bar
                self.status_bar.display()

                # Get user input
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None, self.prompt_session.prompt, "\n> "
                )

                if not user_input.strip():
                    continue

                # Handle input
                await self._handle_input(user_input)

            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted. Press Ctrl-D to exit.[/yellow]")
                continue
            except EOFError:
                break
            except Exception as e:
                handle_cli_error(e, self.verbose)

        # Cleanup
        console.print("\n[cyan]Goodbye! 👋[/cyan]")

    async def _handle_input(self, user_input: str) -> None:
        """Handle user input.

        Args:
            user_input: User's input text
        """
        # Check if it's a command
        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            command = parts[0]
            args = parts[1].split() if len(parts) > 1 else []

            # Handle exit command
            if command == "/exit":
                self.running = False
                return

            # Handle other commands
            await self.command_handler.handle_command(command, args)
        else:
            # Send to agent
            await self._send_to_agent(user_input)

    async def _send_to_agent(self, message: str) -> None:
        """Send message to current agent.

        Args:
            message: Message to send
        """
        try:
            if self.stream_responses:
                # Streaming response
                with Live(console=console, refresh_per_second=10) as live:
                    response_text = ""

                    async for chunk in self.coordinator.stream_message(message):
                        if chunk.get("type") == "content":
                            response_text += chunk.get("content", "")
                            live.update(
                                Panel(
                                    Markdown(response_text),
                                    title=f"[cyan]{self.current_agent.title()} Agent[/cyan]",
                                    border_style="cyan",
                                )
                            )

                # Show final response
                console.print()
                self.message_formatter.display_assistant_message(
                    response_text, self.current_agent
                )

            else:
                # Non-streaming response
                with self.progress_tracker.spinner("Thinking..."):
                    response = await self.coordinator.send_message(message)

                self.message_formatter.display_assistant_message(
                    response["content"], self.current_agent
                )

            # Show cost update
            self._show_cost_update()

        except Exception as e:
            handle_cli_error(e, self.verbose)

    def _show_welcome(self) -> None:
        """Display welcome message."""
        welcome_text = """
[bold cyan]AI Assistant v1.0.0[/bold cyan]
Multi-Provider AI Coding Assistant

[bold]Quick Start:[/bold]
  • Type your message to chat
  • Use [cyan]/help[/cyan] for commands
  • Use [cyan]/agents[/cyan] to see available agents
  • Use [cyan]/cost[/cyan] to track spending

Ready! Type a message or [cyan]/help[/cyan] to begin.
        """
        console.print(Panel(welcome_text.strip(), border_style="blue"))

    def _show_cost_update(self) -> None:
        """Show inline cost update."""
        stats = self.tracking_manager.get_session_stats()
        cost = stats.get("total_cost", 0)
        limit = self.config.get("budget.daily_limit", 10.0)

        if cost > 0:
            percentage = (cost / limit) * 100
            color = "green" if percentage < 50 else "yellow" if percentage < 80 else "red"
            console.print(
                f"[{color}]💰 Session cost: ${cost:.4f} / ${limit:.2f}[/{color}]",
                style="dim",
            )
