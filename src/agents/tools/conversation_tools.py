"""Conversation management tools for the Chat Agent."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ConversationTools:
    """Tools for managing and reflecting on the ongoing conversation.

    Unlike knowledge or utility tools these require access to the live
    conversation history, so they receive it as a constructor argument.
    """

    def __init__(self, conversation_history: list[dict[str, Any]]) -> None:
        """Initialise with a reference to the conversation history list.

        Args:
            conversation_history: Mutable list of message dicts
                (role, content, agent, timestamp, …)
        """
        self._history = conversation_history

    # ------------------------------------------------------------------
    # Tool definitions
    # ------------------------------------------------------------------

    @classmethod
    def get_tool_definitions(cls) -> list[dict[str, Any]]:
        """Return Anthropic-style tool definitions."""
        return [
            {
                "name": "summarize_conversation",
                "description": (
                    "Produce a concise bullet-point summary of the current conversation."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "last_n": {
                            "type": "integer",
                            "description": "Number of recent messages to summarise (0 = all)",
                        },
                    },
                },
            },
            {
                "name": "list_topics",
                "description": "List the main topics that have been discussed so far.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
            {
                "name": "change_subject",
                "description": (
                    "Generate a polite transition phrase to move to a new topic."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "new_topic": {
                            "type": "string",
                            "description": "Topic to transition to",
                        },
                    },
                    "required": ["new_topic"],
                },
            },
        ]

    # ------------------------------------------------------------------
    # Implementations
    # ------------------------------------------------------------------

    async def summarize_conversation(self, last_n: int = 0) -> str:
        """Summarise the conversation history.

        Args:
            last_n: Number of recent messages to include (0 = all)

        Returns:
            Summary string
        """
        messages = self._history if last_n == 0 else self._history[-last_n:]
        if not messages:
            return "No conversation history yet."

        lines = ["Conversation summary:"]
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            preview = content[:120] + "…" if len(content) > 120 else content
            lines.append(f"- [{role.upper()}] {preview}")

        return "\n".join(lines)

    async def list_topics(self) -> str:
        """Return a heuristic list of topics from user messages.

        The LLM will refine this into a proper topic list.

        Returns:
            Prompt string asking the LLM to list topics
        """
        user_messages = [
            m.get("content", "")
            for m in self._history
            if m.get("role") == "user"
        ]
        if not user_messages:
            return "No user messages found; no topics identified yet."

        joined = "\n".join(f"- {m[:200]}" for m in user_messages[-20:])
        return (
            "[Topic Extraction]\n"
            "Based on the following user messages, list the 3-7 main topics "
            "discussed in this conversation as a concise bulleted list:\n\n"
            + joined
        )

    @staticmethod
    async def change_subject(new_topic: str) -> str:
        """Generate a topic-transition phrase.

        Args:
            new_topic: The topic to transition to

        Returns:
            Transition phrase
        """
        return (
            f"[Topic Transition]\n"
            f"Generate a natural, friendly one-sentence transition to shift the "
            f"conversation toward: {new_topic}"
        )

    # ------------------------------------------------------------------
    # Collaboration wrappers (populated by ChatAgent at runtime)
    # ------------------------------------------------------------------

    async def ask_code_agent(
        self, question: str, collaboration_fn: Any = None
    ) -> str:
        """Delegate a question to the code agent.

        Args:
            question: The question or task for the code agent
            collaboration_fn: Async callable that performs the delegation

        Returns:
            Response from code agent
        """
        if collaboration_fn is None:
            return (
                "[ask_code_agent] Code agent collaboration is not configured. "
                "Please switch to code mode for coding tasks."
            )
        try:
            result = await collaboration_fn(question)
            return str(result)
        except Exception as exc:
            logger.warning("Code agent collaboration failed: %s", exc)
            return f"[ask_code_agent] Delegation failed: {exc}"

    async def remember(
        self, fact: str, memory_fn: Any = None
    ) -> str:
        """Store a fact via the memory agent.

        Args:
            fact: Fact to remember
            memory_fn: Async callable for memory storage

        Returns:
            Confirmation string
        """
        if memory_fn is None:
            return (
                f"[remember] Memory agent not available. "
                f"Note: '{fact}' (kept in session only)."
            )
        try:
            await memory_fn(fact)
            return f"Remembered: {fact}"
        except Exception as exc:
            return f"[remember] Failed to store: {exc}"

    async def recall(
        self, query: str, recall_fn: Any = None
    ) -> str:
        """Retrieve information from memory agent.

        Args:
            query: What to retrieve
            recall_fn: Async callable for memory retrieval

        Returns:
            Retrieved information
        """
        if recall_fn is None:
            return (
                "[recall] Memory agent not available. "
                "No persistent memory in this session."
            )
        try:
            result = await recall_fn(query)
            return str(result)
        except Exception as exc:
            return f"[recall] Retrieval failed: {exc}"

    # ------------------------------------------------------------------
    # Dispatcher
    # ------------------------------------------------------------------

    async def dispatch(self, tool_name: str, args: dict[str, Any]) -> str:
        """Dispatch a tool call by name.

        Args:
            tool_name: Tool name
            args: Tool arguments

        Returns:
            Tool output
        """
        dispatch_map = {
            "summarize_conversation": self.summarize_conversation,
            "list_topics": self.list_topics,
            "change_subject": self.change_subject,
        }
        handler = dispatch_map.get(tool_name)
        if handler is None:
            raise ValueError(f"Unknown conversation tool: {tool_name}")
        return await handler(**args)
