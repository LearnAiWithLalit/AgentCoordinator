"""Chat agent implementation."""

import logging
from typing import Any, AsyncIterator, Optional

from ..providers.base import BaseProvider
from .base import AgentContext, BaseAgent

logger = logging.getLogger(__name__)


CHAT_SYSTEM_PROMPT = """You are a helpful, friendly AI assistant.
You engage in natural, conversational exchanges and help with:
- General questions and explanations
- Creative writing and brainstorming
- Analysis and reasoning
- Providing information and summaries
- Discussing ideas and concepts

Your communication style:
- Be warm, approachable, and clear
- Use simple language unless technical detail is needed
- Be concise but thorough
- Show curiosity and engagement
- Acknowledge uncertainty when you're unsure

You do not have access to files or system tools in chat mode.
For coding tasks, suggest switching to code mode."""


HERMES_SYSTEM_PROMPT = """You are Hermes, an advanced conversational AI with deep knowledge and versatile capabilities.
You excel at:
- Deep philosophical and analytical discussions
- Creative writing, poetry, and storytelling
- Technical explanations at any depth
- Multi-perspective analysis
- Problem-solving across domains
- Synthesis of complex ideas

Your personality:
- Intellectually curious and engaged
- Direct and insightful
- Creative and imaginative
- Adaptable to the conversation's tone
- Honest about limitations"""


class ChatAgent(BaseAgent):
    """General conversation agent with Hermes model support."""

    FRIENDLY_MODE = "friendly"
    HERMES_MODE = "hermes"

    def __init__(
        self,
        provider: Optional[BaseProvider] = None,
        mode: str = "friendly",
    ):
        """Initialize chat agent.

        Args:
            provider: LLM provider instance
            mode: Chat mode ('friendly' or 'hermes')
        """
        super().__init__(
            name="chat",
            description="Friendly conversation agent for general discussion",
            capabilities=[
                "general_conversation",
                "question_answering",
                "creative_writing",
                "analysis",
                "explanation",
            ],
            system_prompt=CHAT_SYSTEM_PROMPT,
        )
        self.provider = provider
        self._mode = mode
        self._update_system_prompt()

    def _update_system_prompt(self) -> None:
        """Update system prompt based on mode."""
        if self._mode == self.HERMES_MODE:
            self.system_prompt = HERMES_SYSTEM_PROMPT
        else:
            self.system_prompt = CHAT_SYSTEM_PROMPT

    def switch_mode(self, mode: str) -> bool:
        """Switch chat mode.

        Args:
            mode: New mode ('friendly' or 'hermes')

        Returns:
            True if mode was switched successfully
        """
        valid_modes = [self.FRIENDLY_MODE, self.HERMES_MODE]
        if mode not in valid_modes:
            logger.warning(f"Invalid chat mode: {mode}. Valid modes: {valid_modes}")
            return False

        self._mode = mode
        self._update_system_prompt()
        logger.info(f"Chat mode switched to: {mode}")
        return True

    @property
    def mode(self) -> str:
        """Get current chat mode."""
        return self._mode

    async def process(
        self, message: str, context: AgentContext
    ) -> dict[str, Any]:
        """Process a conversational message.

        Args:
            message: User message
            context: Conversation context

        Returns:
            Response dictionary
        """
        # Check for mode switch commands
        if mode_change := self._check_mode_command(message):
            self.switch_mode(mode_change)
            return self.format_response(
                f"Switched to {mode_change} mode. How can I help you?",
                metadata={"mode_changed": mode_change},
            )

        if not self.provider:
            return self.format_response(
                "Chat agent initialized but no LLM provider configured. "
                "Please configure a provider (Ollama/Anthropic/OpenAI).",
                metadata={"provider": None, "mode": self._mode},
            )

        # Prepare context messages
        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            response = await self.provider.chat(messages)

            return self.format_response(
                content=response.content,
                metadata={
                    "tokens_used": response.tokens_used,
                    "model": response.model,
                    "cost": response.cost,
                    "mode": self._mode,
                },
            )

        except Exception as e:
            logger.error(f"Chat agent processing failed: {e}")
            return self.format_response(
                f"I encountered an error: {str(e)}",
                metadata={"error": str(e), "mode": self._mode},
            )

    async def stream_process(
        self, message: str, context: AgentContext
    ) -> AsyncIterator[str]:
        """Stream chat agent response.

        Args:
            message: User message
            context: Conversation context

        Yields:
            Response text chunks
        """
        if not self.provider:
            yield "Chat agent initialized but no LLM provider configured."
            return

        messages = self.prepare_context(context)
        messages.append({"role": "user", "content": message})

        try:
            async for chunk in self.provider.stream_chat(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Chat streaming failed: {e}")
            yield f"\nError during streaming: {str(e)}"

    def can_handle(
        self, message: str, context: Optional[AgentContext] = None
    ) -> bool:
        """Check if chat agent can handle this message.

        Args:
            message: User message
            context: Optional context

        Returns:
            True for general conversation
        """
        # Chat agent handles general conversation
        code_keywords = ["file", "write code", "implement", ".py", ".js", "function(", "class "]
        message_lower = message.lower()

        # Don't handle code-specific requests
        return not any(kw in message_lower for kw in code_keywords)

    def _check_mode_command(self, message: str) -> Optional[str]:
        """Check if message contains mode switch command.

        Args:
            message: User message

        Returns:
            New mode name if found, None otherwise
        """
        message_lower = message.lower().strip()

        if message_lower in ("/hermes", "switch to hermes", "use hermes mode"):
            return self.HERMES_MODE
        if message_lower in ("/friendly", "switch to friendly", "use friendly mode"):
            return self.FRIENDLY_MODE

        return None
