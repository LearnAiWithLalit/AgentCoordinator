"""Tab completion for commands and arguments."""

from typing import List, Optional
from pathlib import Path

from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.document import Document


class CommandCompleter(Completer):
    """Custom completer for CLI commands."""

    def __init__(self, config_manager=None):
        """Initialize completer.

        Args:
            config_manager: Optional configuration manager for dynamic completions
        """
        self.config_manager = config_manager

        # Base commands
        self.commands = {
            "/agents": [],
            "/agent": ["code", "chat", "browser", "memory"],
            "/code": [],
            "/chat": [],
            "/browse": [],
            "/memory": [],
            "/auto": ["on", "off", "enable", "disable"],
            "/config": ["show", "set", "get", "reset", "validate"],
            "/mode": ["balanced", "performance", "cost_optimized", "local_only"],
            "/model": self._get_available_models(),
            "/provider": self._get_provider_names() + ["enable", "disable"],
            "/cost": [],
            "/budget": [],
            "/usage": [],
            "/limit": [],
            "/optimize": [],
            "/history": [],
            "/search": [],
            "/export": ["json", "markdown", "html"],
            "/clear": [],
            "/edit": [],
            "/read": [],
            "/diff": [],
            "/commit": [],
            "/open": [],
            "/screenshot": [],
            "/console": [],
            "/reload": [],
            "/remember": [],
            "/recall": [],
            "/memories": [],
            "/forget": [],
            "/help": list(self.commands.keys()),
            "/status": [],
            "/version": [],
            "/exit": [],
        }

    def get_completions(self, document: Document, complete_event) -> List[Completion]:
        """Generate completions.

        Args:
            document: Current document
            complete_event: Completion event

        Yields:
            Completion objects
        """
        text = document.text_before_cursor
        words = text.split()

        if not words:
            # Show all commands
            for command in self.commands.keys():
                yield Completion(command, start_position=0)
            return

        current_word = words[-1] if not text.endswith(" ") else ""

        # First word - command completion
        if len(words) == 1 and not text.endswith(" "):
            for command in self.commands.keys():
                if command.startswith(current_word):
                    yield Completion(
                        command,
                        start_position=-len(current_word),
                        display=command,
                        display_meta=self._get_command_description(command),
                    )

        # Subsequent words - argument completion
        elif words:
            command = words[0]
            if command in self.commands:
                completions = self.commands[command]

                # File path completion for certain commands
                if command in ["/edit", "/read", "/export"]:
                    yield from self._complete_file_path(current_word)
                else:
                    # Regular argument completion
                    for completion in completions:
                        if completion.startswith(current_word):
                            yield Completion(
                                completion,
                                start_position=-len(current_word),
                            )

    def _get_available_models(self) -> List[str]:
        """Get list of available models.

        Returns:
            List of model names
        """
        # Common models - could be made dynamic from config
        return [
            "gpt-4",
            "gpt-4-turbo",
            "gpt-3.5-turbo",
            "claude-3-opus",
            "claude-3-sonnet",
            "claude-3-haiku",
            "gemini-pro",
            "gemini-ultra",
            "llama-3-70b",
            "mistral-large",
        ]

    def _get_provider_names(self) -> List[str]:
        """Get list of provider names.

        Returns:
            List of provider names
        """
        if self.config_manager:
            try:
                providers = self.config_manager.get("providers", {})
                return list(providers.keys())
            except Exception:
                pass

        # Default providers
        return ["anthropic", "openai", "ollama", "gemini"]

    def _get_command_description(self, command: str) -> str:
        """Get command description for display.

        Args:
            command: Command name

        Returns:
            Description string
        """
        descriptions = {
            "/agents": "List available agents",
            "/agent": "Switch to specific agent",
            "/code": "Switch to Code Agent",
            "/chat": "Switch to Chat Agent",
            "/browse": "Switch to Browser Agent",
            "/memory": "Switch to Memory Agent",
            "/auto": "Toggle automatic routing",
            "/config": "Configuration management",
            "/mode": "Switch operating mode",
            "/model": "Switch model",
            "/provider": "Manage providers",
            "/cost": "Show session cost",
            "/budget": "Show budget status",
            "/usage": "Usage breakdown",
            "/limit": "Set cost limit",
            "/optimize": "Optimization suggestions",
            "/history": "Conversation history",
            "/search": "Search history",
            "/export": "Export conversation",
            "/clear": "Clear session",
            "/help": "Show help",
            "/status": "System status",
            "/version": "Version info",
            "/exit": "Exit session",
        }
        return descriptions.get(command, "")

    def _complete_file_path(self, partial: str) -> List[Completion]:
        """Complete file paths.

        Args:
            partial: Partial file path

        Yields:
            File path completions
        """
        try:
            if not partial:
                path = Path(".")
                search = ""
            else:
                path = Path(partial).parent if "/" in partial else Path(".")
                search = Path(partial).name

            if path.is_dir():
                for item in path.iterdir():
                    if item.name.startswith(search):
                        display = item.name + ("/" if item.is_dir() else "")
                        yield Completion(
                            str(item),
                            start_position=-len(partial),
                            display=display,
                        )
        except Exception:
            pass
