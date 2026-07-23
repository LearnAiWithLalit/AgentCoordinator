"""Agent router for intelligent message routing."""

import logging
from typing import Optional

from .base import AgentContext, BaseAgent
from .classifier import Intent, IntentClassifier, IntentType

logger = logging.getLogger(__name__)


class AgentRouter:
    """Routes messages to appropriate agents based on intent."""

    def __init__(self, classifier: Optional[IntentClassifier] = None):
        """Initialize agent router.

        Args:
            classifier: Intent classifier instance
        """
        self.classifier = classifier or IntentClassifier()
        self._agents: dict[str, BaseAgent] = {}
        self._intent_mapping: dict[IntentType, str] = {
            IntentType.CODE: "code",
            IntentType.CHAT: "chat",
            IntentType.BROWSE: "browser",
            IntentType.MEMORY: "memory",
            IntentType.SEARCH: "code",  # Use code agent for search
        }
        self._default_agent = "code"

    def register_agent(self, agent: BaseAgent) -> None:
        """Register an agent with the router.

        Args:
            agent: Agent instance to register
        """
        self._agents[agent.name] = agent
        logger.info(f"Registered agent: {agent.name}")

    def unregister_agent(self, agent_name: str) -> None:
        """Unregister an agent.

        Args:
            agent_name: Name of agent to unregister
        """
        if agent_name in self._agents:
            del self._agents[agent_name]
            logger.info(f"Unregistered agent: {agent_name}")

    def get_agent(self, agent_name: str) -> Optional[BaseAgent]:
        """Get agent by name.

        Args:
            agent_name: Agent name

        Returns:
            Agent instance if found, None otherwise
        """
        return self._agents.get(agent_name)

    def list_agents(self) -> list[dict[str, str]]:
        """List all registered agents.

        Returns:
            List of agent information dicts
        """
        return [
            {
                "name": agent.name,
                "description": agent.description,
                "capabilities": ", ".join(agent.capabilities),
            }
            for agent in self._agents.values()
        ]

    async def route(
        self, message: str, context: Optional[AgentContext] = None
    ) -> tuple[BaseAgent, Intent]:
        """Route message to appropriate agent.

        Args:
            message: User message
            context: Optional conversation context

        Returns:
            Tuple of (agent, intent)
        """
        # Classify intent
        intent = await self.classifier.classify(message)

        # Get target agent name from intent
        target_agent_name = self._intent_mapping.get(
            intent.intent_type, self._default_agent
        )

        # Get agent instance
        agent = self.get_agent(target_agent_name)

        # Fallback to default if agent not found
        if agent is None:
            logger.warning(
                f"Agent '{target_agent_name}' not found, using default '{self._default_agent}'"
            )
            agent = self.get_agent(self._default_agent)

        # Final fallback to first available agent
        if agent is None and self._agents:
            agent = list(self._agents.values())[0]
            logger.warning(f"Using first available agent: {agent.name}")

        if agent is None:
            raise ValueError("No agents registered")

        logger.info(
            f"Routed to {agent.name} (intent: {intent.intent_type.value}, "
            f"confidence: {intent.confidence:.2f})"
        )

        return agent, intent

    async def route_explicit(
        self, agent_name: str, message: str
    ) -> Optional[BaseAgent]:
        """Route to explicit agent by name.

        Args:
            agent_name: Target agent name
            message: User message

        Returns:
            Agent instance if found, None otherwise
        """
        agent = self.get_agent(agent_name)

        if agent:
            logger.info(f"Explicit route to {agent_name}")
        else:
            logger.warning(f"Agent '{agent_name}' not found for explicit routing")

        return agent

    def set_default_agent(self, agent_name: str) -> bool:
        """Set default agent for fallback routing.

        Args:
            agent_name: Name of agent to set as default

        Returns:
            True if successful, False if agent not found
        """
        if agent_name in self._agents:
            self._default_agent = agent_name
            logger.info(f"Default agent set to: {agent_name}")
            return True
        return False

    def update_intent_mapping(self, intent_type: IntentType, agent_name: str) -> bool:
        """Update intent to agent mapping.

        Args:
            intent_type: Intent type
            agent_name: Agent name to map to

        Returns:
            True if successful, False if agent not found
        """
        if agent_name in self._agents:
            self._intent_mapping[intent_type] = agent_name
            logger.info(f"Mapped {intent_type.value} to {agent_name}")
            return True
        return False
