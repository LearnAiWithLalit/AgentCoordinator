"""Agent state persistence and management."""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from .database import Database

logger = logging.getLogger(__name__)


class AgentStateStore:
    """Store and retrieve agent state and configuration."""

    def __init__(self, database: Database):
        """Initialize agent state store.

        Args:
            database: Database instance
        """
        self.db = database

    async def save_agent_state(
        self,
        agent_name: str,
        current_mode: Optional[str] = None,
        config: Optional[dict[str, Any]] = None,
    ) -> None:
        """Save or update agent state.

        Args:
            agent_name: Agent name
            current_mode: Current agent mode
            config: Agent configuration
        """
        last_active = datetime.now().isoformat()

        # Check if agent exists
        existing = await self.db.fetch_one(
            "SELECT * FROM agent_state WHERE agent_name = ?", (agent_name,)
        )

        if existing:
            # Update existing
            await self.db.execute(
                """
                UPDATE agent_state
                SET current_mode = COALESCE(?, current_mode),
                    config = COALESCE(?, config),
                    last_active = ?,
                    session_count = session_count + 1
                WHERE agent_name = ?
                """,
                (
                    current_mode,
                    json.dumps(config) if config else None,
                    last_active,
                    agent_name,
                ),
            )
        else:
            # Insert new
            await self.db.execute(
                """
                INSERT INTO agent_state (agent_name, current_mode, config, last_active, session_count)
                VALUES (?, ?, ?, ?, 1)
                """,
                (agent_name, current_mode, json.dumps(config or {}), last_active),
            )

        logger.debug(f"Saved state for agent {agent_name}")

    async def get_agent_state(self, agent_name: str) -> Optional[dict[str, Any]]:
        """Get agent state.

        Args:
            agent_name: Agent name

        Returns:
            Agent state dict or None
        """
        row = await self.db.fetch_one(
            "SELECT * FROM agent_state WHERE agent_name = ?", (agent_name,)
        )

        if not row:
            return None

        return {
            "agent_name": row["agent_name"],
            "current_mode": row["current_mode"],
            "config": json.loads(row["config"]),
            "last_active": row["last_active"],
            "session_count": row["session_count"],
        }

    async def get_last_active_agent(self) -> Optional[str]:
        """Get the most recently active agent.

        Returns:
            Agent name or None
        """
        row = await self.db.fetch_one(
            """
            SELECT agent_name FROM agent_state
            ORDER BY last_active DESC
            LIMIT 1
            """
        )

        return row["agent_name"] if row else None

    async def get_all_agent_states(self) -> list[dict[str, Any]]:
        """Get all agent states.

        Returns:
            List of agent state dicts
        """
        rows = await self.db.fetch_all(
            "SELECT * FROM agent_state ORDER BY last_active DESC"
        )

        return [
            {
                "agent_name": row["agent_name"],
                "current_mode": row["current_mode"],
                "config": json.loads(row["config"]),
                "last_active": row["last_active"],
                "session_count": row["session_count"],
            }
            for row in rows
        ]

    async def create_snapshot(
        self,
        snapshot_type: str,
        agent_name: Optional[str] = None,
        state_data: Optional[dict[str, Any]] = None,
        description: Optional[str] = None,
    ) -> str:
        """Create a state snapshot.

        Args:
            snapshot_type: Type of snapshot (agent, session, full)
            agent_name: Optional agent name
            state_data: State data to snapshot
            description: Optional description

        Returns:
            Snapshot ID
        """
        snapshot_id = str(uuid4())
        created_at = datetime.now().isoformat()

        await self.db.execute(
            """
            INSERT INTO state_snapshots (id, created_at, snapshot_type, agent_name, state_data, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                created_at,
                snapshot_type,
                agent_name,
                json.dumps(state_data or {}),
                description,
            ),
        )

        logger.info(f"Created snapshot {snapshot_id} ({snapshot_type})")
        return snapshot_id

    async def get_snapshot(self, snapshot_id: str) -> Optional[dict[str, Any]]:
        """Get a state snapshot.

        Args:
            snapshot_id: Snapshot ID

        Returns:
            Snapshot dict or None
        """
        row = await self.db.fetch_one(
            "SELECT * FROM state_snapshots WHERE id = ?", (snapshot_id,)
        )

        if not row:
            return None

        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "snapshot_type": row["snapshot_type"],
            "agent_name": row["agent_name"],
            "state_data": json.loads(row["state_data"]),
            "description": row["description"],
        }

    async def list_snapshots(
        self, snapshot_type: Optional[str] = None, agent_name: Optional[str] = None
    ) -> list[dict[str, Any]]:
        """List state snapshots.

        Args:
            snapshot_type: Filter by snapshot type
            agent_name: Filter by agent name

        Returns:
            List of snapshot dicts
        """
        query = "SELECT * FROM state_snapshots WHERE 1=1"
        params = []

        if snapshot_type:
            query += " AND snapshot_type = ?"
            params.append(snapshot_type)

        if agent_name:
            query += " AND agent_name = ?"
            params.append(agent_name)

        query += " ORDER BY created_at DESC"

        rows = await self.db.fetch_all(query, tuple(params))

        return [
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "snapshot_type": row["snapshot_type"],
                "agent_name": row["agent_name"],
                "state_data": json.loads(row["state_data"]),
                "description": row["description"],
            }
            for row in rows
        ]

    async def restore_snapshot(self, snapshot_id: str) -> dict[str, Any]:
        """Restore from a state snapshot.

        Args:
            snapshot_id: Snapshot ID

        Returns:
            Restored state data
        """
        snapshot = await self.get_snapshot(snapshot_id)
        if not snapshot:
            raise ValueError(f"Snapshot {snapshot_id} not found")

        # If it's an agent snapshot, restore agent state
        if snapshot["agent_name"]:
            await self.save_agent_state(
                snapshot["agent_name"],
                config=snapshot["state_data"].get("config"),
                current_mode=snapshot["state_data"].get("mode"),
            )

        logger.info(f"Restored snapshot {snapshot_id}")
        return snapshot["state_data"]

    async def delete_snapshot(self, snapshot_id: str) -> None:
        """Delete a state snapshot.

        Args:
            snapshot_id: Snapshot ID
        """
        await self.db.execute(
            "DELETE FROM state_snapshots WHERE id = ?", (snapshot_id,)
        )
        logger.info(f"Deleted snapshot {snapshot_id}")

    async def cleanup_old_snapshots(self, keep_count: int = 10) -> int:
        """Clean up old snapshots, keeping most recent.

        Args:
            keep_count: Number of snapshots to keep

        Returns:
            Number of snapshots deleted
        """
        rows = await self.db.fetch_all(
            """
            SELECT id FROM state_snapshots
            ORDER BY created_at DESC
            LIMIT -1 OFFSET ?
            """,
            (keep_count,),
        )

        if not rows:
            return 0

        ids_to_delete = [row["id"] for row in rows]
        await self.db.execute_many(
            "DELETE FROM state_snapshots WHERE id = ?",
            [(id,) for id in ids_to_delete],
        )

        logger.info(f"Cleaned up {len(ids_to_delete)} old snapshots")
        return len(ids_to_delete)

    async def get_stats(self) -> dict[str, Any]:
        """Get agent state statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Total agents
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM agent_state")
        stats["total_agents"] = row["count"] if row else 0

        # Most active agent
        row = await self.db.fetch_one(
            """
            SELECT agent_name, session_count
            FROM agent_state
            ORDER BY session_count DESC
            LIMIT 1
            """
        )
        if row:
            stats["most_active_agent"] = {
                "name": row["agent_name"],
                "sessions": row["session_count"],
            }

        # Total snapshots
        row = await self.db.fetch_one(
            "SELECT COUNT(*) as count FROM state_snapshots"
        )
        stats["total_snapshots"] = row["count"] if row else 0

        # Snapshots by type
        rows = await self.db.fetch_all(
            """
            SELECT snapshot_type, COUNT(*) as count
            FROM state_snapshots
            GROUP BY snapshot_type
            """
        )
        stats["snapshots_by_type"] = {row["snapshot_type"]: row["count"] for row in rows}

        return stats
