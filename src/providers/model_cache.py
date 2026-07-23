"""Model information caching system using SQLite."""

import asyncio
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any


class ModelCache:
    """Cache model information to reduce API calls."""

    def __init__(self, cache_dir: Optional[str] = None):
        """Initialize model cache.

        Args:
            cache_dir: Directory for cache database (default: ~/.aider/cache)
        """
        if cache_dir is None:
            cache_dir = str(Path.home() / ".aider" / "cache")

        Path(cache_dir).mkdir(parents=True, exist_ok=True)

        self.db_path = Path(cache_dir) / "models.db"
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS model_cache (
                model_id TEXT PRIMARY KEY,
                provider TEXT NOT NULL,
                name TEXT,
                description TEXT,
                pricing_input REAL,
                pricing_output REAL,
                context_length INTEGER,
                capabilities TEXT,
                last_updated DATETIME NOT NULL
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_provider
            ON model_cache(provider)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_last_updated
            ON model_cache(last_updated)
        """)

        conn.commit()
        conn.close()

    def cache_models(self, models: List[Any], provider: str = "openrouter"):
        """Cache list of models.

        Args:
            models: List of ModelInfo objects
            provider: Provider name
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        now = datetime.now().isoformat()

        for model in models:
            # Extract capabilities if available
            capabilities = {}
            if hasattr(model, 'architecture'):
                capabilities['architecture'] = model.architecture

            cursor.execute("""
                INSERT OR REPLACE INTO model_cache
                (model_id, provider, name, description, pricing_input,
                 pricing_output, context_length, capabilities, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                model.id,
                provider,
                model.name,
                getattr(model, 'description', ''),
                model.price_input,
                model.price_output,
                model.context_length,
                json.dumps(capabilities),
                now,
            ))

        conn.commit()
        conn.close()

    def get_model(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Get cached model information.

        Args:
            model_id: Model identifier

        Returns:
            Model info dictionary or None if not cached
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM model_cache WHERE model_id = ?
        """, (model_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'model_id': row['model_id'],
                'provider': row['provider'],
                'name': row['name'],
                'description': row['description'],
                'pricing_input': row['pricing_input'],
                'pricing_output': row['pricing_output'],
                'context_length': row['context_length'],
                'capabilities': json.loads(row['capabilities']) if row['capabilities'] else {},
                'last_updated': row['last_updated'],
            }

        return None

    def get_models_by_provider(
        self,
        provider: str,
        max_age_hours: int = 24,
    ) -> List[Dict[str, Any]]:
        """Get cached models for a provider.

        Args:
            provider: Provider name
            max_age_hours: Maximum cache age in hours

        Returns:
            List of model info dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cutoff = (datetime.now() - timedelta(hours=max_age_hours)).isoformat()

        cursor.execute("""
            SELECT * FROM model_cache
            WHERE provider = ? AND last_updated > ?
            ORDER BY model_id
        """, (provider, cutoff))

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                'model_id': row['model_id'],
                'provider': row['provider'],
                'name': row['name'],
                'description': row['description'],
                'pricing_input': row['pricing_input'],
                'pricing_output': row['pricing_output'],
                'context_length': row['context_length'],
                'capabilities': json.loads(row['capabilities']) if row['capabilities'] else {},
                'last_updated': row['last_updated'],
            }
            for row in rows
        ]

    def get_all_models(
        self,
        max_age_hours: int = 24,
    ) -> List[Dict[str, Any]]:
        """Get all cached models.

        Args:
            max_age_hours: Maximum cache age in hours

        Returns:
            List of model info dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cutoff = (datetime.now() - timedelta(hours=max_age_hours)).isoformat()

        cursor.execute("""
            SELECT * FROM model_cache
            WHERE last_updated > ?
            ORDER BY provider, model_id
        """, (cutoff,))

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                'model_id': row['model_id'],
                'provider': row['provider'],
                'name': row['name'],
                'description': row['description'],
                'pricing_input': row['pricing_input'],
                'pricing_output': row['pricing_output'],
                'context_length': row['context_length'],
                'capabilities': json.loads(row['capabilities']) if row['capabilities'] else {},
                'last_updated': row['last_updated'],
            }
            for row in rows
        ]

    def is_cache_valid(
        self,
        provider: str,
        max_age_hours: int = 24,
    ) -> bool:
        """Check if cache is valid for provider.

        Args:
            provider: Provider name
            max_age_hours: Maximum cache age in hours

        Returns:
            True if cache is valid
        """
        models = self.get_models_by_provider(provider, max_age_hours)
        return len(models) > 0

    def clear_cache(self, provider: Optional[str] = None):
        """Clear cached models.

        Args:
            provider: Provider to clear (None for all)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if provider:
            cursor.execute("""
                DELETE FROM model_cache WHERE provider = ?
            """, (provider,))
        else:
            cursor.execute("DELETE FROM model_cache")

        conn.commit()
        conn.close()

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total models
        cursor.execute("SELECT COUNT(*) FROM model_cache")
        total_models = cursor.fetchone()[0]

        # Models by provider
        cursor.execute("""
            SELECT provider, COUNT(*) as count
            FROM model_cache
            GROUP BY provider
        """)
        by_provider = {row[0]: row[1] for row in cursor.fetchall()}

        # Oldest and newest entries
        cursor.execute("""
            SELECT MIN(last_updated), MAX(last_updated)
            FROM model_cache
        """)
        oldest, newest = cursor.fetchone()

        conn.close()

        return {
            'total_models': total_models,
            'by_provider': by_provider,
            'oldest_entry': oldest,
            'newest_entry': newest,
        }

    def vacuum(self):
        """Optimize database."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("VACUUM")
        conn.close()


class CachedModelProvider:
    """Wrapper that adds caching to model provider."""

    def __init__(self, provider: Any, cache: ModelCache):
        """Initialize cached provider.

        Args:
            provider: Underlying provider instance
            cache: ModelCache instance
        """
        self.provider = provider
        self.cache = cache

    async def get_available_models(
        self,
        force_refresh: bool = False,
        cache_hours: int = 1,
    ) -> List[Any]:
        """Get models with caching.

        Args:
            force_refresh: Force API call
            cache_hours: Cache validity in hours

        Returns:
            List of ModelInfo objects
        """
        # Check cache first
        if not force_refresh and self.cache.is_cache_valid("openrouter", cache_hours):
            cached = self.cache.get_models_by_provider("openrouter", cache_hours)

            # Convert back to ModelInfo objects
            from .openrouter import ModelInfo
            return [
                self._dict_to_model_info(m) for m in cached
            ]

        # Fetch from API
        models = await self.provider.get_available_models(force_refresh=True)

        # Cache results
        self.cache.cache_models(models, "openrouter")

        return models

    def _dict_to_model_info(self, data: Dict[str, Any]) -> Any:
        """Convert dictionary to ModelInfo object.

        Args:
            data: Model info dictionary

        Returns:
            ModelInfo object
        """
        from .openrouter import ModelInfo

        # Reconstruct API format
        api_data = {
            'id': data['model_id'],
            'name': data['name'],
            'description': data['description'],
            'context_length': data['context_length'],
            'pricing': {
                'prompt': str(data['pricing_input']),
                'completion': str(data['pricing_output']),
            },
            'architecture': data['capabilities'].get('architecture', {}),
        }

        return ModelInfo(api_data)
