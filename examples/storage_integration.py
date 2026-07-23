"""Integration example: Complete storage system in action."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage import (
    AgentStateStore,
    CleanupManager,
    ConversationStore,
    Database,
    ExportManager,
    FileTracker,
    PreferenceStore,
    SessionStore,
)


class StorageManager:
    """Unified storage manager for AI Assistant."""

    def __init__(self, db_path: str = "./storage/ai-assistant.db"):
        """Initialize storage manager.

        Args:
            db_path: Path to database file
        """
        self.db = Database(db_path)
        self.conversations = ConversationStore(self.db)
        self.agent_state = AgentStateStore(self.db)
        self.file_tracker = FileTracker(self.db)
        self.preferences = PreferenceStore(self.db)
        self.sessions = SessionStore(self.db)
        self.export_manager = ExportManager(self.db, self.conversations)
        self.cleanup_manager = CleanupManager(self.db)

    async def initialize(self):
        """Initialize storage system."""
        await self.db.initialize()
        await self._load_default_preferences()
        logging.info("Storage system initialized")

    async def _load_default_preferences(self):
        """Load default preferences if not set."""
        defaults = {
            # UI preferences
            "ui.theme": "dark",
            "ui.verbosity": "normal",
            "ui.streaming": True,
            "ui.show_tokens": True,
            "ui.show_cost": True,
            # Agent preferences
            "agent.default": "chat",
            "agent.auto_route": True,
            "agent.context_window": 8000,
            # Provider preferences
            "provider.mode": "smart",
            "provider.fallback_enabled": True,
            "provider.retry_attempts": 3,
            # Cost preferences
            "cost.daily_limit": 10.0,
            "cost.warn_threshold": 0.8,
            "cost.track_per_agent": True,
            # Behavior preferences
            "behavior.auto_save": True,
            "behavior.confirm_destructive": True,
            "behavior.resume_session": False,
        }
        await self.preferences.load_defaults(defaults)

    async def start_session(self, metadata: dict = None) -> str:
        """Start a new session.

        Args:
            metadata: Session metadata

        Returns:
            Session ID
        """
        session_id = await self.sessions.create_session(metadata=metadata)
        logging.info(f"Started session {session_id}")
        return session_id

    async def end_session(self):
        """End current session."""
        session = await self.sessions.get_active_session()
        if session:
            await self.sessions.end_session()
            logging.info(f"Ended session {session['id']}")

    async def process_turn(
        self,
        conversation_id: str,
        user_message: str,
        assistant_response: str,
        agent: str,
        tokens: dict,
        cost: float,
        files_touched: list = None,
    ):
        """Process a complete conversation turn.

        Args:
            conversation_id: Conversation ID
            user_message: User's message
            assistant_response: Assistant's response
            agent: Active agent name
            tokens: Token counts (input, output)
            cost: Turn cost
            files_touched: List of files modified
        """
        # Add user message
        await self.conversations.add_message(
            conversation_id=conversation_id,
            role="user",
            content=user_message,
            tokens=tokens.get("input", 0),
            cost=0,
        )

        # Add assistant message
        await self.conversations.add_message(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_response,
            agent=agent,
            tokens=tokens.get("output", 0),
            cost=cost,
        )

        # Update session
        await self.sessions.update_session(
            active_agents=[agent],
            tokens=tokens.get("input", 0) + tokens.get("output", 0),
            cost=cost,
        )

        # Track file operations
        if files_touched:
            for file_info in files_touched:
                await self.file_tracker.track_file_operation(
                    file_path=file_info["path"],
                    action=file_info["action"],
                    conversation_id=conversation_id,
                    agent=agent,
                    diff=file_info.get("diff"),
                )

        # Update agent state
        await self.agent_state.save_agent_state(agent)

        logging.info(
            f"Processed turn: {tokens.get('input', 0) + tokens.get('output', 0)} tokens, ${cost:.4f}"
        )

    async def get_conversation_context(self, conversation_id: str, limit: int = 10):
        """Get recent conversation context.

        Args:
            conversation_id: Conversation ID
            limit: Number of recent messages

        Returns:
            List of messages
        """
        messages = await self.conversations.get_messages(conversation_id, limit=limit)
        return messages

    async def daily_maintenance(self):
        """Run daily maintenance tasks."""
        logging.info("Running daily maintenance...")

        # Create backup
        await self.export_manager.auto_backup(retention_count=30)

        # Get cleanup recommendations
        recommendations = await self.cleanup_manager.get_cleanup_recommendations()
        logging.info(f"Cleanup recommendations: {recommendations}")

        # Cleanup old temporary files
        await self.cleanup_manager.cleanup_temporary_files()

        logging.info("Daily maintenance completed")

    async def weekly_maintenance(self):
        """Run weekly maintenance tasks."""
        logging.info("Running weekly maintenance...")

        # Run cleanup (keep last 365 days)
        results = await self.cleanup_manager.cleanup_all(retention_days=365)
        logging.info(f"Cleanup results: {results}")

        # Compress old backups
        await self.cleanup_manager.compress_old_backups(days_old=7)

        logging.info("Weekly maintenance completed")

    async def get_dashboard_stats(self) -> dict:
        """Get statistics for dashboard display.

        Returns:
            Dashboard statistics
        """
        stats = {
            "database": await self.db.get_stats(),
            "conversations": await self.conversations.get_stats(),
            "agent_state": await self.agent_state.get_stats(),
            "file_tracking": await self.file_tracker.get_stats(),
            "sessions": await self.sessions.get_stats(),
        }
        return stats

    async def close(self):
        """Close storage system."""
        await self.db.close()
        logging.info("Storage system closed")


async def demo_workflow():
    """Demonstrate complete storage workflow."""
    print("\n" + "=" * 70)
    print("AI ASSISTANT STORAGE SYSTEM - INTEGRATION DEMO")
    print("=" * 70)

    # Initialize storage manager
    storage = StorageManager("./storage/demo_ai-assistant.db")
    await storage.initialize()

    try:
        # Start a session
        session_id = await storage.start_session(
            metadata={"user": "demo_user", "platform": "cli"}
        )
        print(f"\nStarted session: {session_id}")

        # Create a conversation
        conv_id = await storage.conversations.create_conversation(
            active_agent="chat", metadata={"topic": "Python programming"}
        )
        print(f"Created conversation: {conv_id}")

        # Simulate conversation turns
        print("\n--- Turn 1 ---")
        await storage.process_turn(
            conversation_id=conv_id,
            user_message="Hello! Can you help me refactor some Python code?",
            assistant_response="I'd be happy to help you refactor your Python code! Please share the code you'd like to improve.",
            agent="chat",
            tokens={"input": 12, "output": 25},
            cost=0.0008,
        )
        print("Processed turn 1")

        print("\n--- Turn 2 ---")
        await storage.process_turn(
            conversation_id=conv_id,
            user_message="Here's my code: def calc(x,y): return x+y",
            assistant_response="I can help refactor this. Let me create a more robust version with type hints and documentation.",
            agent="code",
            tokens={"input": 20, "output": 30},
            cost=0.0012,
            files_touched=[
                {"path": "./calculator.py", "action": "read"},
            ],
        )
        print("Processed turn 2")

        print("\n--- Turn 3 ---")
        await storage.process_turn(
            conversation_id=conv_id,
            user_message="Looks good! Can you add error handling?",
            assistant_response="Sure! I'll add try-except blocks and input validation.",
            agent="code",
            tokens={"input": 15, "output": 35},
            cost=0.0014,
            files_touched=[
                {
                    "path": "./calculator.py",
                    "action": "edit",
                    "diff": "Added error handling and type hints",
                },
            ],
        )
        print("Processed turn 3")

        # Get conversation context
        print("\n--- Conversation Context ---")
        context = await storage.get_conversation_context(conv_id, limit=5)
        print(f"Retrieved {len(context)} messages")
        for msg in context[-3:]:
            print(f"  [{msg['role']}] {msg['content'][:60]}...")

        # Get dashboard stats
        print("\n--- Dashboard Statistics ---")
        stats = await storage.get_dashboard_stats()
        print(f"Conversations: {stats['conversations']['total_conversations']}")
        print(f"Messages: {stats['conversations']['total_messages']}")
        print(f"Total tokens: {stats['conversations']['total_tokens']}")
        print(f"Total cost: ${stats['conversations']['total_cost']:.4f}")
        print(f"File operations: {stats['file_tracking']['total_operations']}")
        print(f"Active sessions: {stats['sessions']['active_sessions']}")

        # Export conversation
        print("\n--- Export Operations ---")
        json_path = await storage.export_manager.export_conversation_json(conv_id)
        print(f"Exported to JSON: {json_path}")

        md_path = await storage.export_manager.export_conversation_markdown(conv_id)
        print(f"Exported to Markdown: {md_path}")

        # Create backup
        backup_path = await storage.export_manager.create_backup(compress=True)
        print(f"Created backup: {backup_path}")

        # Get file history
        print("\n--- File History ---")
        history = await storage.file_tracker.get_file_history("./calculator.py")
        print(f"File operations on calculator.py: {len(history)}")
        for op in history:
            print(f"  [{op['action']}] {op['timestamp']} by {op['agent']}")

        # Search conversations
        print("\n--- Search ---")
        results = await storage.conversations.search_conversations("Python", limit=5)
        print(f"Search results for 'Python': {len(results)} found")

        # End conversation
        await storage.conversations.end_conversation(
            conv_id, summary="Helped refactor Python code with error handling"
        )
        print(f"\nEnded conversation: {conv_id}")

        # End session
        await storage.end_session()
        print(f"Ended session: {session_id}")

        # Run maintenance (demo)
        print("\n--- Maintenance Operations ---")
        await storage.daily_maintenance()

        # Final stats
        print("\n--- Final Statistics ---")
        final_stats = await storage.get_dashboard_stats()
        print(f"Database size: {final_stats['database']['db_size_mb']:.2f} MB")
        print(
            f"Total conversations: {final_stats['conversations']['total_conversations']}"
        )
        print(f"Total cost: ${final_stats['conversations']['total_cost']:.4f}")

        print("\n" + "=" * 70)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 70)

    except Exception as e:
        print(f"\n!!! ERROR: {e}")
        import traceback

        traceback.print_exc()

    finally:
        await storage.close()


if __name__ == "__main__":
    asyncio.run(demo_workflow())
