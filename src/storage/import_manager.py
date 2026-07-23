"""Import data from various formats."""

import gzip
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .conversations import ConversationStore
from .database import Database
from .preferences import PreferenceStore

logger = logging.getLogger(__name__)


class ImportManager:
    """Import data from various formats."""

    def __init__(
        self,
        database: Database,
        conversation_store: ConversationStore,
        preference_store: PreferenceStore,
    ):
        """Initialize import manager.

        Args:
            database: Database instance
            conversation_store: Conversation store instance
            preference_store: Preference store instance
        """
        self.db = database
        self.conversation_store = conversation_store
        self.preference_store = preference_store

    async def import_conversation_json(
        self, input_path: Path, merge_strategy: str = "skip"
    ) -> dict[str, Any]:
        """Import conversation from JSON.

        Args:
            input_path: Path to JSON file
            merge_strategy: How to handle duplicates (skip, update, keep_both, overwrite)

        Returns:
            Import result dictionary
        """
        with open(input_path) as f:
            data = json.load(f)

        conversation = data.get("conversation")
        messages = data.get("messages", [])

        if not conversation:
            raise ValueError("Invalid conversation JSON format")

        # Check if conversation exists
        existing = await self.conversation_store.get_conversation(conversation["id"])

        if existing:
            if merge_strategy == "skip":
                logger.info(f"Skipping existing conversation {conversation['id']}")
                return {"status": "skipped", "conversation_id": conversation["id"]}
            elif merge_strategy == "keep_both":
                # Generate new ID
                import uuid
                old_id = conversation["id"]
                conversation["id"] = str(uuid.uuid4())
                logger.info(f"Renamed conversation {old_id} to {conversation['id']}")
            elif merge_strategy == "overwrite":
                # Delete existing
                await self.conversation_store.delete_conversation(conversation["id"])
                logger.info(f"Overwriting conversation {conversation['id']}")
            elif merge_strategy == "update":
                # Update existing (would merge messages)
                logger.warning("Update strategy not fully implemented, using overwrite")
                await self.conversation_store.delete_conversation(conversation["id"])

        # Create conversation
        await self.conversation_store.create_conversation(
            conversation_id=conversation["id"],
            active_agent=conversation.get("active_agent"),
            metadata=conversation.get("metadata", {}),
        )

        # Add messages
        for msg in messages:
            await self.conversation_store.add_message(
                conversation_id=conversation["id"],
                role=msg["role"],
                content=msg["content"],
                agent=msg.get("agent"),
                tokens=msg.get("tokens", 0),
                cost=msg.get("cost", 0.0),
                metadata=msg.get("metadata", {}),
            )

        logger.info(f"Imported conversation {conversation['id']} with {len(messages)} messages")
        return {
            "status": "imported",
            "conversation_id": conversation["id"],
            "message_count": len(messages),
        }

    async def import_conversations_json(
        self, input_path: Path, merge_strategy: str = "skip"
    ) -> dict[str, Any]:
        """Import multiple conversations from JSON.

        Args:
            input_path: Path to JSON file
            merge_strategy: How to handle duplicates

        Returns:
            Import result dictionary
        """
        with open(input_path) as f:
            data = json.load(f)

        conversations_data = data.get("conversations", [])

        results = {
            "imported": 0,
            "skipped": 0,
            "errors": 0,
            "total": len(conversations_data),
        }

        for conv_data in conversations_data:
            try:
                conversation = conv_data.get("conversation")
                messages = conv_data.get("messages", [])

                # Check if exists
                existing = await self.conversation_store.get_conversation(
                    conversation["id"]
                )

                if existing and merge_strategy == "skip":
                    results["skipped"] += 1
                    continue

                if existing and merge_strategy == "overwrite":
                    await self.conversation_store.delete_conversation(conversation["id"])

                # Create conversation
                await self.conversation_store.create_conversation(
                    conversation_id=conversation["id"],
                    active_agent=conversation.get("active_agent"),
                    metadata=conversation.get("metadata", {}),
                )

                # Add messages
                for msg in messages:
                    await self.conversation_store.add_message(
                        conversation_id=conversation["id"],
                        role=msg["role"],
                        content=msg["content"],
                        agent=msg.get("agent"),
                        tokens=msg.get("tokens", 0),
                        cost=msg.get("cost", 0.0),
                        metadata=msg.get("metadata", {}),
                    )

                results["imported"] += 1
            except Exception as e:
                logger.error(f"Error importing conversation: {e}")
                results["errors"] += 1

        logger.info(
            f"Import complete: {results['imported']} imported, "
            f"{results['skipped']} skipped, {results['errors']} errors"
        )
        return results

    async def import_usage_stats_csv(self, input_path: Path) -> int:
        """Import usage statistics from CSV.

        Args:
            input_path: Path to CSV file

        Returns:
            Number of records imported
        """
        count = 0
        with open(input_path) as f:
            # Skip header
            next(f)

            for line in f:
                parts = line.strip().split(",")
                if len(parts) >= 9:
                    try:
                        await self.db.execute(
                            """
                            INSERT INTO usage_stats
                            (date, provider, agent, model, input_tokens, output_tokens, cost, request_count)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                parts[1],  # date
                                parts[2],  # provider
                                parts[3],  # agent
                                parts[4],  # model
                                int(parts[5]),  # input_tokens
                                int(parts[6]),  # output_tokens
                                float(parts[7]),  # cost
                                int(parts[8]),  # request_count
                            ),
                        )
                        count += 1
                    except Exception as e:
                        logger.error(f"Error importing usage stat line: {e}")

        logger.info(f"Imported {count} usage stats")
        return count

    async def import_preferences_json(
        self, input_path: Path, merge: bool = True
    ) -> int:
        """Import preferences from JSON.

        Args:
            input_path: Path to JSON file
            merge: If True, merge with existing; if False, replace all

        Returns:
            Number of preferences imported
        """
        with open(input_path) as f:
            data = json.load(f)

        preferences = data.get("preferences", {})
        return await self.preference_store.import_preferences(preferences, merge)

    async def restore_from_backup(
        self, backup_path: Path, create_backup: bool = True
    ) -> None:
        """Restore database from backup.

        Args:
            backup_path: Path to backup file
            create_backup: Whether to backup current database first
        """
        if create_backup:
            # Create backup of current database
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            current_backup = (
                self.db.db_path.parent / "backups" / f"pre_restore_{timestamp}.db"
            )
            current_backup.parent.mkdir(parents=True, exist_ok=True)

            import shutil
            shutil.copy2(self.db.db_path, current_backup)
            logger.info(f"Created backup before restore: {current_backup}")

        # Close current connections
        await self.db.close()

        # Restore from backup
        if backup_path.suffix == ".gz":
            # Decompress
            with gzip.open(backup_path, "rb") as f_in:
                with open(self.db.db_path, "wb") as f_out:
                    f_out.write(f_in.read())
        else:
            import shutil
            shutil.copy2(backup_path, self.db.db_path)

        # Reinitialize database
        await self.db.initialize()

        logger.info(f"Restored database from {backup_path}")

    async def import_markdown_conversation(
        self, input_path: Path
    ) -> dict[str, Any]:
        """Import conversation from Markdown format.

        Args:
            input_path: Path to Markdown file

        Returns:
            Import result dictionary

        Note: This is a basic parser for the export format
        """
        with open(input_path) as f:
            content = f.read()

        # Parse markdown (basic implementation)
        lines = content.split("\n")

        # Extract conversation ID from title
        import re
        title_match = re.search(r"# Conversation (.+)", lines[0])
        if not title_match:
            raise ValueError("Invalid markdown format: no conversation ID found")

        conversation_id = title_match.group(1)

        # Create conversation
        await self.conversation_store.create_conversation(
            conversation_id=conversation_id
        )

        # Parse messages (simplified - looks for role headers)
        current_role = None
        current_content = []
        message_count = 0

        for line in lines[1:]:
            role_match = re.match(r"## [^\s]+ (user|assistant|system)", line, re.IGNORECASE)
            if role_match:
                # Save previous message
                if current_role and current_content:
                    await self.conversation_store.add_message(
                        conversation_id=conversation_id,
                        role=current_role,
                        content="\n".join(current_content).strip(),
                    )
                    message_count += 1

                # Start new message
                current_role = role_match.group(1).lower()
                current_content = []
            elif current_role and line.strip() and not line.startswith("**") and not line.startswith("---"):
                current_content.append(line)

        # Save last message
        if current_role and current_content:
            await self.conversation_store.add_message(
                conversation_id=conversation_id,
                role=current_role,
                content="\n".join(current_content).strip(),
            )
            message_count += 1

        logger.info(f"Imported markdown conversation {conversation_id} with {message_count} messages")
        return {
            "status": "imported",
            "conversation_id": conversation_id,
            "message_count": message_count,
        }

    async def verify_import(self, conversation_id: str) -> dict[str, Any]:
        """Verify imported conversation integrity.

        Args:
            conversation_id: Conversation ID to verify

        Returns:
            Verification result
        """
        conv = await self.conversation_store.get_conversation(conversation_id)
        if not conv:
            return {"valid": False, "error": "Conversation not found"}

        messages = await self.conversation_store.get_messages(conversation_id)

        return {
            "valid": True,
            "conversation_id": conversation_id,
            "message_count": len(messages),
            "total_turns": conv["total_turns"],
            "matches": len(messages) == conv["total_turns"],
        }
