"""Agent framework for AI assistant.

Multi-agent system with intelligent routing, context management,
and collaboration support.

Quick Start:
    >>> from src.agents import AgentCoordinator
    >>> coordinator = AgentCoordinator(settings, provider_router)
    >>> session_id = await coordinator.start_session()
    >>> response = await coordinator.process_message("Hello!")

See agents/README.md for full documentation.
"""

from .base import AgentContext, BaseAgent
from .browser_agent import BrowserAgent
from .chat_agent import ChatAgent
from .classifier import IntentClassifier, IntentType
from .code_agent import CodeAgent
from .code_agent_enhanced import EnhancedCodeAgent
from .collaboration import CollaborationManager
from .context import ContextManager
from .coordinator import AgentCoordinator
from .manager import AgentManager
from .memory_agent import MemoryAgent
from .protocol import (
    AgentError,
    AgentHandoff,
    Message,
    MessageRole,
    MessageType,
    ToolCall,
    ToolResponse,
)
from .router import AgentRouter

__all__ = [
    # Core
    "BaseAgent",
    "AgentContext",
    "AgentManager",
    "AgentRouter",
    "AgentCoordinator",
    # Agents
    "CodeAgent",
    "EnhancedCodeAgent",
    "ChatAgent",
    "BrowserAgent",
    "MemoryAgent",
    # Context & Classification
    "ContextManager",
    "IntentClassifier",
    "IntentType",
    # Collaboration
    "CollaborationManager",
    # Protocol
    "Message",
    "MessageRole",
    "MessageType",
    "ToolCall",
    "ToolResponse",
    "AgentHandoff",
    "AgentError",
]

__version__ = "0.1.0"
