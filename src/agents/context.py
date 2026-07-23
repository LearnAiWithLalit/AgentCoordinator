"""Context management for agent conversations."""

import asyncio
import json
from pathlib import Path
from typing import Any, Optional

from .base import AgentContext


class ContextManager:
    """Manages conversation contexts with persistence."""

    def __init__(self, storage_dir: Optional[Path] = None):
        """Initialize context manager.

        Args:
            storage_dir: Directory for context persistence
        """
        self.storage_dir = storage_dir or Path.home() / ".aider" / "contexts"
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self._contexts: dict[str, AgentContext] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    async def get_context(self, conversation_id: str) -> AgentContext:
        """Get or create context for conversation.

        Args:
            conversation_id: Conversation identifier

        Returns:
            AgentContext instance
        """
        if conversation_id not in self._locks:
            self._locks[conversation_id] = asyncio.Lock()

        async with self._locks[conversation_id]:
            if conversation_id not in self._contexts:
                # Try loading from disk
                context = await self._load_context(conversation_id)
                if context is None:
                    # Create new context
                    context = AgentContext(conversation_id=conversation_id)
                self._contexts[conversation_id] = context

            return self._contexts[conversation_id]

    async def update_context(
        self, conversation_id: str, context: AgentContext
    ) -> None:
        """Update and persist context.

        Args:
            conversation_id: Conversation identifier
            context: Updated context
        """
        if conversation_id not in self._locks:
            self._locks[conversation_id] = asyncio.Lock()

        async with self._locks[conversation_id]:
            self._contexts[conversation_id] = context
            await self._save_context(context)

    async def delete_context(self, conversation_id: str) -> None:
        """Delete context and its persistence.

        Args:
            conversation_id: Conversation identifier
        """
        if conversation_id not in self._locks:
            self._locks[conversation_id] = asyncio.Lock()

        async with self._locks[conversation_id]:
            # Remove from memory
            self._contexts.pop(conversation_id, None)

            # Remove from disk
            context_file = self.storage_dir / f"{conversation_id}.json"
            if context_file.exists():
                context_file.unlink()

    async def list_contexts(self) -> list[dict[str, Any]]:
        """List all stored contexts.

        Returns:
            List of context summaries
        """
        contexts = []

        # Check disk storage
        for context_file in self.storage_dir.glob("*.json"):
            try:
                with open(context_file, "r") as f:
                    data = json.load(f)
                    contexts.append(
                        {
                            "conversation_id": data["conversation_id"],
                            "current_agent": data["current_agent"],
                            "message_count": len(data.get("conversation_history", [])),
                            "created_at": data.get("created_at"),
                            "updated_at": data.get("updated_at"),
                        }
                    )
            except Exception:
                continue

        return contexts

    async def prune_context(
        self, conversation_id: str, max_messages: int = 100
    ) -> None:
        """Prune context history for token management.

        Args:
            conversation_id: Conversation identifier
            max_messages: Maximum messages to retain
        """
        context = await self.get_context(conversation_id)
        context.prune_history(max_messages)
        await self.update_context(conversation_id, context)

    async def _load_context(self, conversation_id: str) -> Optional[AgentContext]:
        """Load context from disk.

        Args:
            conversation_id: Conversation identifier

        Returns:
            AgentContext if found, None otherwise
        """
        context_file = self.storage_dir / f"{conversation_id}.json"

        if not context_file.exists():
            return None

        try:
            with open(context_file, "r") as f:
                data = json.load(f)
                return AgentContext.from_dict(data)
        except Exception as e:
            print(f"Warning: Failed to load context {conversation_id}: {e}")
            return None

    async def _save_context(self, context: AgentContext) -> None:
        """Save context to disk.

        Args:
            context: Context to save
        """
        context_file = self.storage_dir / f"{context.conversation_id}.json"

        try:
            with open(context_file, "w") as f:
                json.dump(context.to_dict(), f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save context: {e}")


class ContextPruner:
    """Utilities for context pruning and optimization."""

    @staticmethod
    def estimate_tokens(messages: list[dict[str, Any]]) -> int:
        """Estimate token count for messages.

        Args:
            messages: List of message dicts

        Returns:
            Estimated token count
        """
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        # Rough estimate: 1 token ≈ 4 characters
        return total_chars // 4

    @staticmethod
    def prune_by_token_limit(
        messages: list[dict[str, Any]], max_tokens: int = 4000
    ) -> list[dict[str, Any]]:
        """Prune messages to fit within token limit.

        Args:
            messages: List of message dicts
            max_tokens: Maximum tokens allowed

        Returns:
            Pruned message list
        """
        # Always keep system messages
        system_messages = [msg for msg in messages if msg["role"] == "system"]

        # Get non-system messages in reverse order
        other_messages = [msg for msg in messages if msg["role"] != "system"]
        other_messages.reverse()

        # Add messages until we hit the limit
        selected = []
        current_tokens = ContextPruner.estimate_tokens(system_messages)

        for msg in other_messages:
            msg_tokens = ContextPruner.estimate_tokens([msg])
            if current_tokens + msg_tokens > max_tokens:
                break
            selected.append(msg)
            current_tokens += msg_tokens

        # Restore original order
        selected.reverse()

        return system_messages + selected

    @staticmethod
    def summarize_context(
        messages: list[dict[str, Any]], keep_recent: int = 5
    ) -> tuple[str, list[dict[str, Any]]]:
        """Create summary of old messages and keep recent ones.

        Args:
            messages: List of message dicts
            keep_recent: Number of recent messages to keep

        Returns:
            Tuple of (summary, recent_messages)
        """
        if len(messages) <= keep_recent:
            return "", messages

        old_messages = messages[:-keep_recent]
        recent_messages = messages[-keep_recent:]

        # Create simple summary
        summary_parts = []
        for msg in old_messages:
            role = msg["role"]
            content = msg.get("content", "")[:100]  # First 100 chars
            summary_parts.append(f"{role}: {content}...")

        summary = "\n".join(summary_parts)

        return summary, recent_messages
