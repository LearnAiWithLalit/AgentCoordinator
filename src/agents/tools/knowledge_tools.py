"""Knowledge-oriented tools for the Chat Agent."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class KnowledgeTools:
    """Knowledge retrieval tools available to the Chat Agent.

    These tools provide information-lookup capabilities without
    requiring file-system access.
    """

    # ------------------------------------------------------------------
    # Tool registry helper
    # ------------------------------------------------------------------

    @classmethod
    def get_tool_definitions(cls) -> list[dict[str, Any]]:
        """Return tool definitions in the standard schema.

        Returns:
            List of tool definition dicts
        """
        return [
            {
                "name": "lookup_fact",
                "description": (
                    "Look up a factual topic. Returns a concise summary from the "
                    "built-in knowledge base."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "Topic or question to look up",
                        },
                    },
                    "required": ["topic"],
                },
            },
            {
                "name": "explain_concept",
                "description": (
                    "Provide a detailed explanation of a concept, including examples "
                    "and analogies."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "concept": {
                            "type": "string",
                            "description": "Concept to explain in depth",
                        },
                        "level": {
                            "type": "string",
                            "enum": ["beginner", "intermediate", "advanced"],
                            "description": "Audience level for the explanation",
                        },
                    },
                    "required": ["concept"],
                },
            },
            {
                "name": "search_web",
                "description": (
                    "Perform a web search for up-to-date information. "
                    "Only available when an internet search tool is configured."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query",
                        },
                    },
                    "required": ["query"],
                },
            },
        ]

    # ------------------------------------------------------------------
    # Tool implementations
    # ------------------------------------------------------------------

    @staticmethod
    async def lookup_fact(topic: str) -> str:
        """Look up a topic in the knowledge base.

        Currently returns a prompt-engineering stub that tells the LLM to
        answer from its own knowledge. A future version can integrate a
        real vector-store or retrieval backend.

        Args:
            topic: Topic or question

        Returns:
            Knowledge string (or a structured prompt for the LLM)
        """
        logger.debug("lookup_fact called: %s", topic)
        return (
            f"[Knowledge Lookup] Topic: {topic}\n\n"
            "Please provide a concise, accurate answer from your training data. "
            "If the information may be outdated, note the cutoff date."
        )

    @staticmethod
    async def explain_concept(concept: str, level: str = "intermediate") -> str:
        """Generate a detailed explanation of a concept.

        Args:
            concept: The concept to explain
            level: beginner / intermediate / advanced

        Returns:
            Structured explanation prompt
        """
        logger.debug("explain_concept called: %s (level=%s)", concept, level)
        depth_map = {
            "beginner": "simple language and everyday analogies",
            "intermediate": "moderate detail with some technical terminology",
            "advanced": "deep technical detail, formal definitions, and edge cases",
        }
        depth_instruction = depth_map.get(level, depth_map["intermediate"])
        return (
            f"[Concept Explanation] Concept: {concept}\n"
            f"Audience level: {level}\n\n"
            f"Provide a comprehensive explanation using {depth_instruction}.\n"
            "Structure the response with:\n"
            "1. A one-sentence summary\n"
            "2. A detailed explanation\n"
            "3. A concrete example\n"
            "4. Common misconceptions (if any)"
        )

    @staticmethod
    async def search_web(query: str) -> str:
        """Placeholder for web-search integration.

        Args:
            query: Search query

        Returns:
            Status string
        """
        logger.debug("search_web called: %s", query)
        return (
            f"[Web Search] Query: {query}\n\n"
            "Web search is not currently configured. "
            "Please answer from your training data and note that the "
            "information may not reflect the very latest developments."
        )

    # ------------------------------------------------------------------
    # Dispatcher
    # ------------------------------------------------------------------

    async def dispatch(self, tool_name: str, args: dict[str, Any]) -> str:
        """Dispatch a tool call by name.

        Args:
            tool_name: Name of the tool to call
            args: Tool arguments

        Returns:
            Tool output string

        Raises:
            ValueError: If tool is unknown
        """
        dispatch_map = {
            "lookup_fact": self.lookup_fact,
            "explain_concept": self.explain_concept,
            "search_web": self.search_web,
        }
        handler = dispatch_map.get(tool_name)
        if handler is None:
            raise ValueError(f"Unknown knowledge tool: {tool_name}")
        return await handler(**args)
