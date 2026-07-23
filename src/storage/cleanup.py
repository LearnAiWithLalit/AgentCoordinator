"""Data cleanup and maintenance operations."""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from .database import Database

logger = logging.getLogger(__name__)


class CleanupManager:
    """Manage data cleanup and maintenance operations."""

    def __init__(self, database: Database):
        """Initialize cleanup manager.

        Args:
            database: Database instance
        """
        self.db = database

    async def cleanup_old_conversations(self, days_old: int) -> dict[str, Any]:
        """Delete conversations older than specified days.

        Args:
            days_old: Age threshold in days

        Returns:
            Cleanup result dictionary
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat()

        # Get count before deletion
        row = await self.db.fetch_one(
            "SELECT COUNT(*) as count FROM conversations WHERE started_at < ?",
            (cutoff_str,),
        )
        count_before = row["count"] if row else 0

        # Delete old conversations (messages cascade delete)
        await self.db.execute(
            "DELETE FROM conversations WHERE started_at < ?", (cutoff_str,)
        )

        logger.info(f"Deleted {count_before} conversations older than {days_old} days")
        return {
            "deleted_conversations": count_before,
            "cutoff_date": cutoff_str,
            "days_old": days_old,
        }

    async def cleanup_old_file_history(self, days_old: int) -> int:
        """Delete file history older than specified days.

        Args:
            days_old: Age threshold in days

        Returns:
            Number of records deleted
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat()

        cursor = await self.db.execute(
            "DELETE FROM files_edited WHERE timestamp < ?", (cutoff_str,)
        )

        deleted = cursor.rowcount
        logger.info(f"Deleted {deleted} file history records older than {days_old} days")
        return deleted

    async def cleanup_old_sessions(self, days_old: int) -> int:
        """Delete sessions older than specified days.

        Args:
            days_old: Age threshold in days

        Returns:
            Number of sessions deleted
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat()

        cursor = await self.db.execute(
            "DELETE FROM sessions WHERE started_at < ?", (cutoff_str,)
        )

        deleted = cursor.rowcount
        logger.info(f"Deleted {deleted} sessions older than {days_old} days")
        return deleted

    async def cleanup_old_usage_stats(self, days_old: int) -> int:
        """Delete usage statistics older than specified days.

        Args:
            days_old: Age threshold in days

        Returns:
            Number of records deleted
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.date().isoformat()

        cursor = await self.db.execute(
            "DELETE FROM usage_stats WHERE date < ?", (cutoff_str,)
        )

        deleted = cursor.rowcount
        logger.info(f"Deleted {deleted} usage stats older than {days_old} days")
        return deleted

    async def cleanup_old_snapshots(self, days_old: int) -> int:
        """Delete state snapshots older than specified days.

        Args:
            days_old: Age threshold in days

        Returns:
            Number of snapshots deleted
        """
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat()

        cursor = await self.db.execute(
            "DELETE FROM state_snapshots WHERE created_at < ?", (cutoff_str,)
        )

        deleted = cursor.rowcount
        logger.info(f"Deleted {deleted} snapshots older than {days_old} days")
        return deleted

    async def cleanup_orphaned_messages(self) -> int:
        """Delete messages with no corresponding conversation.

        Returns:
            Number of messages deleted
        """
        cursor = await self.db.execute(
            """
            DELETE FROM messages
            WHERE conversation_id NOT IN (SELECT id FROM conversations)
            """
        )

        deleted = cursor.rowcount
        if deleted > 0:
            logger.warning(f"Deleted {deleted} orphaned messages")
        return deleted

    async def cleanup_orphaned_files(self) -> int:
        """Delete file records with no corresponding conversation.

        Returns:
            Number of records deleted
        """
        cursor = await self.db.execute(
            """
            DELETE FROM files_edited
            WHERE conversation_id IS NOT NULL
            AND conversation_id NOT IN (SELECT id FROM conversations)
            """
        )

        deleted = cursor.rowcount
        if deleted > 0:
            logger.warning(f"Deleted {deleted} orphaned file records")
        return deleted

    async def vacuum_database(self) -> dict[str, Any]:
        """Run VACUUM to reclaim space and optimize database.

        Returns:
            Result dictionary with size changes
        """
        # Get size before
        size_before = self.db.db_path.stat().st_size if self.db.db_path.exists() else 0

        # Run VACUUM
        await self.db.vacuum()

        # Get size after
        size_after = self.db.db_path.stat().st_size if self.db.db_path.exists() else 0

        saved_bytes = size_before - size_after
        saved_mb = saved_bytes / (1024 * 1024)

        logger.info(f"VACUUM completed: saved {saved_mb:.2f} MB")
        return {
            "size_before_bytes": size_before,
            "size_after_bytes": size_after,
            "saved_bytes": saved_bytes,
            "saved_mb": saved_mb,
        }

    async def cleanup_all(self, retention_days: int = 365) -> dict[str, Any]:
        """Run all cleanup operations.

        Args:
            retention_days: Age threshold for data retention

        Returns:
            Summary of all cleanup operations
        """
        logger.info(f"Starting full cleanup with {retention_days} days retention")

        results = {}

        # Cleanup old data
        results["conversations"] = await self.cleanup_old_conversations(retention_days)
        results["file_history"] = await self.cleanup_old_file_history(retention_days)
        results["sessions"] = await self.cleanup_old_sessions(retention_days)
        results["usage_stats"] = await self.cleanup_old_usage_stats(retention_days)
        results["snapshots"] = await self.cleanup_old_snapshots(retention_days)

        # Cleanup orphaned data
        results["orphaned_messages"] = await self.cleanup_orphaned_messages()
        results["orphaned_files"] = await self.cleanup_orphaned_files()

        # Vacuum database
        results["vacuum"] = await self.vacuum_database()

        # Rebuild FTS index
        await self.rebuild_fts_index()
        results["fts_rebuilt"] = True

        logger.info("Full cleanup completed")
        return results

    async def rebuild_fts_index(self) -> None:
        """Rebuild full-text search index."""
        await self.db.execute("DELETE FROM messages_fts")
        await self.db.execute(
            """
            INSERT INTO messages_fts(rowid, content)
            SELECT rowid, content FROM messages
            """
        )
        logger.info("Rebuilt FTS index")

    async def analyze_database_size(self) -> dict[str, Any]:
        """Analyze database size by table.

        Returns:
            Size analysis dictionary
        """
        analysis = {}

        tables = [
            "conversations",
            "messages",
            "agent_state",
            "files_edited",
            "usage_stats",
            "preferences",
            "sessions",
            "state_snapshots",
        ]

        for table in tables:
            # Get row count
            row = await self.db.fetch_one(f"SELECT COUNT(*) as count FROM {table}")
            count = row["count"] if row else 0

            # Estimate size (rough approximation)
            row = await self.db.fetch_one(
                f"SELECT SUM(LENGTH(quote({table}.*))) as size FROM {table}"
            )
            size = row["size"] if row and row["size"] else 0

            analysis[table] = {"row_count": count, "estimated_size_bytes": size}

        # Total database size
        analysis["total_db_size_bytes"] = (
            self.db.db_path.stat().st_size if self.db.db_path.exists() else 0
        )
        analysis["total_db_size_mb"] = analysis["total_db_size_bytes"] / (1024 * 1024)

        return analysis

    async def cleanup_temporary_files(self, temp_dir: Optional[Path] = None) -> int:
        """Clean up temporary files.

        Args:
            temp_dir: Temporary directory to clean (defaults to storage/temp)

        Returns:
            Number of files deleted
        """
        if not temp_dir:
            temp_dir = self.db.db_path.parent / "temp"

        if not temp_dir.exists():
            return 0

        count = 0
        for temp_file in temp_dir.glob("*"):
            try:
                # Delete files older than 1 day
                if temp_file.is_file():
                    age = datetime.now().timestamp() - temp_file.stat().st_mtime
                    if age > 86400:  # 24 hours
                        temp_file.unlink()
                        count += 1
            except Exception as e:
                logger.error(f"Error deleting temp file {temp_file}: {e}")

        if count > 0:
            logger.info(f"Deleted {count} temporary files")

        return count

    async def compress_old_backups(
        self, backup_dir: Optional[Path] = None, days_old: int = 7
    ) -> int:
        """Compress old uncompressed backup files.

        Args:
            backup_dir: Backup directory
            days_old: Compress backups older than this many days

        Returns:
            Number of backups compressed
        """
        if not backup_dir:
            backup_dir = self.db.db_path.parent / "backups"

        if not backup_dir.exists():
            return 0

        import gzip

        cutoff_date = datetime.now() - timedelta(days=days_old)
        count = 0

        for backup_file in backup_dir.glob("*.db"):
            try:
                # Check age
                mtime = datetime.fromtimestamp(backup_file.stat().st_mtime)
                if mtime < cutoff_date:
                    # Compress
                    compressed_path = backup_file.with_suffix(".db.gz")
                    with open(backup_file, "rb") as f_in:
                        with gzip.open(compressed_path, "wb") as f_out:
                            f_out.writelines(f_in)

                    # Delete original
                    backup_file.unlink()
                    count += 1
                    logger.info(f"Compressed backup: {backup_file.name}")
            except Exception as e:
                logger.error(f"Error compressing backup {backup_file}: {e}")

        return count

    async def get_cleanup_recommendations(self) -> dict[str, Any]:
        """Get recommendations for cleanup operations.

        Returns:
            Recommendations dictionary
        """
        recommendations = []

        # Check database size
        db_size_mb = (
            self.db.db_path.stat().st_size / (1024 * 1024)
            if self.db.db_path.exists()
            else 0
        )

        if db_size_mb > 100:
            recommendations.append(
                {
                    "type": "vacuum",
                    "severity": "medium",
                    "message": f"Database is {db_size_mb:.1f} MB. Consider running VACUUM.",
                }
            )

        # Check old conversations
        cutoff = (datetime.now() - timedelta(days=365)).isoformat()
        row = await self.db.fetch_one(
            "SELECT COUNT(*) as count FROM conversations WHERE started_at < ?",
            (cutoff,),
        )
        old_conv_count = row["count"] if row else 0

        if old_conv_count > 100:
            recommendations.append(
                {
                    "type": "cleanup_conversations",
                    "severity": "low",
                    "message": f"{old_conv_count} conversations older than 1 year can be archived.",
                }
            )

        # Check file history size
        row = await self.db.fetch_one("SELECT COUNT(*) as count FROM files_edited")
        file_history_count = row["count"] if row else 0

        if file_history_count > 10000:
            recommendations.append(
                {
                    "type": "cleanup_file_history",
                    "severity": "medium",
                    "message": f"{file_history_count} file history records. Consider cleanup.",
                }
            )

        # Check for orphaned data
        orphaned_messages = await self.db.fetch_one(
            """
            SELECT COUNT(*) as count FROM messages
            WHERE conversation_id NOT IN (SELECT id FROM conversations)
            """
        )
        orphaned_count = orphaned_messages["count"] if orphaned_messages else 0

        if orphaned_count > 0:
            recommendations.append(
                {
                    "type": "cleanup_orphans",
                    "severity": "high",
                    "message": f"{orphaned_count} orphaned messages should be cleaned up.",
                }
            )

        return {
            "db_size_mb": db_size_mb,
            "recommendations": recommendations,
            "timestamp": datetime.now().isoformat(),
        }
