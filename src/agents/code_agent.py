"""Code agent implementation."""

import logging
import subprocess
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from ..providers.base import BaseProvider
from .base import AgentContext, BaseAgent
from .collaboration import CollaborationHelper, CollaborationManager, CollaborationRequest

logger = logging.getLogger(__name__)


CODE_SYSTEM_PROMPT = """You are an expert AI coding assistant specializing in software development.
You help with:
- Writing, reading, and editing code files
- Debugging and fixing errors
- Explaining code and suggesting improvements
- Searching through codebases
- Running commands and interpreting output
- Software architecture and design patterns

When working with code:
- Always provide clear, well-commented code
- Follow best practices for the programming language
- Explain what changes you're making and why
- Consider edge cases and error handling
- Suggest tests when appropriate

You have access to file system tools and can run commands when needed.
Format code with proper syntax highlighting."""


class CodeAgent(BaseAgent):
    """Code assistant agent with file system and command tools."""

    def __init__(
        self,
        provider: Optional[BaseProvider] = None,
        collaboration_manager: Optional[CollaborationManager] = None,
        workspace_dir: Optional[Path] = None,
    ):
        """Initialize code agent.

        Args:
            provider: LLM provider instance
            collaboration_manager: Collaboration manager for multi-agent support
            workspace_dir: Base workspace directory
        """
        super().__init__(
            name="code",
            description="Code assistant with file system access and command execution",
            capabilities=[
                "read_file",
                "write_file",
                "run_command",
                "search_code",
                "code_review",
                "debugging",
                "refactoring",
            ],
            system_prompt=CODE_SYSTEM_PROMPT,
        )
        self.provider = provider
        self.collaboration_manager = collaboration_manager
        self.workspace_dir = workspace_dir or Path.cwd()

        # Register tools
        self._register_tools()

    def _register_tools(self) -> None:
        """Register available tools."""
        self.register_tool(
            "read_file",
            {
                "description": "Read contents of a file",
                "parameters": {"path": "str"},
                "function": self._read_file,
            },
        )
        self.register_tool(
            "write_file",
            {
                "description": "Write content to a file",
                "parameters": {"path": "str", "content": "str"},
                "function": self._write_file,
            },
        )
        self.register_tool(
            "run_command",
            {
                "description": "Run a shell command and return output",
                "parameters": {"command": "str"},
                "function": self._run_command,
            },
        )
        self.register_tool(
            "search_code",
            {
                "description": "Search for code patterns in files",
                "parameters": {"pattern": "str", "path": "str"},
                "function": self._search_code,
            },
        )

    async def process(
        self, message: str, context: AgentContext
    ) -> dict[str, Any]:
        """Process a coding message.

        Args:
            message: User message
            context: Conversation context

        Returns:
            Response dictionary
        """
        if not self.provider:
            return self.format_response(
                "Code agent initialized but no LLM provider configured. "
                "Please configure a provider (Ollama/Anthropic/OpenAI).",
                metadata={"provider": None, "tools_available": list(self._tools.keys())},
            )

        # Prepare context messages
        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            # Get LLM response
            response = await self.provider.chat(messages)

            return self.format_response(
                content=response.content,
                metadata={
                    "tokens_used": response.tokens_used,
                    "model": response.model,
                    "cost": response.cost,
                },
            )

        except Exception as e:
            logger.error(f"Code agent processing failed: {e}")
            return self.format_response(
                f"Error processing request: {str(e)}",
                metadata={"error": str(e)},
            )

    async def stream_process(
        self, message: str, context: AgentContext
    ) -> AsyncIterator[str]:
        """Stream code agent response.

        Args:
            message: User message
            context: Conversation context

        Yields:
            Response text chunks
        """
        if not self.provider:
            yield "Code agent initialized but no LLM provider configured."
            return

        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            async for chunk in self.provider.stream_chat(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"\nError during streaming: {str(e)}"

    def can_handle(
        self, message: str, context: Optional[AgentContext] = None
    ) -> bool:
        """Check if code agent can handle this message.

        Args:
            message: User message
            context: Optional context

        Returns:
            True for most messages (code is the default agent)
        """
        # Code agent is the default, can handle most things
        code_indicators = [
            "code", "file", "function", "class", "bug", "fix", "write",
            "implement", "debug", "error", ".py", ".js", ".ts", "script",
        ]
        message_lower = message.lower()
        return any(indicator in message_lower for indicator in code_indicators)

    async def _read_file(self, path: str) -> str:
        """Read file contents.

        Args:
            path: File path

        Returns:
            File contents
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error reading file: {e}"

    async def _write_file(self, path: str, content: str) -> str:
        """Write content to file.

        Args:
            path: File path
            content: Content to write

        Returns:
            Success or error message
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            file_path.parent.mkdir(parents=True, exist_ok=True)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            return f"Successfully wrote {len(content)} characters to {file_path}"
        except Exception as e:
            return f"Error writing file: {e}"

    async def _run_command(self, command: str) -> str:
        """Run shell command.

        Args:
            command: Command to run

        Returns:
            Command output
        """
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(self.workspace_dir),
            )

            output = result.stdout
            if result.returncode != 0:
                output += f"\nSTDERR:\n{result.stderr}"
                output += f"\nExit code: {result.returncode}"

            return output or "(no output)"
        except subprocess.TimeoutExpired:
            return "Command timed out after 30 seconds"
        except Exception as e:
            return f"Error running command: {e}"

    async def _search_code(self, pattern: str, path: str = ".") -> str:
        """Search for code patterns.

        Args:
            pattern: Search pattern
            path: Directory to search

        Returns:
            Search results
        """
        try:
            search_path = Path(path)
            if not search_path.is_absolute():
                search_path = self.workspace_dir / search_path

            result = subprocess.run(
                ["grep", "-r", "--include=*.py", "--include=*.js", "--include=*.ts",
                 "-n", pattern, str(search_path)],
                capture_output=True,
                text=True,
                timeout=15,
            )

            if result.returncode == 0:
                return result.stdout or "No matches found"
            return "No matches found"
        except Exception as e:
            return f"Error searching: {e}"

    async def ask_memory_agent(
        self, question: str, context: AgentContext
    ) -> Optional[str]:
        """Ask memory agent for context.

        Args:
            question: Question for memory agent
            context: Current context

        Returns:
            Response from memory agent if available
        """
        if self.collaboration_manager and self.collaboration_manager.is_agent_available("memory"):
            request = CollaborationRequest(
                requesting_agent=self.name,
                target_agent="memory",
                task=CollaborationHelper.format_request(
                    self.name, question, context.shared_memory
                ),
                context={"question": question},
            )

            try:
                result = await self.collaboration_manager.request_collaboration(
                    request, context
                )
                return result.get("content", "")
            except Exception as e:
                logger.warning(f"Memory collaboration failed: {e}")

        return None
