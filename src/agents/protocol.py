"""Message protocol and data structures for agent communication."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class MessageRole(Enum):
    """Message role types."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class MessageType(Enum):
    """Message type for routing."""

    CHAT = "chat"
    COMMAND = "command"
    TOOL_CALL = "tool_call"
    TOOL_RESPONSE = "tool_response"
    AGENT_HANDOFF = "agent_handoff"
    ERROR = "error"


@dataclass
class Message:
    """Standard message format for agent communication."""

    role: MessageRole
    content: str
    agent: str
    message_type: MessageType = MessageType.CHAT
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    message_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert message to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "role": self.role.value,
            "content": self.content,
            "agent": self.agent,
            "message_type": self.message_type.value,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat(),
            "message_id": self.message_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        """Create message from dictionary.

        Args:
            data: Message data

        Returns:
            Message instance
        """
        return cls(
            role=MessageRole(data["role"]),
            content=data["content"],
            agent=data["agent"],
            message_type=MessageType(data.get("message_type", "chat")),
            metadata=data.get("metadata", {}),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            message_id=data.get("message_id"),
        )


@dataclass
class ToolCall:
    """Tool call request."""

    tool_name: str
    parameters: dict[str, Any]
    call_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "call_id": self.call_id,
        }


@dataclass
class ToolResponse:
    """Tool execution response."""

    call_id: str
    result: Any
    error: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "call_id": self.call_id,
            "result": self.result,
            "error": self.error,
            "metadata": self.metadata,
        }


@dataclass
class AgentHandoff:
    """Agent handoff request."""

    from_agent: str
    to_agent: str
    reason: str
    context: dict[str, Any] = field(default_factory=dict)
    preserve_history: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "reason": self.reason,
            "context": self.context,
            "preserve_history": self.preserve_history,
        }


class AgentError(Exception):
    """Base exception for agent errors."""

    def __init__(
        self,
        message: str,
        agent: Optional[str] = None,
        recoverable: bool = True,
        original_error: Optional[Exception] = None,
    ):
        """Initialize agent error.

        Args:
            message: Error message
            agent: Agent that raised the error
            recoverable: Whether error is recoverable
            original_error: Original exception if wrapped
        """
        super().__init__(message)
        self.agent = agent
        self.recoverable = recoverable
        self.original_error = original_error
