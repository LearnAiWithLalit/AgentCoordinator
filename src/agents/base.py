"""Base agent class and shared functionality."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4


@dataclass
class AgentContext:
    """Shared context for agent conversations."""

    conversation_id: str = field(default_factory=lambda: str(uuid4()))
    current_agent: str = "code"
    agent_history: list[dict[str, Any]] = field(default_factory=list)
    conversation_history: list[dict[str, Any]] = field(default_factory=list)
    session_metadata: dict[str, Any] = field(default_factory=dict)
    shared_memory: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_message(
        self,
        role: str,
        content: str,
        agent: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """Add a message to conversation history.

        Args:
            role: Message role (user/assistant/system)
            content: Message content
            agent: Agent that handled the message
            metadata: Optional message metadata
        """
        message = {
            "role": role,
            "content": content,
            "agent": agent,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
        }
        self.conversation_history.append(message)
        self.updated_at = datetime.now()

    def add_agent_switch(self, from_agent: str, to_agent: str, reason: str) -> None:
        """Record agent switch in history.

        Args:
            from_agent: Previous agent name
            to_agent: New agent name
            reason: Reason for switch
        """
        self.agent_history.append(
            {
                "from": from_agent,
                "to": to_agent,
                "reason": reason,
                "timestamp": datetime.now().isoformat(),
            }
        )
        self.current_agent = to_agent
        self.updated_at = datetime.now()

    def get_recent_messages(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get recent messages from conversation history.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of recent messages
        """
        return self.conversation_history[-limit:]

    def get_messages_by_agent(self, agent: str) -> list[dict[str, Any]]:
        """Get all messages handled by a specific agent.

        Args:
            agent: Agent name

        Returns:
            List of messages from that agent
        """
        return [msg for msg in self.conversation_history if msg.get("agent") == agent]

    def to_dict(self) -> dict[str, Any]:
        """Serialize context to dictionary.

        Returns:
            Dictionary representation of context
        """
        return {
            "conversation_id": self.conversation_id,
            "current_agent": self.current_agent,
            "agent_history": self.agent_history,
            "conversation_history": self.conversation_history,
            "session_metadata": self.session_metadata,
            "shared_memory": self.shared_memory,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentContext":
        """Create context from dictionary.

        Args:
            data: Dictionary with context data

        Returns:
            AgentContext instance
        """
        context = cls(
            conversation_id=data.get("conversation_id", str(uuid4())),
            current_agent=data.get("current_agent", "code"),
            agent_history=data.get("agent_history", []),
            conversation_history=data.get("conversation_history", []),
            session_metadata=data.get("session_metadata", {}),
            shared_memory=data.get("shared_memory", {}),
        )

        if "created_at" in data:
            context.created_at = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            context.updated_at = datetime.fromisoformat(data["updated_at"])

        return context

    def prune_history(self, max_messages: int = 100) -> None:
        """Prune conversation history to stay within token limits.

        Args:
            max_messages: Maximum messages to keep
        """
        if len(self.conversation_history) > max_messages:
            # Keep system messages and recent messages
            system_messages = [
                msg for msg in self.conversation_history if msg["role"] == "system"
            ]
            recent_messages = self.conversation_history[-max_messages:]

            # Merge and deduplicate
            self.conversation_history = system_messages + [
                msg for msg in recent_messages if msg["role"] != "system"
            ]


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    def __init__(
        self,
        name: str,
        description: str,
        capabilities: list[str],
        system_prompt: str,
    ):
        """Initialize base agent.

        Args:
            name: Agent name (e.g., 'code', 'chat')
            description: Human-readable description
            capabilities: List of agent capabilities
            system_prompt: System prompt for the agent
        """
        self.name = name
        self.description = description
        self.capabilities = capabilities
        self.system_prompt = system_prompt
        self._tools: dict[str, Any] = {}

    @abstractmethod
    async def process(
        self, message: str, context: AgentContext
    ) -> dict[str, Any]:
        """Process a message and return response.

        Args:
            message: User message to process
            context: Current conversation context

        Returns:
            Dictionary with response data including:
            - content: Response text
            - metadata: Additional response metadata
            - tool_calls: Optional tool calls made
        """
        pass

    @abstractmethod
    def can_handle(self, message: str, context: Optional[AgentContext] = None) -> bool:
        """Check if agent can handle this message.

        Args:
            message: User message
            context: Optional conversation context

        Returns:
            True if agent can handle the message
        """
        pass

    def get_tools(self) -> dict[str, Any]:
        """Get available tools for this agent.

        Returns:
            Dictionary of tool name to tool definition
        """
        return self._tools.copy()

    def register_tool(self, name: str, tool: Any) -> None:
        """Register a tool with this agent.

        Args:
            name: Tool name
            tool: Tool definition or callable
        """
        self._tools[name] = tool

    def prepare_context(
        self, context: AgentContext, include_history: bool = True
    ) -> list[dict[str, str]]:
        """Prepare context for LLM call.

        Args:
            context: Current conversation context
            include_history: Whether to include conversation history

        Returns:
            List of message dicts formatted for LLM
        """
        messages = [{"role": "system", "content": self.system_prompt}]

        if include_history:
            # Add recent conversation history
            for msg in context.get_recent_messages(limit=20):
                messages.append(
                    {
                        "role": msg["role"],
                        "content": msg["content"],
                    }
                )

        return messages

    def format_response(
        self,
        content: str,
        metadata: Optional[dict[str, Any]] = None,
        tool_calls: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Format agent response.

        Args:
            content: Response content
            metadata: Optional metadata
            tool_calls: Optional tool calls made

        Returns:
            Formatted response dictionary
        """
        return {
            "content": content,
            "metadata": metadata or {},
            "tool_calls": tool_calls or [],
            "agent": self.name,
        }

    def is_healthy(self) -> bool:
        """Check if agent is healthy and ready.

        Returns:
            True if agent is operational
        """
        return True

    def get_info(self) -> dict[str, Any]:
        """Get agent information.

        Returns:
            Dictionary with agent details
        """
        return {
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities,
            "tools": list(self._tools.keys()),
            "healthy": self.is_healthy(),
        }
