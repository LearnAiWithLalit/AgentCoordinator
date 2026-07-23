"""Core SQLite database management with async support."""

import asyncio
import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import aiosqlite

logger = logging.getLogger(__name__)


class Database:
    """SQLite database manager with connection pooling and migrations."""

    def __init__(
        self,
        db_path: str | Path = "./storage/ai-assistant.db",
        pool_size: int = 5,
        timeout: float = 30.0,
    ):
        """Initialize database manager.

        Args:
            db_path: Path to SQLite database file
            pool_size: Connection pool size
            timeout: Query timeout in seconds
        """
        self.db_path = Path(db_path)
        self.pool_size = pool_size
        self.timeout = timeout
        self._pool: list[aiosqlite.Connection] = []
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._initialized = False

        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    async def initialize(self) -> None:
        """Initialize database: create schema, run migrations, create backup."""
        if self._initialized:
            return

        logger.info(f"Initializing database at {self.db_path}")

        # Create backup if database exists
        if self.db_path.exists():
            await self._create_startup_backup()

        # Initialize connection pool
        self._semaphore = asyncio.Semaphore(self.pool_size)

        # Run migrations
        await self._run_migrations()

        self._initialized = True
        logger.info("Database initialized successfully")

    async def _create_startup_backup(self) -> None:
        """Create backup of database on startup."""
        try:
            backup_dir = self.db_path.parent / "backups"
            backup_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = backup_dir / f"startup_backup_{timestamp}.db"

            shutil.copy2(self.db_path, backup_path)
            logger.info(f"Created startup backup: {backup_path}")
        except Exception as e:
            logger.error(f"Failed to create startup backup: {e}")

    async def _run_migrations(self) -> None:
        """Run database migrations."""
        async with aiosqlite.connect(self.db_path, timeout=self.timeout) as db:
            # Enable foreign keys
            await db.execute("PRAGMA foreign_keys = ON")

            # Check current schema version
            try:
                async with db.execute(
                    "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
                ) as cursor:
                    row = await cursor.fetchone()
                    current_version = row[0] if row else 0
            except sqlite3.OperationalError:
                current_version = 0

            logger.info(f"Current schema version: {current_version}")

            # Run migrations in order
            migrations = self._get_migrations()
            for version, migration_sql in migrations:
                if version > current_version:
                    logger.info(f"Running migration v{version}")
                    try:
                        await db.executescript(migration_sql)
                        await db.execute(
                            "INSERT INTO schema_version (version, applied_at) VALUES (?, ?)",
                            (version, datetime.now().isoformat()),
                        )
                        await db.commit()
                        logger.info(f"Migration v{version} completed")
                    except Exception as e:
                        logger.error(f"Migration v{version} failed: {e}")
                        await db.rollback()
                        raise

    def _get_migrations(self) -> list[tuple[int, str]]:
        """Get ordered list of migrations.

        Returns:
            List of (version, sql) tuples
        """
        return [
            (1, self._migration_v1_initial()),
            (2, self._migration_v2_add_files()),
        ]

    def _migration_v1_initial(self) -> str:
        """Initial schema creation."""
        return """
        -- Schema version tracking
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        );

        -- Conversations table
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            total_turns INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0.0,
            active_agent TEXT,
            metadata TEXT DEFAULT '{}',
            UNIQUE(id)
        );

        CREATE INDEX IF NOT EXISTS idx_conversations_started
            ON conversations(started_at);
        CREATE INDEX IF NOT EXISTS idx_conversations_agent
            ON conversations(active_agent);

        -- Messages table
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            role TEXT NOT NULL,
            agent TEXT,
            content TEXT NOT NULL,
            tokens INTEGER DEFAULT 0,
            cost REAL DEFAULT 0.0,
            metadata TEXT DEFAULT '{}',
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id);
        CREATE INDEX IF NOT EXISTS idx_messages_timestamp
            ON messages(timestamp);
        CREATE INDEX IF NOT EXISTS idx_messages_role
            ON messages(role);
        CREATE INDEX IF NOT EXISTS idx_messages_agent
            ON messages(agent);

        -- Full-text search for messages
        CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
            content,
            content=messages,
            content_rowid=rowid
        );

        -- Agent state table
        CREATE TABLE IF NOT EXISTS agent_state (
            agent_name TEXT PRIMARY KEY,
            current_mode TEXT,
            config TEXT DEFAULT '{}',
            last_active TEXT,
            session_count INTEGER DEFAULT 0
        );

        -- Usage stats table
        CREATE TABLE IF NOT EXISTS usage_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            provider TEXT NOT NULL,
            agent TEXT,
            model TEXT,
            input_tokens INTEGER DEFAULT 0,
            output_tokens INTEGER DEFAULT 0,
            cost REAL DEFAULT 0.0,
            request_count INTEGER DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_usage_date
            ON usage_stats(date);
        CREATE INDEX IF NOT EXISTS idx_usage_provider
            ON usage_stats(provider);
        CREATE INDEX IF NOT EXISTS idx_usage_agent
            ON usage_stats(agent);

        -- User preferences table
        CREATE TABLE IF NOT EXISTS preferences (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            category TEXT,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_preferences_category
            ON preferences(category);

        -- Sessions table
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            active_agents TEXT DEFAULT '[]',
            total_tokens INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0.0,
            metadata TEXT DEFAULT '{}'
        );

        CREATE INDEX IF NOT EXISTS idx_sessions_started
            ON sessions(started_at);
        """

    def _migration_v2_add_files(self) -> str:
        """Add file tracking tables."""
        return """
        -- Files edited table
        CREATE TABLE IF NOT EXISTS files_edited (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT,
            file_path TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            action TEXT NOT NULL,
            diff TEXT,
            agent TEXT,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_files_conversation
            ON files_edited(conversation_id);
        CREATE INDEX IF NOT EXISTS idx_files_path
            ON files_edited(file_path);
        CREATE INDEX IF NOT EXISTS idx_files_timestamp
            ON files_edited(timestamp);
        CREATE INDEX IF NOT EXISTS idx_files_agent
            ON files_edited(agent);

        -- State snapshots table
        CREATE TABLE IF NOT EXISTS state_snapshots (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            snapshot_type TEXT NOT NULL,
            agent_name TEXT,
            state_data TEXT NOT NULL,
            description TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_snapshots_created
            ON state_snapshots(created_at);
        CREATE INDEX IF NOT EXISTS idx_snapshots_type
            ON state_snapshots(snapshot_type);
        """

    async def get_connection(self) -> aiosqlite.Connection:
        """Get a database connection from the pool.

        Returns:
            Database connection
        """
        if not self._initialized:
            await self.initialize()

        conn = await aiosqlite.connect(self.db_path, timeout=self.timeout)
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys = ON")
        return conn

    async def execute(
        self, query: str, params: tuple | dict = (), commit: bool = True
    ) -> aiosqlite.Cursor:
        """Execute a query.

        Args:
            query: SQL query
            params: Query parameters
            commit: Whether to commit after execution

        Returns:
            Cursor object
        """
        if self._semaphore:
            async with self._semaphore:
                return await self._execute_query(query, params, commit)
        else:
            return await self._execute_query(query, params, commit)

    async def _execute_query(
        self, query: str, params: tuple | dict, commit: bool
    ) -> aiosqlite.Cursor:
        """Internal query execution."""
        async with await self.get_connection() as db:
            cursor = await db.execute(query, params)
            if commit:
                await db.commit()
            return cursor

    async def execute_many(
        self, query: str, params_list: list[tuple | dict], commit: bool = True
    ) -> None:
        """Execute query with multiple parameter sets.

        Args:
            query: SQL query
            params_list: List of parameter tuples/dicts
            commit: Whether to commit after execution
        """
        async with await self.get_connection() as db:
            await db.executemany(query, params_list)
            if commit:
                await db.commit()

    async def fetch_one(
        self, query: str, params: tuple | dict = ()
    ) -> Optional[aiosqlite.Row]:
        """Fetch single row.

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            Single row or None
        """
        async with await self.get_connection() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchone()

    async def fetch_all(
        self, query: str, params: tuple | dict = ()
    ) -> list[aiosqlite.Row]:
        """Fetch all rows.

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            List of rows
        """
        async with await self.get_connection() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchall()

    async def transaction(self):
        """Context manager for transactions.

        Usage:
            async with db.transaction() as conn:
                await conn.execute(...)
                await conn.execute(...)
        """
        conn = await self.get_connection()
        try:
            yield conn
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise
        finally:
            await conn.close()

    async def vacuum(self) -> None:
        """Optimize database by running VACUUM."""
        async with await self.get_connection() as db:
            await db.execute("VACUUM")
        logger.info("Database vacuumed")

    async def get_stats(self) -> dict[str, Any]:
        """Get database statistics.

        Returns:
            Dictionary of statistics
        """
        async with await self.get_connection() as db:
            # Get table sizes
            tables = [
                "conversations",
                "messages",
                "agent_state",
                "files_edited",
                "usage_stats",
                "preferences",
                "sessions",
            ]

            stats = {}
            for table in tables:
                async with db.execute(f"SELECT COUNT(*) FROM {table}") as cursor:
                    row = await cursor.fetchone()
                    stats[f"{table}_count"] = row[0] if row else 0

            # Get database file size
            stats["db_size_bytes"] = self.db_path.stat().st_size if self.db_path.exists() else 0
            stats["db_size_mb"] = stats["db_size_bytes"] / (1024 * 1024)

            return stats

    async def close(self) -> None:
        """Close all database connections."""
        for conn in self._pool:
            await conn.close()
        self._pool.clear()
        logger.info("Database connections closed")
