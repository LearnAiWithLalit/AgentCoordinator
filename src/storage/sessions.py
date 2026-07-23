"""Session management and tracking."""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from .database import Database

logger = logging.getLogger(__name__)


class SessionStore:
    """Store and retrieve session information."""

    def __init__(self, database: Database):
        """Initialize session store.

        Args:
            database: Database instance
        """
        self.db = database
        self._current_session_id: Optional[str] = None

    async def create_session(
        self, session_id: Optional[str] = None, metadata: Optional[dict[str, Any]] = None
    ) -> str:
        """Create a new session.

        Args:
            session_id: Optional session ID
            metadata: Optional metadata

        Returns:
            Session ID
        """
        sess_id = session_id or str(uuid4())
        started_at = datetime.now().isoformat()

        await self.db.execute(
            """
            INSERT INTO sessions (id, started_at, metadata)
            VALUES (?, ?, ?)
            """,
            (sess_id, started_at, json.dumps(metadata or {})),
        )

        self._current_session_id = sess_id
        logger.info(f"Created session {sess_id}")
        return sess_id

    async def end_session(
        self, session_id: Optional[str] = None, metadata: Optional[dict[str, Any]] = None
    ) -> None:
        """End a session.

        Args:
            session_id: Session ID (uses current if not provided)
            metadata: Optional metadata to add
        """
        sess_id = session_id or self._current_session_id
        if not sess_id:
            logger.warning("No session to end")
            return

        ended_at = datetime.now().isoformat()

        if metadata:
            await self.db.execute(
                """
                UPDATE sessions
                SET ended_at = ?, metadata = json_patch(metadata, ?)
                WHERE id = ?
                """,
                (ended_at, json.dumps(metadata), sess_id),
            )
        else:
            await self.db.execute(
                "UPDATE sessions SET ended_at = ? WHERE id = ?", (ended_at, sess_id)
            )

        if sess_id == self._current_session_id:
            self._current_session_id = None

        logger.info(f"Ended session {sess_id}")

    async def update_session(
        self,
        session_id: Optional[str] = None,
        active_agents: Optional[list[str]] = None,
        tokens: Optional[int] = None,
        cost: Optional[float] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """Update session information.

        Args:
            session_id: Session ID (uses current if not provided)
            active_agents: List of active agents
            tokens: Token count to add
            cost: Cost to add
            metadata: Metadata to merge
        """
        sess_id = session_id or self._current_session_id
        if not sess_id:
            logger.warning("No session to update")
            return

        updates = []
        params = []

        if active_agents is not None:
            updates.append("active_agents = ?")
            params.append(json.dumps(active_agents))

        if tokens is not None:
            updates.append("total_tokens = total_tokens + ?")
            params.append(tokens)

        if cost is not None:
            updates.append("total_cost = total_cost + ?")
            params.append(cost)

        if metadata:
            updates.append("metadata = json_patch(metadata, ?)")
            params.append(json.dumps(metadata))

        if updates:
            query = f"UPDATE sessions SET {', '.join(updates)} WHERE id = ?"
            params.append(sess_id)
            await self.db.execute(query, tuple(params))

    async def get_current_session_id(self) -> Optional[str]:
        """Get current session ID.

        Returns:
            Session ID or None
        """
        return self._current_session_id

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """Get session by ID.

        Args:
            session_id: Session ID

        Returns:
            Session dict or None
        """
        row = await self.db.fetch_one(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        )

        if not row:
            return None

        return {
            "id": row["id"],
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
            "active_agents": json.loads(row["active_agents"]),
            "total_tokens": row["total_tokens"],
            "total_cost": row["total_cost"],
            "metadata": json.loads(row["metadata"]),
        }

    async def get_recent_sessions(
        self, limit: int = 10, include_ended: bool = True
    ) -> list[dict[str, Any]]:
        """Get recent sessions.

        Args:
            limit: Maximum number of sessions
            include_ended: Include ended sessions

        Returns:
            List of session dicts
        """
        query = "SELECT * FROM sessions"
        if not include_ended:
            query += " WHERE ended_at IS NULL"
        query += " ORDER BY started_at DESC LIMIT ?"

        rows = await self.db.fetch_all(query, (limit,))

        return [
            {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "active_agents": json.loads(row["active_agents"]),
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def get_active_session(self) -> Optional[dict[str, Any]]:
        """Get currently active session.

        Returns:
            Session dict or None
        """
        if self._current_session_id:
            return await self.get_session(self._current_session_id)

        # Look for most recent active session
        row = await self.db.fetch_one(
            """
            SELECT * FROM sessions
            WHERE ended_at IS NULL
            ORDER BY started_at DESC
            LIMIT 1
            """
        )

        if row:
            self._current_session_id = row["id"]
            return {
                "id": row["id"],
                "started_at": row["started_at"],
                "ended_at": row["ended_at"],
                "active_agents": json.loads(row["active_agents"]),
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "metadata": json.loads(row["metadata"]),
            }

        return None

    async def get_sessions_by_date(
        self, start_date: str, end_date: str
    ) -> list[dict[str, Any]]:
        """Get sessions within date range.

        Args:
            start_date: Start date (ISO format)
            end_date: End date (ISO format)

        Returns:
            List of session dicts
        """
        rows = await self.db.fetch_all(
            """
            SELECT * FROM sessions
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
                "active_agents": json.loads(row["active_agents"]),
                "total_tokens": row["total_tokens"],
                "total_cost": row["total_cost"],
                "metadata": json.loads(row["metadata"]),
            }
            for row in rows
        ]

    async def save_session_state(
        self, state_data: dict[str, Any], session_id: Optional[str] = None
    ) -> None:
        """Save session state for resume.

        Args:
            state_data: State data to save
            session_id: Session ID (uses current if not provided)
        """
        sess_id = session_id or self._current_session_id
        if not sess_id:
            logger.warning("No session to save state for")
            return

        await self.update_session(
            sess_id, metadata={"saved_state": state_data, "can_resume": True}
        )

        logger.info(f"Saved state for session {sess_id}")

    async def load_session_state(
        self, session_id: Optional[str] = None
    ) -> Optional[dict[str, Any]]:
        """Load session state for resume.

        Args:
            session_id: Session ID (uses current if not provided)

        Returns:
            Saved state data or None
        """
        sess_id = session_id or self._current_session_id
        if not sess_id:
            return None

        session = await self.get_session(sess_id)
        if not session:
            return None

        metadata = session.get("metadata", {})
        return metadata.get("saved_state")

    async def get_stats(self) -> dict[str, Any]:
        """Get session statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Total sessions
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM sessions")
        stats["total_sessions"] = row["count"] if row else 0

        # Active sessions
        row = await self.db.fetch_one(
            "SELECT COUNT(*) as count FROM sessions WHERE ended_at IS NULL"
        )
        stats["active_sessions"] = row["count"] if row else 0

        # Total tokens and cost
        row = await self.db.fetch_one(
            "SELECT SUM(total_tokens) as tokens, SUM(total_cost) as cost FROM sessions"
        )
        if row and row["tokens"]:
            stats["total_tokens"] = row["tokens"]
            stats["total_cost"] = row["cost"]
        else:
            stats["total_tokens"] = 0
            stats["total_cost"] = 0.0

        # Average session duration (for ended sessions)
        row = await self.db.fetch_one(
            """
            SELECT AVG(
                julianday(ended_at) - julianday(started_at)
            ) * 24 * 60 as avg_minutes
            FROM sessions
            WHERE ended_at IS NOT NULL
            """
        )
        if row and row["avg_minutes"]:
            stats["avg_session_duration_minutes"] = round(row["avg_minutes"], 2)

        return stats
