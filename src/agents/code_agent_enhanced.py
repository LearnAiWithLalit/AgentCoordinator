"""Enhanced Code Agent with comprehensive aider-like capabilities."""

import logging
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from ..providers.base import BaseProvider
from .base import AgentContext, BaseAgent
from .collaboration import CollaborationManager, CollaborationRequest, CollaborationHelper
from .tools import (
    FileOperations,
    CodeSearch,
    CodeAnalysis,
    GitTools,
    LanguageSupport,
    CodeFormatters,
)

logger = logging.getLogger(__name__)


class EnhancedCodeAgent(BaseAgent):
    """Enhanced code agent with comprehensive coding capabilities."""

    def __init__(
        self,
        provider: Optional[BaseProvider] = None,
        collaboration_manager: Optional[CollaborationManager] = None,
        workspace_dir: Optional[Path] = None,
    ):
        """Initialize enhanced code agent.

        Args:
            provider: LLM provider instance
            collaboration_manager: Collaboration manager for multi-agent support
            workspace_dir: Base workspace directory
        """
        # Load system prompt
        prompt_file = Path(__file__).parent / "prompts" / "code_agent_prompt.md"
        system_prompt = prompt_file.read_text() if prompt_file.exists() else self._default_prompt()

        super().__init__(
            name="code",
            description="Advanced code assistant with comprehensive development tools",
            capabilities=[
                "file_operations",
                "code_search",
                "code_analysis",
                "git_integration",
                "command_execution",
                "syntax_validation",
                "code_formatting",
                "dependency_detection",
                "project_intelligence",
                "multi_file_editing",
            ],
            system_prompt=system_prompt,
        )

        self.provider = provider
        self.collaboration_manager = collaboration_manager
        self.workspace_dir = workspace_dir or Path.cwd()

        # Initialize tool modules
        self.file_ops = FileOperations(self.workspace_dir)
        self.code_search = CodeSearch(self.workspace_dir)
        self.code_analysis = CodeAnalysis(self.workspace_dir)
        self.git_tools = GitTools(self.workspace_dir)
        self.language_support = LanguageSupport(self.workspace_dir)
        self.formatters = CodeFormatters(self.workspace_dir)

        # Track recent files for context
        self.recent_files: list[str] = []
        self.file_change_history: list[dict[str, Any]] = []

        # Register all tools
        self._register_all_tools()

    def _default_prompt(self) -> str:
        """Get default system prompt if file not found."""
        return """You are an expert AI coding assistant with comprehensive software development capabilities.
You help with code writing, debugging, refactoring, testing, and project analysis.
Always validate syntax, create backups, and use git to track changes."""

    def _register_all_tools(self) -> None:
        """Register all available tools."""
        # File Operations
        self.register_tool("read_file", {
            "description": "Read file contents with metadata",
            "parameters": {"path": "str", "cache": "bool"},
            "function": self.file_ops.read_file,
        })
        self.register_tool("write_file", {
            "description": "Write content to file with backup",
            "parameters": {"path": "str", "content": "str", "backup": "bool"},
            "function": self.file_ops.write_file,
        })
        self.register_tool("edit_file", {
            "description": "Search and replace in file",
            "parameters": {"path": "str", "search": "str", "replace": "str", "count": "int"},
            "function": self.file_ops.edit_file,
        })
        self.register_tool("create_file", {
            "description": "Create a new file",
            "parameters": {"path": "str", "content": "str"},
            "function": self.file_ops.create_file,
        })
        self.register_tool("delete_file", {
            "description": "Delete file with backup",
            "parameters": {"path": "str", "backup": "bool"},
            "function": self.file_ops.delete_file,
        })
        self.register_tool("list_files", {
            "description": "List files matching pattern",
            "parameters": {"pattern": "str", "recursive": "bool"},
            "function": self.file_ops.list_files,
        })
        self.register_tool("get_file_info", {
            "description": "Get file metadata and stats",
            "parameters": {"path": "str"},
            "function": self.file_ops.get_file_info,
        })

        # Code Search
        self.register_tool("search_code", {
            "description": "Search for code patterns",
            "parameters": {"pattern": "str", "file_pattern": "str", "regex": "bool"},
            "function": self.code_search.search_code,
        })
        self.register_tool("find_definition", {
            "description": "Find symbol definition",
            "parameters": {"symbol": "str", "file_pattern": "str"},
            "function": self.code_search.find_definition,
        })
        self.register_tool("find_references", {
            "description": "Find all references to symbol",
            "parameters": {"symbol": "str", "file_pattern": "str"},
            "function": self.code_search.find_references,
        })
        self.register_tool("search_by_type", {
            "description": "Search by type (class, function, etc)",
            "parameters": {"type_name": "str", "file_pattern": "str"},
            "function": self.code_search.search_by_type,
        })
        self.register_tool("get_file_structure", {
            "description": "Get file structure outline",
            "parameters": {"path": "str"},
            "function": self.code_search.get_file_structure,
        })

        # Code Analysis
        self.register_tool("check_syntax", {
            "description": "Validate syntax of file",
            "parameters": {"path": "str", "language": "str"},
            "function": self.code_analysis.check_syntax,
        })
        self.register_tool("analyze_dependencies", {
            "description": "Analyze file dependencies",
            "parameters": {"path": "str"},
            "function": self.code_analysis.analyze_dependencies,
        })
        self.register_tool("suggest_imports", {
            "description": "Suggest imports for symbol",
            "parameters": {"symbol": "str"},
            "function": self.code_analysis.suggest_imports,
        })
        self.register_tool("detect_language", {
            "description": "Detect programming language",
            "parameters": {"path": "str"},
            "function": self.code_analysis.detect_language,
        })

        # Git Tools
        self.register_tool("git_status", {
            "description": "Get git working tree status",
            "parameters": {},
            "function": self.git_tools.git_status,
        })
        self.register_tool("git_diff", {
            "description": "Show git diff",
            "parameters": {"path": "str", "staged": "bool"},
            "function": self.git_tools.git_diff,
        })
        self.register_tool("git_commit", {
            "description": "Commit changes to git",
            "parameters": {"message": "str", "files": "list[str]"},
            "function": self.git_tools.git_commit,
        })
        self.register_tool("git_log", {
            "description": "Get recent commit log",
            "parameters": {"n": "int"},
            "function": self.git_tools.git_log,
        })

        # Language Support
        self.register_tool("analyze_project", {
            "description": "Analyze project structure and type",
            "parameters": {},
            "function": self.language_support.analyze_project,
        })
        self.register_tool("detect_test_framework", {
            "description": "Detect test framework",
            "parameters": {},
            "function": self.language_support.detect_test_framework,
        })
        self.register_tool("suggest_next_files", {
            "description": "Suggest relevant files",
            "parameters": {"current_files": "list[str]", "context": "str"},
            "function": self.language_support.suggest_next_files,
        })

        # Formatters
        self.register_tool("format_code", {
            "description": "Format code file",
            "parameters": {"path": "str", "formatter": "str"},
            "function": self.formatters.format_code,
        })

    async def process(self, message: str, context: AgentContext) -> dict[str, Any]:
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
                "Available tools: " + ", ".join(self._tools.keys()),
                metadata={
                    "provider": None,
                    "tools_count": len(self._tools),
                    "workspace": str(self.workspace_dir),
                },
            )

        # Handle special commands
        if message.strip().startswith("/"):
            return await self._handle_command(message, context)

        # Prepare context with tool information
        messages = self._prepare_enhanced_context(context)
        messages.append({"role": "user", "content": message})

        try:
            # Get LLM response with tool calls
            response = await self.provider.chat(
                messages,
                tools=self._format_tools_for_llm(),
            )

            # Execute any tool calls
            if hasattr(response, 'tool_calls') and response.tool_calls:
                tool_results = await self._execute_tool_calls(response.tool_calls)
                # Track file changes
                self._track_file_changes(tool_results)
                
                # Add tool results to response metadata
                return self.format_response(
                    content=response.content,
                    metadata={
                        "tokens_used": response.tokens_used,
                        "model": response.model,
                        "cost": response.cost,
                        "tool_calls": len(response.tool_calls),
                        "tool_results": tool_results,
                    },
                )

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
            yield "Code agent not configured with LLM provider.\n"
            return

        messages = self._prepare_enhanced_context(context)
        messages.append({"role": "user", "content": message})

        try:
            async for chunk in self.provider.stream_chat(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"\nError during streaming: {str(e)}"

    def can_handle(self, message: str, context: Optional[AgentContext] = None) -> bool:
        """Check if code agent can handle this message.

        Args:
            message: User message
            context: Optional context

        Returns:
            True for code-related messages
        """
        code_indicators = [
            "code", "file", "function", "class", "bug", "fix", "write",
            "implement", "debug", "error", "refactor", "test", "syntax",
            ".py", ".js", ".ts", ".go", ".rs", "commit", "git",
        ]
        message_lower = message.lower()
        return any(indicator in message_lower for indicator in code_indicators)

    async def _handle_command(
        self, command: str, context: AgentContext
    ) -> dict[str, Any]:
        """Handle special slash commands.

        Args:
            command: Command string
            context: Conversation context

        Returns:
            Command result
        """
        parts = command.strip().split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        try:
            if cmd == "/edit":
                result = await self.file_ops.read_file(args)
                return self.format_response(
                    f"File: {args}\n\n{result.get('content', 'Error reading file')}",
                    metadata=result,
                )

            elif cmd == "/search":
                result = await self.code_search.search_code(args)
                return self.format_response(
                    f"Found {result.get('count', 0)} matches",
                    metadata=result,
                )

            elif cmd == "/test":
                # Detect and run tests
                framework = await self.language_support.detect_test_framework()
                return self.format_response(
                    f"Test framework: {framework}",
                    metadata=framework,
                )

            elif cmd == "/commit":
                result = await self.git_tools.git_commit(args or "Update")
                return self.format_response(
                    result.get("message", "Commit failed"),
                    metadata=result,
                )

            elif cmd == "/diff":
                result = await self.git_tools.git_diff()
                return self.format_response(
                    result.get("diff", "No changes"),
                    metadata=result,
                )

            elif cmd == "/analyze":
                result = await self.language_support.analyze_project()
                return self.format_response(
                    f"Project type: {result.get('project_type', 'unknown')}",
                    metadata=result,
                )

            else:
                return self.format_response(
                    f"Unknown command: {cmd}",
                    metadata={"error": "unknown_command"},
                )

        except Exception as e:
            logger.error(f"Command {cmd} failed: {e}")
            return self.format_response(
                f"Command failed: {str(e)}",
                metadata={"error": str(e)},
            )

    def _prepare_enhanced_context(self, context: AgentContext) -> list[dict[str, str]]:
        """Prepare enhanced context with recent files and project info.

        Args:
            context: Conversation context

        Returns:
            List of message dicts
        """
        messages = [{"role": "system", "content": self.system_prompt}]

        # Add project context
        if self.recent_files:
            project_context = f"\n\nRecent files: {', '.join(self.recent_files[-5:])}"
            messages[0]["content"] += project_context

        # Add conversation history
        for msg in context.get_recent_messages(limit=20):
            messages.append({
                "role": msg["role"],
                "content": msg["content"],
            })

        return messages

    def _format_tools_for_llm(self) -> list[dict[str, Any]]:
        """Format tools for LLM function calling.

        Returns:
            List of tool definitions
        """
        # This would format tools in the provider's expected format
        # Implementation depends on provider's tool calling format
        return []

    async def _execute_tool_calls(
        self, tool_calls: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Execute tool calls from LLM.

        Args:
            tool_calls: List of tool calls to execute

        Returns:
            List of tool results
        """
        results = []
        for call in tool_calls:
            tool_name = call.get("name")
            tool_args = call.get("arguments", {})

            if tool_name in self._tools:
                tool_func = self._tools[tool_name]["function"]
                try:
                    result = await tool_func(**tool_args)
                    results.append({
                        "tool": tool_name,
                        "success": True,
                        "result": result,
                    })
                except Exception as e:
                    logger.error(f"Tool {tool_name} failed: {e}")
                    results.append({
                        "tool": tool_name,
                        "success": False,
                        "error": str(e),
                    })

        return results

    def _track_file_changes(self, tool_results: list[dict[str, Any]]) -> None:
        """Track file changes from tool results.

        Args:
            tool_results: Results from tool calls
        """
        for result in tool_results:
            if not result.get("success"):
                continue

            tool_name = result.get("tool")
            if tool_name in ["write_file", "edit_file", "create_file"]:
                tool_result = result.get("result", {})
                file_path = tool_result.get("path")
                if file_path:
                    # Add to recent files
                    if file_path not in self.recent_files:
                        self.recent_files.append(file_path)
                    
                    # Track change history
                    self.file_change_history.append({
                        "file": file_path,
                        "operation": tool_name,
                        "timestamp": "now",  # Would use actual timestamp
                    })

    def get_recent_files(self, limit: int = 10) -> list[str]:
        """Get recently modified files.

        Args:
            limit: Maximum files to return

        Returns:
            List of file paths
        """
        return self.recent_files[-limit:]

    def clear_caches(self) -> None:
        """Clear all caches."""
        self.file_ops.clear_cache()
        self.code_search.clear_cache()
        self.recent_files.clear()
        self.file_change_history.clear()
