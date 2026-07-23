"""Multi-agent collaboration support."""

import logging
from typing import Any, Optional

from .base import AgentContext, BaseAgent
from .protocol import AgentError

logger = logging.getLogger(__name__)


class CollaborationRequest:
    """Request for agent collaboration."""

    def __init__(
        self,
        requesting_agent: str,
        target_agent: str,
        task: str,
        context: dict[str, Any],
        max_depth: int = 3,
    ):
        """Initialize collaboration request.

        Args:
            requesting_agent: Agent making the request
            target_agent: Agent being requested
            task: Task description
            context: Context data for the task
            max_depth: Maximum delegation depth
        """
        self.requesting_agent = requesting_agent
        self.target_agent = target_agent
        self.task = task
        self.context = context
        self.max_depth = max_depth


class CollaborationManager:
    """Manages multi-agent collaboration."""

    def __init__(self):
        """Initialize collaboration manager."""
        self._agents: dict[str, BaseAgent] = {}
        self._delegation_chain: list[str] = []
        self._max_chain_length = 5

    def register_agent(self, agent: BaseAgent) -> None:
        """Register agent for collaboration.

        Args:
            agent: Agent instance
        """
        self._agents[agent.name] = agent
        logger.info(f"Registered agent for collaboration: {agent.name}")

    async def request_collaboration(
        self,
        request: CollaborationRequest,
        agent_context: AgentContext,
    ) -> dict[str, Any]:
        """Request collaboration from another agent.

        Args:
            request: Collaboration request
            agent_context: Current agent context

        Returns:
            Result from collaborating agent

        Raises:
            AgentError: If collaboration fails
        """
        # Check for infinite loops
        if len(self._delegation_chain) >= self._max_chain_length:
            raise AgentError(
                f"Maximum delegation depth ({self._max_chain_length}) reached",
                agent=request.requesting_agent,
                recoverable=False,
            )

        # Check for circular delegation
        if request.target_agent in self._delegation_chain:
            raise AgentError(
                f"Circular delegation detected: {' -> '.join(self._delegation_chain)} -> {request.target_agent}",
                agent=request.requesting_agent,
                recoverable=False,
            )

        # Get target agent
        target_agent = self._agents.get(request.target_agent)
        if target_agent is None:
            raise AgentError(
                f"Target agent '{request.target_agent}' not found",
                agent=request.requesting_agent,
                recoverable=True,
            )

        # Record delegation
        self._delegation_chain.append(request.requesting_agent)

        try:
            logger.info(
                f"Collaboration: {request.requesting_agent} -> {request.target_agent}"
            )
            logger.debug(f"Task: {request.task}")

            # Add collaboration context to agent context
            agent_context.shared_memory["collaboration"] = {
                "requesting_agent": request.requesting_agent,
                "target_agent": request.target_agent,
                "task": request.task,
                "context": request.context,
            }

            # Process with target agent
            result = await target_agent.process(request.task, agent_context)

            logger.info(
                f"Collaboration completed: {request.target_agent} -> {request.requesting_agent}"
            )

            return result

        except Exception as e:
            logger.error(f"Collaboration failed: {e}")
            raise AgentError(
                f"Collaboration with {request.target_agent} failed: {str(e)}",
                agent=request.requesting_agent,
                recoverable=True,
                original_error=e,
            )

        finally:
            # Remove from delegation chain
            if self._delegation_chain:
                self._delegation_chain.pop()

    def get_delegation_chain(self) -> list[str]:
        """Get current delegation chain.

        Returns:
            List of agent names in delegation order
        """
        return self._delegation_chain.copy()

    def clear_chain(self) -> None:
        """Clear delegation chain."""
        self._delegation_chain.clear()

    def is_agent_available(self, agent_name: str) -> bool:
        """Check if agent is available for collaboration.

        Args:
            agent_name: Agent name

        Returns:
            True if agent is registered
        """
        return agent_name in self._agents


class CollaborationHelper:
    """Helper utilities for agent collaboration."""

    @staticmethod
    def format_request(
        requesting_agent: str,
        task: str,
        context: Optional[dict[str, Any]] = None,
    ) -> str:
        """Format collaboration request message.

        Args:
            requesting_agent: Agent making request
            task: Task description
            context: Optional context data

        Returns:
            Formatted request message
        """
        message = f"[Collaboration Request from {requesting_agent}]\n\n{task}"

        if context:
            message += "\n\nContext:\n"
            for key, value in context.items():
                message += f"- {key}: {value}\n"

        return message

    @staticmethod
    def format_response(
        target_agent: str,
        result: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> str:
        """Format collaboration response message.

        Args:
            target_agent: Agent providing response
            result: Result text
            metadata: Optional metadata

        Returns:
            Formatted response message
        """
        message = f"[Collaboration Response from {target_agent}]\n\n{result}"

        if metadata:
            message += "\n\nMetadata:\n"
            for key, value in metadata.items():
                message += f"- {key}: {value}\n"

        return message
