"""Persistent storage for usage tracking."""

import asyncio
import sqlite3
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict


@dataclass
class UsageLog:
    """Single usage log entry."""

    timestamp: datetime
    provider: str
    agent: str
    model: str
    input_tokens: int
    output_tokens: int
    cost: float
    session_id: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class DailyAggregate:
    """Daily aggregated usage."""

    date: date
    provider: str
    total_tokens: int
    total_cost: float
    request_count: int
    avg_tokens_per_request: float


class UsageStorage:
    """SQLite-based storage for usage tracking."""

    def __init__(self, db_path: Optional[Path] = None):
        """Initialize storage.

        Args:
            db_path: Path to SQLite database file
        """
        if db_path is None:
            db_path = Path.home() / ".aider" / "usage.db"

        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Connection will be created per thread
        self._lock = asyncio.Lock()

        # Initialize database
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-local database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Initialize database schema."""
        conn = self._get_connection()

        try:
            # Usage logs table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    provider TEXT NOT NULL,
                    agent TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    cost REAL NOT NULL,
                    session_id TEXT NOT NULL,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Daily aggregates table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_aggregates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    provider TEXT NOT NULL,
                    total_tokens INTEGER NOT NULL,
                    total_cost REAL NOT NULL,
                    request_count INTEGER NOT NULL,
                    avg_tokens_per_request REAL NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(date, provider)
                )
            """)

            # Indexes
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_usage_timestamp
                ON usage_logs(timestamp)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_usage_provider
                ON usage_logs(provider)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_usage_agent
                ON usage_logs(agent)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_usage_session
                ON usage_logs(session_id)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_aggregate_date
                ON daily_aggregates(date)
            """)

            conn.commit()

        finally:
            conn.close()

    async def log_usage(self, log: UsageLog) -> None:
        """Log usage entry.

        Args:
            log: UsageLog entry to store
        """
        async with self._lock:
            conn = self._get_connection()

            try:
                # Convert metadata to JSON if present
                import json
                metadata_json = json.dumps(log.metadata) if log.metadata else None

                conn.execute("""
                    INSERT INTO usage_logs
                    (timestamp, provider, agent, model, input_tokens, output_tokens,
                     cost, session_id, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    log.timestamp.isoformat(),
                    log.provider,
                    log.agent,
                    log.model,
                    log.input_tokens,
                    log.output_tokens,
                    log.cost,
                    log.session_id,
                    metadata_json,
                ))

                conn.commit()

            finally:
                conn.close()

    async def get_daily_usage(self, day: date, provider: Optional[str] = None) -> List[UsageLog]:
        """Get all usage logs for a specific day.

        Args:
            day: Date to query
            provider: Optional provider filter

        Returns:
            List of UsageLog entries
        """
        conn = self._get_connection()

        try:
            query = """
                SELECT * FROM usage_logs
                WHERE DATE(timestamp) = ?
            """
            params: List[Any] = [day.isoformat()]

            if provider:
                query += " AND provider = ?"
                params.append(provider)

            query += " ORDER BY timestamp"

            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

            import json
            logs = []
            for row in rows:
                logs.append(UsageLog(
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    provider=row["provider"],
                    agent=row["agent"],
                    model=row["model"],
                    input_tokens=row["input_tokens"],
                    output_tokens=row["output_tokens"],
                    cost=row["cost"],
                    session_id=row["session_id"],
                    metadata=json.loads(row["metadata"]) if row["metadata"] else None,
                ))

            return logs

        finally:
            conn.close()

    async def get_session_usage(self, session_id: str) -> List[UsageLog]:
        """Get all usage logs for a session.

        Args:
            session_id: Session identifier

        Returns:
            List of UsageLog entries
        """
        conn = self._get_connection()

        try:
            cursor = conn.execute("""
                SELECT * FROM usage_logs
                WHERE session_id = ?
                ORDER BY timestamp
            """, (session_id,))

            rows = cursor.fetchall()

            import json
            logs = []
            for row in rows:
                logs.append(UsageLog(
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    provider=row["provider"],
                    agent=row["agent"],
                    model=row["model"],
                    input_tokens=row["input_tokens"],
                    output_tokens=row["output_tokens"],
                    cost=row["cost"],
                    session_id=row["session_id"],
                    metadata=json.loads(row["metadata"]) if row["metadata"] else None,
                ))

            return logs

        finally:
            conn.close()

    async def update_daily_aggregate(self, day: date) -> None:
        """Update daily aggregates for a specific day.

        Args:
            day: Date to aggregate
        """
        async with self._lock:
            conn = self._get_connection()

            try:
                # Get aggregated data per provider
                cursor = conn.execute("""
                    SELECT
                        provider,
                        SUM(input_tokens + output_tokens) as total_tokens,
                        SUM(cost) as total_cost,
                        COUNT(*) as request_count,
                        AVG(input_tokens + output_tokens) as avg_tokens
                    FROM usage_logs
                    WHERE DATE(timestamp) = ?
                    GROUP BY provider
                """, (day.isoformat(),))

                aggregates = cursor.fetchall()

                # Insert or update aggregates
                for agg in aggregates:
                    conn.execute("""
                        INSERT INTO daily_aggregates
                        (date, provider, total_tokens, total_cost, request_count, avg_tokens_per_request)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(date, provider)
                        DO UPDATE SET
                            total_tokens = excluded.total_tokens,
                            total_cost = excluded.total_cost,
                            request_count = excluded.request_count,
                            avg_tokens_per_request = excluded.avg_tokens_per_request
                    """, (
                        day.isoformat(),
                        agg["provider"],
                        agg["total_tokens"],
                        agg["total_cost"],
                        agg["request_count"],
                        agg["avg_tokens"],
                    ))

                conn.commit()

            finally:
                conn.close()

    async def get_daily_aggregate(self, day: date) -> List[DailyAggregate]:
        """Get daily aggregates for a specific day.

        Args:
            day: Date to query

        Returns:
            List of DailyAggregate entries
        """
        conn = self._get_connection()

        try:
            cursor = conn.execute("""
                SELECT * FROM daily_aggregates
                WHERE date = ?
                ORDER BY provider
            """, (day.isoformat(),))

            rows = cursor.fetchall()

            aggregates = []
            for row in rows:
                aggregates.append(DailyAggregate(
                    date=date.fromisoformat(row["date"]),
                    provider=row["provider"],
                    total_tokens=row["total_tokens"],
                    total_cost=row["total_cost"],
                    request_count=row["request_count"],
                    avg_tokens_per_request=row["avg_tokens_per_request"],
                ))

            return aggregates

        finally:
            conn.close()

    async def get_date_range_summary(
        self,
        start_date: date,
        end_date: date,
    ) -> Dict[str, Any]:
        """Get usage summary for a date range.

        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            Summary dictionary with totals and breakdowns
        """
        conn = self._get_connection()

        try:
            # Overall totals
            cursor = conn.execute("""
                SELECT
                    SUM(input_tokens + output_tokens) as total_tokens,
                    SUM(cost) as total_cost,
                    COUNT(*) as total_requests
                FROM usage_logs
                WHERE DATE(timestamp) BETWEEN ? AND ?
            """, (start_date.isoformat(), end_date.isoformat()))

            overall = cursor.fetchone()

            # Per-provider breakdown
            cursor = conn.execute("""
                SELECT
                    provider,
                    SUM(input_tokens + output_tokens) as total_tokens,
                    SUM(cost) as total_cost,
                    COUNT(*) as request_count
                FROM usage_logs
                WHERE DATE(timestamp) BETWEEN ? AND ?
                GROUP BY provider
                ORDER BY total_cost DESC
            """, (start_date.isoformat(), end_date.isoformat()))

            by_provider = {row["provider"]: dict(row) for row in cursor.fetchall()}

            # Per-agent breakdown
            cursor = conn.execute("""
                SELECT
                    agent,
                    SUM(input_tokens + output_tokens) as total_tokens,
                    SUM(cost) as total_cost,
                    COUNT(*) as request_count
                FROM usage_logs
                WHERE DATE(timestamp) BETWEEN ? AND ?
                GROUP BY agent
                ORDER BY total_cost DESC
            """, (start_date.isoformat(), end_date.isoformat()))

            by_agent = {row["agent"]: dict(row) for row in cursor.fetchall()}

            return {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "total_tokens": overall["total_tokens"] or 0,
                "total_cost": overall["total_cost"] or 0.0,
                "total_requests": overall["total_requests"] or 0,
                "by_provider": by_provider,
                "by_agent": by_agent,
            }

        finally:
            conn.close()

    async def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        """Clean up old usage logs.

        Args:
            days_to_keep: Number of days of logs to keep

        Returns:
            Number of deleted records
        """
        async with self._lock:
            conn = self._get_connection()

            try:
                from datetime import timedelta
                cutoff_date = datetime.now() - timedelta(days=days_to_keep)

                cursor = conn.execute("""
                    DELETE FROM usage_logs
                    WHERE timestamp < ?
                """, (cutoff_date.isoformat(),))

                deleted = cursor.rowcount

                conn.commit()

                return deleted

            finally:
                conn.close()
