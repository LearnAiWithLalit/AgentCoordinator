"""Tests for storage and database operations."""

import pytest
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


@pytest.mark.unit
class TestDatabaseOperations:
    """Test database operations."""

    @pytest.mark.asyncio
    async def test_database_initialization(self, temp_db: Path):
        """Test database initialization."""
        from src.storage.database import Database

        db = Database(temp_db)
        await db.initialize()

        assert temp_db.exists()

    @pytest.mark.asyncio
    async def test_conversation_storage(self, temp_db: Path, sample_conversation):
        """Test storing and retrieving conversations."""
        from src.storage.database import Database

        db = Database(temp_db)
        await db.initialize()

        # Store conversation
        await db.save_conversation(sample_conversation)

        # Retrieve conversation
        retrieved = await db.get_conversation(sample_conversation["id"])

        assert retrieved is not None
        assert retrieved["id"] == sample_conversation["id"]
        assert retrieved["title"] == sample_conversation["title"]

    @pytest.mark.asyncio
    async def test_search_conversations(self, temp_db: Path):
        """Test searching conversations."""
        from src.storage.database import Database

        db = Database(temp_db)
        await db.initialize()

        # Store multiple conversations
        for i in range(5):
            conv = {
                "id": f"conv_{i}",
                "title": f"Conversation {i}",
                "created_at": datetime.utcnow().isoformat(),
                "messages": [],
            }
            await db.save_conversation(conv)

        # Search
        results = await db.search_conversations("Conversation")
        assert len(results) >= 5

    @pytest.mark.asyncio
    async def test_delete_conversation(self, temp_db: Path, sample_conversation):
        """Test deleting a conversation."""
        from src.storage.database import Database

        db = Database(temp_db)
        await db.initialize()

        # Store and delete
        await db.save_conversation(sample_conversation)
        await db.delete_conversation(sample_conversation["id"])

        # Should not exist
        retrieved = await db.get_conversation(sample_conversation["id"])
        assert retrieved is None


@pytest.mark.unit
class TestDataCleanup:
    """Test data cleanup operations."""

    @pytest.mark.asyncio
    async def test_cleanup_old_data(self, temp_db: Path):
        """Test cleaning up old data."""
        from src.storage.cleanup import DataCleanup
        from datetime import timedelta

        cleanup = DataCleanup(temp_db)

        # Remove data older than 30 days
        cutoff = datetime.utcnow() - timedelta(days=30)
        deleted_count = await cleanup.cleanup_old_data(cutoff)

        assert deleted_count >= 0

    @pytest.mark.asyncio
    async def test_remove_orphaned_data(self, temp_db: Path):
        """Test removing orphaned data."""
        from src.storage.cleanup import DataCleanup

        cleanup = DataCleanup(temp_db)
        removed_count = await cleanup.remove_orphaned_data()

        assert removed_count >= 0


@pytest.mark.unit
class TestConversationExport:
    """Test conversation export/import."""

    @pytest.mark.asyncio
    async def test_export_conversation(self, temp_db: Path, temp_dir: Path, sample_conversation):
        """Test exporting conversation to JSON."""
        from src.storage.database import Database
        from src.storage.export import ConversationExporter

        db = Database(temp_db)
        await db.initialize()
        await db.save_conversation(sample_conversation)

        exporter = ConversationExporter(db)
        export_path = temp_dir / "export.json"

        await exporter.export(sample_conversation["id"], export_path)

        assert export_path.exists()

    @pytest.mark.asyncio
    async def test_import_conversation(self, temp_db: Path, temp_dir: Path):
        """Test importing conversation from JSON."""
        from src.storage.database import Database
        from src.storage.export import ConversationExporter
        import json

        # Create export file
        export_data = {
            "id": "imported_conv",
            "title": "Imported Conversation",
            "created_at": datetime.utcnow().isoformat(),
            "messages": [],
        }
        export_path = temp_dir / "import.json"
        export_path.write_text(json.dumps(export_data))

        db = Database(temp_db)
        await db.initialize()

        exporter = ConversationExporter(db)
        await exporter.import_conversation(export_path)

        # Verify imported
        imported = await db.get_conversation("imported_conv")
        assert imported is not None
        assert imported["title"] == "Imported Conversation"
