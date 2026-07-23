"""Agent manager for coordinating multiple agents."""

import logging
from typing import Any, Optional

from .base import AgentContext, BaseAgent
from .context import ContextManager
from .protocol import AgentHandoff, Message, MessageRole, MessageType
from .router import AgentRouter

logger = logging.getLogger(__name__)


class AgentManager:
    """Manages multiple agents and coordinates their interactions."""

    def __init__(
        self,
        router: AgentRouter,
        context_manager: Optional[ContextManager] = None,
    ):
        """Initialize agent manager.

        Args:
            router: Agent router instance
            context_manager: Context manager for conversation state
        """
        self.router = router
        self.context_manager = context_manager or ContextManager()
        self._auto_routing_enabled = True

    async def process_message(
        self,
        message: str,
        conversation_id: str,
        explicit_agent: Optional[str] = None,
    ) -> dict[str, Any]:
        """Process a message through the appropriate agent.

        Args:
            message: User message
            conversation_id: Conversation identifier
            explicit_agent: Optional explicit agent name

        Returns:
            Response dictionary
        """
        # Get or create context
        context = await self.context_manager.get_context(conversation_id)

        # Route to agent
        if explicit_agent:
            agent = self.router.get_agent(explicit_agent)
            if agent is None:
                return {
                    "error": f"Agent '{explicit_agent}' not found",
                    "available_agents": self.router.list_agents(),
                }

            # Record agent switch if different
            if context.current_agent != explicit_agent:
                context.add_agent_switch(
                    from_agent=context.current_agent,
                    to_agent=explicit_agent,
                    reason="Explicit user request",
                )

        elif self._auto_routing_enabled:
            agent, intent = await self.router.route(message, context)

            # Record agent switch if different
            if context.current_agent != agent.name:
                context.add_agent_switch(
                    from_agent=context.current_agent,
                    to_agent=agent.name,
                    reason=f"Auto-routed: {intent.reasoning}",
                )
        else:
            # Use current agent
            agent = self.router.get_agent(context.current_agent)
            if agent is None:
                # Fallback to routing
                agent, intent = await self.router.route(message, context)

        # Add user message to context
        context.add_message(
            role="user",
            content=message,
            agent=agent.name,
        )

        try:
            # Process message with agent
            response = await agent.process(message, context)

            # Add assistant response to context
            context.add_message(
                role="assistant",
                content=response["content"],
                agent=agent.name,
                metadata=response.get("metadata", {}),
            )

            # Update context
            await self.context_manager.update_context(conversation_id, context)

            return {
                "content": response["content"],
                "agent": agent.name,
                "metadata": response.get("metadata", {}),
                "context_id": conversation_id,
            }

        except Exception as e:
            logger.error(f"Error processing message with {agent.name}: {e}")
            return {
                "error": str(e),
                "agent": agent.name,
                "context_id": conversation_id,
            }

    async def switch_agent(
        self,
        conversation_id: str,
        target_agent: str,
        reason: str = "User request",
    ) -> dict[str, Any]:
        """Switch to a different agent.

        Args:
            conversation_id: Conversation identifier
            target_agent: Target agent name
            reason: Reason for switch

        Returns:
            Status dictionary
        """
        context = await self.context_manager.get_context(conversation_id)

        # Check if agent exists
        agent = self.router.get_agent(target_agent)
        if agent is None:
            return {
                "success": False,
                "error": f"Agent '{target_agent}' not found",
                "available_agents": self.router.list_agents(),
            }

        # Record switch
        context.add_agent_switch(
            from_agent=context.current_agent,
            to_agent=target_agent,
            reason=reason,
        )

        await self.context_manager.update_context(conversation_id, context)

        return {
            "success": True,
            "from_agent": context.current_agent,
            "to_agent": target_agent,
            "reason": reason,
        }

    async def handle_handoff(
        self,
        conversation_id: str,
        handoff: AgentHandoff,
    ) -> dict[str, Any]:
        """Handle agent handoff request.

        Args:
            conversation_id: Conversation identifier
            handoff: Handoff request

        Returns:
            Result dictionary
        """
        context = await self.context_manager.get_context(conversation_id)

        # Verify target agent exists
        target_agent = self.router.get_agent(handoff.to_agent)
        if target_agent is None:
            return {
                "success": False,
                "error": f"Target agent '{handoff.to_agent}' not found",
            }

        # Update context
        context.add_agent_switch(
            from_agent=handoff.from_agent,
            to_agent=handoff.to_agent,
            reason=handoff.reason,
        )

        # Optionally clear history
        if not handoff.preserve_history:
            context.conversation_history = []

        # Add handoff context to shared memory
        context.shared_memory["last_handoff"] = handoff.context

        await self.context_manager.update_context(conversation_id, context)

        return {
            "success": True,
            "from_agent": handoff.from_agent,
            "to_agent": handoff.to_agent,
        }

    def enable_auto_routing(self) -> None:
        """Enable automatic agent routing based on intent."""
        self._auto_routing_enabled = True
        logger.info("Auto-routing enabled")

    def disable_auto_routing(self) -> None:
        """Disable automatic agent routing."""
        self._auto_routing_enabled = False
        logger.info("Auto-routing disabled")

    def is_auto_routing_enabled(self) -> bool:
        """Check if auto-routing is enabled.

        Returns:
            True if auto-routing is enabled
        """
        return self._auto_routing_enabled

    async def get_conversation_history(
        self,
        conversation_id: str,
        limit: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """Get conversation history.

        Args:
            conversation_id: Conversation identifier
            limit: Optional limit on messages

        Returns:
            List of messages
        """
        context = await self.context_manager.get_context(conversation_id)

        if limit:
            return context.get_recent_messages(limit)

        return context.conversation_history

    async def get_agent_history(self, conversation_id: str) -> list[dict[str, Any]]:
        """Get agent switching history.

        Args:
            conversation_id: Conversation identifier

        Returns:
            List of agent switches
        """
        context = await self.context_manager.get_context(conversation_id)
        return context.agent_history

    async def clear_conversation(self, conversation_id: str) -> None:
        """Clear conversation history.

        Args:
            conversation_id: Conversation identifier
        """
        await self.context_manager.delete_context(conversation_id)
        logger.info(f"Cleared conversation: {conversation_id}")

    def list_agents(self) -> list[dict[str, Any]]:
        """List all available agents.

        Returns:
            List of agent information
        """
        agents = []
        for agent_name in self.router._agents:
            agent = self.router.get_agent(agent_name)
            if agent:
                agents.append(agent.get_info())
        return agents
