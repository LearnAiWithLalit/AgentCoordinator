"""File change tracking and history management."""

import json
import logging
from datetime import datetime
from typing import Any, Optional

from .database import Database

logger = logging.getLogger(__name__)


class FileTracker:
    """Track file operations and maintain edit history."""

    def __init__(self, database: Database):
        """Initialize file tracker.

        Args:
            database: Database instance
        """
        self.db = database

    async def track_file_operation(
        self,
        file_path: str,
        action: str,
        conversation_id: Optional[str] = None,
        agent: Optional[str] = None,
        diff: Optional[str] = None,
    ) -> int:
        """Track a file operation.

        Args:
            file_path: Path to the file
            action: Action performed (read, write, edit, delete, create)
            conversation_id: Optional conversation ID
            agent: Agent that performed the action
            diff: Optional diff/content

        Returns:
            Operation ID
        """
        timestamp = datetime.now().isoformat()

        cursor = await self.db.execute(
            """
            INSERT INTO files_edited (conversation_id, file_path, timestamp, action, diff, agent)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (conversation_id, file_path, timestamp, action, diff, agent),
        )

        logger.debug(f"Tracked {action} on {file_path} by {agent}")
        return cursor.lastrowid

    async def get_file_history(
        self, file_path: str, limit: Optional[int] = None
    ) -> list[dict[str, Any]]:
        """Get edit history for a file.

        Args:
            file_path: File path
            limit: Optional limit on results

        Returns:
            List of edit records
        """
        query = """
            SELECT * FROM files_edited
            WHERE file_path = ?
            ORDER BY timestamp DESC
        """
        if limit:
            query += f" LIMIT {limit}"

        rows = await self.db.fetch_all(query, (file_path,))

        return [
            {
                "id": row["id"],
                "conversation_id": row["conversation_id"],
                "file_path": row["file_path"],
                "timestamp": row["timestamp"],
                "action": row["action"],
                "diff": row["diff"],
                "agent": row["agent"],
            }
            for row in rows
        ]

    async def get_files_by_agent(
        self, agent: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        """Get files edited by an agent.

        Args:
            agent: Agent name
            limit: Maximum results

        Returns:
            List of file operations
        """
        rows = await self.db.fetch_all(
            """
            SELECT * FROM files_edited
            WHERE agent = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (agent, limit),
        )

        return [
            {
                "id": row["id"],
                "conversation_id": row["conversation_id"],
                "file_path": row["file_path"],
                "timestamp": row["timestamp"],
                "action": row["action"],
                "diff": row["diff"],
                "agent": row["agent"],
            }
            for row in rows
        ]

    async def get_files_by_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        """Get files edited in a conversation.

        Args:
            conversation_id: Conversation ID

        Returns:
            List of file operations
        """
        rows = await self.db.fetch_all(
            """
            SELECT * FROM files_edited
            WHERE conversation_id = ?
            ORDER BY timestamp ASC
            """,
            (conversation_id,),
        )

        return [
            {
                "id": row["id"],
                "conversation_id": row["conversation_id"],
                "file_path": row["file_path"],
                "timestamp": row["timestamp"],
                "action": row["action"],
                "diff": row["diff"],
                "agent": row["agent"],
            }
            for row in rows
        ]

    async def get_most_edited_files(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get most frequently edited files.

        Args:
            limit: Maximum results

        Returns:
            List of files with edit counts
        """
        rows = await self.db.fetch_all(
            """
            SELECT file_path, COUNT(*) as edit_count, MAX(timestamp) as last_edited
            FROM files_edited
            WHERE action IN ('write', 'edit', 'create')
            GROUP BY file_path
            ORDER BY edit_count DESC
            LIMIT ?
            """,
            (limit,),
        )

        return [
            {
                "file_path": row["file_path"],
                "edit_count": row["edit_count"],
                "last_edited": row["last_edited"],
            }
            for row in rows
        ]

    async def get_recent_file_operations(
        self, limit: int = 50, action: Optional[str] = None
    ) -> list[dict[str, Any]]:
        """Get recent file operations.

        Args:
            limit: Maximum results
            action: Optional filter by action type

        Returns:
            List of file operations
        """
        query = "SELECT * FROM files_edited"
        params = []

        if action:
            query += " WHERE action = ?"
            params.append(action)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        rows = await self.db.fetch_all(query, tuple(params))

        return [
            {
                "id": row["id"],
                "conversation_id": row["conversation_id"],
                "file_path": row["file_path"],
                "timestamp": row["timestamp"],
                "action": row["action"],
                "diff": row["diff"],
                "agent": row["agent"],
            }
            for row in rows
        ]

    async def get_file_blame(self, file_path: str) -> dict[str, Any]:
        """Get blame information for a file (which agents modified it).

        Args:
            file_path: File path

        Returns:
            Blame information
        """
        rows = await self.db.fetch_all(
            """
            SELECT agent, COUNT(*) as edit_count, MAX(timestamp) as last_edit
            FROM files_edited
            WHERE file_path = ? AND action IN ('write', 'edit', 'create')
            GROUP BY agent
            ORDER BY edit_count DESC
            """,
            (file_path,),
        )

        return {
            "file_path": file_path,
            "editors": [
                {
                    "agent": row["agent"],
                    "edit_count": row["edit_count"],
                    "last_edit": row["last_edit"],
                }
                for row in rows
            ],
        }

    async def get_modification_patterns(self) -> dict[str, Any]:
        """Analyze file modification patterns.

        Returns:
            Pattern analysis
        """
        # Operations by action type
        rows = await self.db.fetch_all(
            """
            SELECT action, COUNT(*) as count
            FROM files_edited
            GROUP BY action
            """
        )
        by_action = {row["action"]: row["count"] for row in rows}

        # Operations by agent
        rows = await self.db.fetch_all(
            """
            SELECT agent, COUNT(*) as count
            FROM files_edited
            GROUP BY agent
            ORDER BY count DESC
            """
        )
        by_agent = {row["agent"]: row["count"] for row in rows}

        # Operations by hour of day
        rows = await self.db.fetch_all(
            """
            SELECT strftime('%H', timestamp) as hour, COUNT(*) as count
            FROM files_edited
            GROUP BY hour
            ORDER BY hour
            """
        )
        by_hour = {int(row["hour"]): row["count"] for row in rows}

        return {
            "by_action": by_action,
            "by_agent": by_agent,
            "by_hour": by_hour,
        }

    async def cleanup_old_history(self, days_old: int = 365) -> int:
        """Clean up old file history.

        Args:
            days_old: Delete history older than this many days

        Returns:
            Number of records deleted
        """
        cutoff_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        cutoff_date = cutoff_date.replace(day=cutoff_date.day - days_old)
        cutoff_str = cutoff_date.isoformat()

        cursor = await self.db.execute(
            "DELETE FROM files_edited WHERE timestamp < ?", (cutoff_str,)
        )

        deleted = cursor.rowcount
        logger.info(f"Cleaned up {deleted} old file history records")
        return deleted

    async def get_stats(self) -> dict[str, Any]:
        """Get file tracking statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Total operations
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM files_edited")
        stats["total_operations"] = row["count"] if row else 0

        # Unique files
        row = await self.db.fetch_one(
            "SELECT COUNT(DISTINCT file_path) as count FROM files_edited"
        )
        stats["unique_files"] = row["count"] if row else 0

        # Operations by action
        rows = await self.db.fetch_all(
            """
            SELECT action, COUNT(*) as count
            FROM files_edited
            GROUP BY action
            """
        )
        stats["by_action"] = {row["action"]: row["count"] for row in rows}

        return stats
