"""User preferences storage and management."""

import json
import logging
from datetime import datetime
from typing import Any, Optional

from .database import Database

logger = logging.getLogger(__name__)


class PreferenceStore:
    """Store and retrieve user preferences."""

    def __init__(self, database: Database):
        """Initialize preference store.

        Args:
            database: Database instance
        """
        self.db = database
        self._cache: dict[str, Any] = {}

    async def set_preference(
        self, key: str, value: Any, category: Optional[str] = None
    ) -> None:
        """Set a preference.

        Args:
            key: Preference key
            value: Preference value
            category: Optional category (ui, agent, provider, cost, behavior)
        """
        updated_at = datetime.now().isoformat()
        value_json = json.dumps(value)

        # Check if exists
        existing = await self.db.fetch_one(
            "SELECT * FROM preferences WHERE key = ?", (key,)
        )

        if existing:
            await self.db.execute(
                """
                UPDATE preferences
                SET value = ?, category = COALESCE(?, category), updated_at = ?
                WHERE key = ?
                """,
                (value_json, category, updated_at, key),
            )
        else:
            await self.db.execute(
                """
                INSERT INTO preferences (key, value, category, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (key, value_json, category, updated_at),
            )

        # Update cache
        self._cache[key] = value
        logger.debug(f"Set preference {key} = {value}")

    async def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a preference.

        Args:
            key: Preference key
            default: Default value if not found

        Returns:
            Preference value or default
        """
        # Check cache first
        if key in self._cache:
            return self._cache[key]

        # Query database
        row = await self.db.fetch_one(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        )

        if row:
            value = json.loads(row["value"])
            self._cache[key] = value
            return value

        return default

    async def get_preferences_by_category(
        self, category: str
    ) -> dict[str, Any]:
        """Get all preferences in a category.

        Args:
            category: Category name

        Returns:
            Dictionary of preferences
        """
        rows = await self.db.fetch_all(
            "SELECT key, value FROM preferences WHERE category = ?", (category,)
        )

        return {row["key"]: json.loads(row["value"]) for row in rows}

    async def get_all_preferences(self) -> dict[str, Any]:
        """Get all preferences.

        Returns:
            Dictionary of all preferences
        """
        rows = await self.db.fetch_all("SELECT key, value FROM preferences")
        return {row["key"]: json.loads(row["value"]) for row in rows}

    async def delete_preference(self, key: str) -> None:
        """Delete a preference.

        Args:
            key: Preference key
        """
        await self.db.execute("DELETE FROM preferences WHERE key = ?", (key,))
        self._cache.pop(key, None)
        logger.debug(f"Deleted preference {key}")

    async def clear_category(self, category: str) -> int:
        """Clear all preferences in a category.

        Args:
            category: Category name

        Returns:
            Number of preferences deleted
        """
        cursor = await self.db.execute(
            "DELETE FROM preferences WHERE category = ?", (category,)
        )

        # Clear from cache
        rows = await self.db.fetch_all(
            "SELECT key FROM preferences WHERE category = ?", (category,)
        )
        for row in rows:
            self._cache.pop(row["key"], None)

        deleted = cursor.rowcount
        logger.info(f"Cleared {deleted} preferences from category {category}")
        return deleted

    async def load_defaults(self, defaults: dict[str, Any]) -> None:
        """Load default preferences (only if not already set).

        Args:
            defaults: Dictionary of default preferences
        """
        for key, value in defaults.items():
            existing = await self.get_preference(key)
            if existing is None:
                # Infer category from key prefix
                category = None
                if key.startswith("ui."):
                    category = "ui"
                elif key.startswith("agent."):
                    category = "agent"
                elif key.startswith("provider."):
                    category = "provider"
                elif key.startswith("cost."):
                    category = "cost"
                elif key.startswith("behavior."):
                    category = "behavior"

                await self.set_preference(key, value, category)

        logger.info(f"Loaded {len(defaults)} default preferences")

    async def export_preferences(self) -> dict[str, Any]:
        """Export all preferences.

        Returns:
            Dictionary of preferences with metadata
        """
        prefs = await self.get_all_preferences()
        return {
            "preferences": prefs,
            "export_timestamp": datetime.now().isoformat(),
        }

    async def import_preferences(
        self, preferences: dict[str, Any], merge: bool = True
    ) -> int:
        """Import preferences.

        Args:
            preferences: Dictionary of preferences
            merge: If True, merge with existing; if False, replace all

        Returns:
            Number of preferences imported
        """
        if not merge:
            # Clear existing preferences
            await self.db.execute("DELETE FROM preferences")
            self._cache.clear()

        count = 0
        for key, value in preferences.items():
            await self.set_preference(key, value)
            count += 1

        logger.info(f"Imported {count} preferences (merge={merge})")
        return count

    async def get_ui_preferences(self) -> dict[str, Any]:
        """Get UI preferences.

        Returns:
            UI preferences dictionary
        """
        return await self.get_preferences_by_category("ui")

    async def get_agent_preferences(self) -> dict[str, Any]:
        """Get agent preferences.

        Returns:
            Agent preferences dictionary
        """
        return await self.get_preferences_by_category("agent")

    async def get_provider_preferences(self) -> dict[str, Any]:
        """Get provider preferences.

        Returns:
            Provider preferences dictionary
        """
        return await self.get_preferences_by_category("provider")

    async def get_cost_preferences(self) -> dict[str, Any]:
        """Get cost preferences.

        Returns:
            Cost preferences dictionary
        """
        return await self.get_preferences_by_category("cost")

    async def get_behavior_preferences(self) -> dict[str, Any]:
        """Get behavior preferences.

        Returns:
            Behavior preferences dictionary
        """
        return await self.get_preferences_by_category("behavior")

    async def get_stats(self) -> dict[str, Any]:
        """Get preference statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Total preferences
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM preferences")
        stats["total_preferences"] = row["count"] if row else 0

        # By category
        rows = await self.db.fetch_all(
            """
            SELECT category, COUNT(*) as count
            FROM preferences
            WHERE category IS NOT NULL
            GROUP BY category
            """
        )
        stats["by_category"] = {row["category"]: row["count"] for row in rows}

        return stats
