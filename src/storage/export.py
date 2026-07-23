"""Export data to various formats."""

import gzip
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .conversations import ConversationStore
from .database import Database

logger = logging.getLogger(__name__)


class ExportManager:
    """Export data to various formats."""

    def __init__(
        self,
        database: Database,
        conversation_store: ConversationStore,
        export_dir: str | Path = "./storage/exports",
    ):
        """Initialize export manager.

        Args:
            database: Database instance
            conversation_store: Conversation store instance
            export_dir: Directory for exports
        """
        self.db = database
        self.conversation_store = conversation_store
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)

    async def export_conversation_json(
        self, conversation_id: str, output_path: Optional[Path] = None
    ) -> Path:
        """Export single conversation to JSON.

        Args:
            conversation_id: Conversation ID
            output_path: Optional output path

        Returns:
            Path to exported file
        """
        data = await self.conversation_store.export_conversation_to_json(
            conversation_id
        )
        if not data:
            raise ValueError(f"Conversation {conversation_id} not found")

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.export_dir / f"conversation_{conversation_id}_{timestamp}.json"

        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)

        logger.info(f"Exported conversation {conversation_id} to {output_path}")
        return output_path

    async def export_conversation_markdown(
        self, conversation_id: str, output_path: Optional[Path] = None
    ) -> Path:
        """Export single conversation to Markdown.

        Args:
            conversation_id: Conversation ID
            output_path: Optional output path

        Returns:
            Path to exported file
        """
        markdown = await self.conversation_store.export_conversation_to_markdown(
            conversation_id
        )
        if not markdown:
            raise ValueError(f"Conversation {conversation_id} not found")

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.export_dir / f"conversation_{conversation_id}_{timestamp}.md"

        with open(output_path, "w") as f:
            f.write(markdown)

        logger.info(f"Exported conversation {conversation_id} to {output_path}")
        return output_path

    async def export_all_conversations_json(
        self, output_path: Optional[Path] = None
    ) -> Path:
        """Export all conversations to JSON.

        Args:
            output_path: Optional output path

        Returns:
            Path to exported file
        """
        conversations = await self.conversation_store.get_recent_conversations(
            limit=10000, include_ended=True
        )

        all_data = []
        for conv in conversations:
            messages = await self.conversation_store.get_messages(conv["id"])
            all_data.append({"conversation": conv, "messages": messages})

        export_data = {
            "conversations": all_data,
            "export_timestamp": datetime.now().isoformat(),
            "total_count": len(all_data),
        }

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.export_dir / f"all_conversations_{timestamp}.json"

        with open(output_path, "w") as f:
            json.dump(export_data, f, indent=2)

        logger.info(f"Exported {len(all_data)} conversations to {output_path}")
        return output_path

    async def export_usage_stats_csv(
        self, start_date: Optional[str] = None, end_date: Optional[str] = None, output_path: Optional[Path] = None
    ) -> Path:
        """Export usage statistics to CSV.

        Args:
            start_date: Optional start date filter
            end_date: Optional end date filter
            output_path: Optional output path

        Returns:
            Path to exported file
        """
        query = "SELECT * FROM usage_stats WHERE 1=1"
        params = []

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        query += " ORDER BY date DESC"

        rows = await self.db.fetch_all(query, tuple(params))

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.export_dir / f"usage_stats_{timestamp}.csv"

        with open(output_path, "w") as f:
            # Write header
            f.write("id,date,provider,agent,model,input_tokens,output_tokens,cost,request_count\n")

            # Write data
            for row in rows:
                f.write(
                    f"{row['id']},{row['date']},{row['provider']},{row['agent']},"
                    f"{row['model']},{row['input_tokens']},{row['output_tokens']},"
                    f"{row['cost']},{row['request_count']}\n"
                )

        logger.info(f"Exported {len(rows)} usage stats to {output_path}")
        return output_path

    async def export_date_range_json(
        self, start_date: str, end_date: str, output_path: Optional[Path] = None
    ) -> Path:
        """Export conversations within date range to JSON.

        Args:
            start_date: Start date (ISO format)
            end_date: End date (ISO format)
            output_path: Optional output path

        Returns:
            Path to exported file
        """
        conversations = await self.conversation_store.get_conversations_by_date(
            start_date, end_date
        )

        all_data = []
        for conv in conversations:
            messages = await self.conversation_store.get_messages(conv["id"])
            all_data.append({"conversation": conv, "messages": messages})

        export_data = {
            "conversations": all_data,
            "start_date": start_date,
            "end_date": end_date,
            "export_timestamp": datetime.now().isoformat(),
            "total_count": len(all_data),
        }

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.export_dir / f"conversations_{start_date}_to_{end_date}_{timestamp}.json"

        with open(output_path, "w") as f:
            json.dump(export_data, f, indent=2)

        logger.info(
            f"Exported {len(all_data)} conversations ({start_date} to {end_date}) to {output_path}"
        )
        return output_path

    async def export_full_database(
        self, output_path: Optional[Path] = None, compress: bool = True
    ) -> Path:
        """Export full database (SQLite dump).

        Args:
            output_path: Optional output path
            compress: Whether to compress with gzip

        Returns:
            Path to exported file
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = ".db.gz" if compress else ".db"
            output_path = self.export_dir / f"full_database_{timestamp}{ext}"

        # Use sqlite3 to dump database
        import sqlite3

        source_conn = sqlite3.connect(str(self.db.db_path))

        if compress:
            # Write to temporary file then compress
            temp_path = output_path.with_suffix("")
            dest_conn = sqlite3.connect(str(temp_path))
            source_conn.backup(dest_conn)
            dest_conn.close()

            # Compress
            with open(temp_path, "rb") as f_in:
                with gzip.open(output_path, "wb") as f_out:
                    f_out.writelines(f_in)

            # Remove temp file
            temp_path.unlink()
        else:
            dest_conn = sqlite3.connect(str(output_path))
            source_conn.backup(dest_conn)
            dest_conn.close()

        source_conn.close()

        logger.info(f"Exported full database to {output_path}")
        return output_path

    async def create_backup(
        self, backup_dir: Optional[Path] = None, compress: bool = True
    ) -> Path:
        """Create a database backup.

        Args:
            backup_dir: Optional backup directory
            compress: Whether to compress

        Returns:
            Path to backup file
        """
        if not backup_dir:
            backup_dir = self.db.db_path.parent / "backups"

        backup_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = ".db.gz" if compress else ".db"
        backup_path = backup_dir / f"backup_{timestamp}{ext}"

        # Use export_full_database
        return await self.export_full_database(backup_path, compress)

    async def auto_backup(
        self, backup_dir: Optional[Path] = None, retention_count: int = 30
    ) -> Path:
        """Create automatic backup and manage retention.

        Args:
            backup_dir: Optional backup directory
            retention_count: Number of backups to keep

        Returns:
            Path to backup file
        """
        backup_path = await self.create_backup(backup_dir, compress=True)

        # Clean up old backups
        if not backup_dir:
            backup_dir = self.db.db_path.parent / "backups"

        backups = sorted(backup_dir.glob("backup_*.db.gz"), reverse=True)

        # Keep only retention_count backups
        for old_backup in backups[retention_count:]:
            old_backup.unlink()
            logger.info(f"Deleted old backup: {old_backup}")

        return backup_path

    async def get_export_stats(self) -> dict[str, Any]:
        """Get export/backup statistics.

        Returns:
            Dictionary of statistics
        """
        stats = {}

        # Count exports
        export_files = list(self.export_dir.glob("*"))
        stats["total_exports"] = len(export_files)
        stats["export_size_mb"] = sum(f.stat().st_size for f in export_files) / (1024 * 1024)

        # Count backups
        backup_dir = self.db.db_path.parent / "backups"
        if backup_dir.exists():
            backup_files = list(backup_dir.glob("*.db*"))
            stats["total_backups"] = len(backup_files)
            stats["backup_size_mb"] = sum(f.stat().st_size for f in backup_files) / (
                1024 * 1024
            )
        else:
            stats["total_backups"] = 0
            stats["backup_size_mb"] = 0.0

        return stats
