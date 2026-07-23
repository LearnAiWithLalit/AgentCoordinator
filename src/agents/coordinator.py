"""High-level coordinator for the agent system."""

import logging
from pathlib import Path
from typing import Any, Optional

from ..config.settings import Settings
from ..providers.base import BaseProvider
from ..providers.router import ProviderRouter
from .base import AgentContext
from .browser_agent import BrowserAgent
from .chat_agent import ChatAgent
from .classifier import IntentClassifier
from .code_agent import CodeAgent
from .collaboration import CollaborationManager
from .context import ContextManager
from .manager import AgentManager
from .memory_agent import MemoryAgent
from .router import AgentRouter

logger = logging.getLogger(__name__)


class AgentCoordinator:
    """High-level coordinator for the agent system."""

    def __init__(
        self,
        settings: Settings,
        provider_router: ProviderRouter,
        workspace_dir: Optional[Path] = None,
    ):
        """Initialize agent coordinator.

        Args:
            settings: Application settings
            provider_router: Provider router for LLM access
            workspace_dir: Workspace directory for code agent
        """
        self.settings = settings
        self.provider_router = provider_router
        self.workspace_dir = workspace_dir or Path.cwd()

        # Initialize components
        self.context_manager = ContextManager()
        self.collaboration_manager = CollaborationManager()
        self.classifier = IntentClassifier(use_llm=False)
        self.agent_router = AgentRouter(self.classifier)
        self.agent_manager = AgentManager(self.agent_router, self.context_manager)

        # Initialize agents
        self._initialize_agents()

        # Current session
        self._current_session: Optional[str] = None

    def _initialize_agents(self) -> None:
        """Initialize and register all agents."""
        logger.info("Initializing agents...")

        # Code Agent
        code_agent = CodeAgent(
            provider=self.provider_router,
            collaboration_manager=self.collaboration_manager,
            workspace_dir=self.workspace_dir,
        )
        self.agent_router.register_agent(code_agent)
        self.collaboration_manager.register_agent(code_agent)
        logger.info("✓ Code agent registered")

        # Chat Agent
        chat_agent = ChatAgent(provider=self.provider_router)
        self.agent_router.register_agent(chat_agent)
        self.collaboration_manager.register_agent(chat_agent)
        logger.info("✓ Chat agent registered")

        # Browser Agent (scaffold)
        browser_agent = BrowserAgent()
        self.agent_router.register_agent(browser_agent)
        self.collaboration_manager.register_agent(browser_agent)
        logger.info("✓ Browser agent registered (scaffold)")

        # Memory Agent (scaffold)
        memory_agent = MemoryAgent()
        self.agent_router.register_agent(memory_agent)
        self.collaboration_manager.register_agent(memory_agent)
        logger.info("✓ Memory agent registered (scaffold)")

        logger.info(f"Agent system initialized with {len(self.agent_router._agents)} agents")

    async def start_session(self, session_id: Optional[str] = None) -> str:
        """Start a new conversation session.

        Args:
            session_id: Optional session identifier

        Returns:
            Session identifier
        """
        from uuid import uuid4

        session_id = session_id or str(uuid4())
        self._current_session = session_id

        logger.info(f"Started session: {session_id}")
        return session_id

    async def process_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        explicit_agent: Optional[str] = None,
    ) -> dict[str, Any]:
        """Process a user message.

        Args:
            message: User message
            session_id: Optional session identifier
            explicit_agent: Optional explicit agent name

        Returns:
            Response dictionary
        """
        # Use current session or create new one
        if session_id is None:
            if self._current_session is None:
                session_id = await self.start_session()
            else:
                session_id = self._current_session

        # Process through agent manager
        response = await self.agent_manager.process_message(
            message=message,
            conversation_id=session_id,
            explicit_agent=explicit_agent,
        )

        return response

    async def switch_agent(
        self,
        target_agent: str,
        session_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Switch to a different agent.

        Args:
            target_agent: Target agent name
            session_id: Optional session identifier

        Returns:
            Status dictionary
        """
        session_id = session_id or self._current_session
        if session_id is None:
            return {"success": False, "error": "No active session"}

        return await self.agent_manager.switch_agent(
            conversation_id=session_id,
            target_agent=target_agent,
        )

    def enable_auto_routing(self) -> None:
        """Enable automatic agent routing."""
        self.agent_manager.enable_auto_routing()

    def disable_auto_routing(self) -> None:
        """Disable automatic agent routing."""
        self.agent_manager.disable_auto_routing()

    def list_agents(self) -> list[dict[str, Any]]:
        """List all available agents.

        Returns:
            List of agent information
        """
        return self.agent_manager.list_agents()

    async def get_session_info(
        self, session_id: Optional[str] = None
    ) -> dict[str, Any]:
        """Get information about current session.

        Args:
            session_id: Optional session identifier

        Returns:
            Session information
        """
        session_id = session_id or self._current_session
        if session_id is None:
            return {"error": "No active session"}

        context = await self.context_manager.get_context(session_id)

        return {
            "session_id": session_id,
            "current_agent": context.current_agent,
            "message_count": len(context.conversation_history),
            "agent_switches": len(context.agent_history),
            "created_at": context.created_at.isoformat(),
            "updated_at": context.updated_at.isoformat(),
        }

    async def get_conversation_history(
        self,
        session_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """Get conversation history.

        Args:
            session_id: Optional session identifier
            limit: Optional message limit

        Returns:
            List of messages
        """
        session_id = session_id or self._current_session
        if session_id is None:
            return []

        return await self.agent_manager.get_conversation_history(session_id, limit)

    async def clear_conversation(self, session_id: Optional[str] = None) -> None:
        """Clear conversation history.

        Args:
            session_id: Optional session identifier
        """
        session_id = session_id or self._current_session
        if session_id:
            await self.agent_manager.clear_conversation(session_id)

    async def stop_session(self) -> None:
        """Stop the current session."""
        if self._current_session:
            logger.info(f"Stopped session: {self._current_session}")
            self._current_session = None

    def get_stats(self) -> dict[str, Any]:
        """Get system statistics.

        Returns:
            Statistics dictionary
        """
        return {
            "provider_stats": self.provider_router.get_stats(),
            "agent_count": len(self.agent_router._agents),
            "agents": self.list_agents(),
            "auto_routing": self.agent_manager.is_auto_routing_enabled(),
            "current_session": self._current_session,
        }
