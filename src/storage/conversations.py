"""Conversation persistence and management."""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from .database import Database

logger = logging.getLogger(__name__)


class ConversationStore:
    """Store and retrieve conversations and messages."""

    def __init__(self, database: Database):
        """Initialize conversation store.

        Args:
            database: Database instance
        """
        self.db = database

    async def create_conversation(
        self,
        conversation_id: Optional[str] = None,
        active_agent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> str:
        """Create a new conversation.

        Args:
            conversation_id: Optional conversation ID (generates if not provided)
            active_agent: Active agent name
            metadata: Additional metadata

        Returns:
            Conversation ID
        """
        conv_id = conversation_id or str(uuid4())
        started_at = datetime.now().isoformat()

        await self.db.execute(
            """
            INSERT INTO conversations (id, started_at, active_agent, metadata)
            VALUES (?, ?, ?, ?)
            """,
            (conv_id, started_at, active_agent, json.dumps(metadata or {})),
        )

        logger.info(f"Created conversation {conv_id}")
        return conv_id

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        agent: Optional[str] = None,
        tokens: int = 0,
        cost: float = 0.0,
        metadata: Optional[dict[str, Any]] = None,
    ) -> str:
        """Add a message to a conversation.

        Args:
            conversation_id: Conversation ID
            role: Message role (user, assistant, system)
            content: Message content
            agent: Agent that produced the message
            tokens: Token count
            cost: Message cost
            metadata: Additional metadata

        Returns:
            Message ID
        """
        message_id = str(uuid4())
        timestamp = datetime.now().isoformat()

        await self.db.execute(
            """
            INSERT INTO messages (id, conversation_id, timestamp, role, agent, content, tokens, cost, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                message_id,
                conversation_id,
                timestamp,
                role,
                agent,
                content,
                tokens,
                cost,
                json.dumps(metadata or {}),
            ),
        )

        # Update conversation totals
        await self.db.execute(
            """
            UPDATE conversations
            SET total_turns = total_turns + 1,
                total_tokens = total_tokens + ?,
                total_cost = total_cost + ?
            WHERE id = ?
            """,
            (tokens, cost, conversation_id),
        )

        # Update full-text search
        await self.db.execute(
            "INSERT INTO messages_fts(rowid, content) SELECT rowid, content FROM messages WHERE id = ?",
            (message_id,),
        )

        return message_id

    async def end_conversation(
        self, conversation_id: str, summary: Optional[str] = None
    ) -> None:
        """Mark a conversation as ended.

        Args:
            conversation_id: Conversation ID
            summary: Optional conversation summary
        """
        ended_at = datetime.now().isoformat()
        metadata_update = {}
        if summary:
            metadata_update["summary"] = summary

        await self.db.execute(
            """
            UPDATE conversations
            SET ended_at = ?,
                metadata = json_patch(metadata, ?)
            WHERE id = ?
            """,
            (ended_at, json.dumps(metadata_update), conversation_id),
        )

        logger.info(f"Ended conversation {conversation_id}")

    async def get_conversation(self, conversation_id: str) -> Optional[dict[str, Any]]:
        """Get conversation by ID.

        Args:
            conversation_id: Conversation ID

        Returns:
            Conversation dict or None
        """
        row = await self.db.fetch_one(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        )

        if not row:
            return None

        return {
            "id": row["id"],
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
            "total_turns": row["total_turns"],
            "total_tokens": row["total_tokens"],
            "total_cost": row["total_cost"],
            "active_agent": row["active_agent"],
            "metadata": json.loads(row["metadata"]),
        }

    async def get_messages(
        self, conversation_id: str, limit: Optional[int] = None
    ) -> list[dict[str, Any]]:
        """Get messages for a conversation.

        Args:
            conversation_id: Conversation ID
            limit: Optional limit on number of messages

        Returns:
            List of message dicts
        """
        query = """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY timestamp ASC
        """
        if limit:
            query += f" LIMIT {limit}"

        rows = await self.db.fetch_all(query, (conversation_id,))

        return [
            {
                "id": row["id"],
                "conversation_id": row["conversation_id"],
                "timestamp": row["timestamp"],
                "role": row["role"],
                "agent": row["agent"],
                "content": row["content"],
                "tokens": row["tokens"],
                "cost": row["cost"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def get_recent_conversations(
        self, limit: int = 10, include_ended: bool = True
    ) -> list[dict[str, Any]]:
        """Get recent conversations.

        Args:
            limit: Maximum number of conversations
            include_ended: Include ended conversations

        Returns:
            List of conversation dicts
        """
        query = "SELECT * FROM conversations"
        if not include_ended:
            query += " WHERE ended_at IS NULL"
        query += " ORDER BY started_at DESC LIMIT ?"

        rows = await self.db.fetch_all(query, (limit,))

        return [
            {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "total_turns": row["total_turns"],
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "active_agent": row["active_agent"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def get_conversations_by_date(
        self, start_date: str, end_date: str
    ) -> list[dict[str, Any]]:
        """Get conversations within date range.

        Args:
            start_date: Start date (ISO format)
            end_date: End date (ISO format)

        Returns:
            List of conversation dicts
        """
        rows = await self.db.fetch_all(
            """
            SELECT * FROM conversations
            WHERE started_at BETWEEN ? AND ?
            ORDER BY started_at DESC
            """,
            (start_date, end_date),
        )

        return [
            {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "total_turns": row["total_turns"],
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "active_agent": row["active_agent"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def get_conversations_by_agent(
        self, agent: str, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get conversations by agent.

        Args:
            agent: Agent name
            limit: Maximum number of conversations

        Returns:
            List of conversation dicts
        """
        rows = await self.db.fetch_all(
            """
            SELECT * FROM conversations
            WHERE active_agent = ?
            ORDER BY started_at DESC
            LIMIT ?
            """,
            (agent, limit),
        )

        return [
            {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "total_turns": row["total_turns"],
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "active_agent": row["active_agent"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def search_conversations(
        self, query: str, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search conversations by content.

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching conversations with snippets
        """
        rows = await self.db.fetch_all(
            """
            SELECT DISTINCT c.*, m.content as snippet
            FROM conversations c
            JOIN messages m ON c.id = m.conversation_id
            JOIN messages_fts ON messages_fts.rowid = m.rowid
            WHERE messages_fts MATCH ?
            ORDER BY c.started_at DESC
            LIMIT ?
            """,
            (query, limit),
        )

        return [
            {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "total_turns": row["total_turns"],
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "active_agent": row["active_agent"],
                "metadata": json.loads(row["metadata"]),
                "snippet": row["snippet"][:200] + "..."
                if len(row["snippet"]) > 200
                else row["snippet"],
            }
            for row in rows
        ]

    async def delete_conversation(self, conversation_id: str) -> None:
        """Delete a conversation and all its messages.

        Args:
            conversation_id: Conversation ID
        """
        await self.db.execute(
            "DELETE FROM conversations WHERE id = ?", (conversation_id,)
        )
        logger.info(f"Deleted conversation {conversation_id}")

    async def archive_old_conversations(
        self, days_old: int, archive_db_path: str
    ) -> int:
        """Archive conversations older than specified days.

        Args:
            days_old: Age threshold in days
            archive_db_path: Path to archive database

        Returns:
            Number of conversations archived
        """
        # This would copy old conversations to archive DB and delete from main DB
        # Implementation would use ATTACH DATABASE and INSERT INTO ... SELECT
        logger.warning("Archive functionality not yet implemented")
        return 0

    async def export_conversation_to_markdown(
        self, conversation_id: str
    ) -> Optional[str]:
        """Export conversation to markdown format.

        Args:
            conversation_id: Conversation ID

        Returns:
            Markdown string or None
        """
        conv = await self.get_conversation(conversation_id)
        if not conv:
            return None

        messages = await self.get_messages(conversation_id)

        md = f"# Conversation {conversation_id}\n\n"
        md += f"**Started:** {conv['started_at']}\n"
        if conv["ended_at"]:
            md += f"**Ended:** {conv['ended_at']}\n"
        md += f"**Agent:** {conv['active_agent']}\n"
        md += f"**Turns:** {conv['total_turns']}\n"
        md += f"**Tokens:** {conv['total_tokens']}\n"
        md += f"**Cost:** ${conv['total_cost']:.4f}\n\n"
        md += "---\n\n"

        for msg in messages:
            role_emoji = {"user": "👤", "assistant": "🤖", "system": "⚙️"}.get(
                msg["role"], "📝"
            )
            md += f"## {role_emoji} {msg['role'].title()}"
            if msg["agent"]:
                md += f" ({msg['agent']})"
            md += f"\n\n**Time:** {msg['timestamp']}\n\n"
            md += f"{msg['content']}\n\n"
            if msg["tokens"] > 0:
                md += f"*Tokens: {msg['tokens']}, Cost: ${msg['cost']:.4f}*\n\n"
            md += "---\n\n"

        return md

    async def export_conversation_to_json(
        self, conversation_id: str
    ) -> Optional[dict[str, Any]]:
        """Export conversation to JSON format.

        Args:
            conversation_id: Conversation ID

        Returns:
            JSON dict or None
        """
        conv = await self.get_conversation(conversation_id)
        if not conv:
            return None

        messages = await self.get_messages(conversation_id)

        return {
            "conversation": conv,
            "messages": messages,
            "export_timestamp": datetime.now().isoformat(),
        }

    async def get_stats(self) -> dict[str, Any]:
        """Get conversation statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Total conversations
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM conversations")
        stats["total_conversations"] = row["count"] if row else 0

        # Active conversations
        row = await self.db.fetch_one(
            "SELECT COUNT(*) as count FROM conversations WHERE ended_at IS NULL"
        )
        stats["active_conversations"] = row["count"] if row else 0

        # Total messages
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM messages")
        stats["total_messages"] = row["count"] if row else 0

        # Total tokens and cost
        row = await self.db.fetch_one(
            "SELECT SUM(total_tokens) as tokens, SUM(total_cost) as cost FROM conversations"
        )
        if row and row["tokens"]:
            stats["total_tokens"] = row["tokens"]
            stats["total_cost"] = row["cost"]
        else:
            stats["total_tokens"] = 0
            stats["total_cost"] = 0.0

        # Conversations by agent
        rows = await self.db.fetch_all(
            """
            SELECT active_agent, COUNT(*) as count
            FROM conversations
            GROUP BY active_agent
            ORDER BY count DESC
            """
        )
        stats["by_agent"] = {row["active_agent"]: row["count"] for row in rows}

        return stats
