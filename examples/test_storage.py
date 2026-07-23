"""Example usage and testing of storage system."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Add parent directory to path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage import (
    AgentStateStore,
    CleanupManager,
    ConversationStore,
    Database,
    ExportManager,
    FileTracker,
    ImportManager,
    PreferenceStore,
    SessionStore,
)


async def test_database():
    """Test database initialization and basic operations."""
    print("\n=== Testing Database ===")

    db = Database("./storage/test_ai-assistant.db")
    await db.initialize()

    stats = await db.get_stats()
    print(f"Database stats: {stats}")

    return db


async def test_conversations(db: Database):
    """Test conversation storage and retrieval."""
    print("\n=== Testing Conversations ===")

    conv_store = ConversationStore(db)

    # Create a test conversation
    conv_id = await conv_store.create_conversation(
        active_agent="chat", metadata={"user": "test_user", "topic": "testing"}
    )
    print(f"Created conversation: {conv_id}")

    # Add some messages
    msg1_id = await conv_store.add_message(
        conversation_id=conv_id,
        role="user",
        content="Hello, I need help with Python.",
        tokens=10,
        cost=0.0001,
    )
    print(f"Added user message: {msg1_id}")

    msg2_id = await conv_store.add_message(
        conversation_id=conv_id,
        role="assistant",
        content="I'd be happy to help you with Python! What specific topic would you like to learn about?",
        agent="chat",
        tokens=25,
        cost=0.0005,
    )
    print(f"Added assistant message: {msg2_id}")

    msg3_id = await conv_store.add_message(
        conversation_id=conv_id,
        role="user",
        content="Can you explain list comprehensions?",
        tokens=8,
        cost=0.0001,
    )
    print(f"Added user message: {msg3_id}")

    msg4_id = await conv_store.add_message(
        conversation_id=conv_id,
        role="assistant",
        content="List comprehensions are a concise way to create lists in Python. Here's an example: squares = [x**2 for x in range(10)]",
        agent="chat",
        tokens=35,
        cost=0.0007,
    )
    print(f"Added assistant message: {msg4_id}")

    # Get conversation
    conv = await conv_store.get_conversation(conv_id)
    print(f"\nConversation: {conv}")

    # Get messages
    messages = await conv_store.get_messages(conv_id)
    print(f"\nMessages ({len(messages)}):")
    for msg in messages:
        print(f"  [{msg['role']}] {msg['content'][:50]}...")

    # Search conversations
    results = await conv_store.search_conversations("Python", limit=5)
    print(f"\nSearch results for 'Python': {len(results)} found")

    # Get stats
    stats = await conv_store.get_stats()
    print(f"\nConversation stats: {stats}")

    # End conversation
    await conv_store.end_conversation(
        conv_id, summary="Discussion about Python list comprehensions"
    )
    print(f"\nEnded conversation {conv_id}")

    return conv_store, conv_id


async def test_agent_state(db: Database):
    """Test agent state storage."""
    print("\n=== Testing Agent State ===")

    agent_store = AgentStateStore(db)

    # Save agent states
    await agent_store.save_agent_state(
        "chat", current_mode="conversational", config={"temperature": 0.7}
    )
    print("Saved chat agent state")

    await agent_store.save_agent_state(
        "code", current_mode="focused", config={"temperature": 0.3, "model": "gpt-4"}
    )
    print("Saved code agent state")

    # Get agent state
    state = await agent_store.get_agent_state("chat")
    print(f"\nChat agent state: {state}")

    # Get last active agent
    last_active = await agent_store.get_last_active_agent()
    print(f"Last active agent: {last_active}")

    # Create snapshot
    snapshot_id = await agent_store.create_snapshot(
        "agent",
        agent_name="chat",
        state_data={"mode": "conversational", "config": {"temperature": 0.7}},
        description="Test snapshot",
    )
    print(f"\nCreated snapshot: {snapshot_id}")

    # List snapshots
    snapshots = await agent_store.list_snapshots()
    print(f"Total snapshots: {len(snapshots)}")

    # Get stats
    stats = await agent_store.get_stats()
    print(f"\nAgent state stats: {stats}")

    return agent_store


async def test_file_tracking(db: Database, conv_id: str):
    """Test file tracking."""
    print("\n=== Testing File Tracking ===")

    file_tracker = FileTracker(db)

    # Track some file operations
    await file_tracker.track_file_operation(
        file_path="/path/to/main.py",
        action="read",
        conversation_id=conv_id,
        agent="code",
    )
    print("Tracked file read")

    await file_tracker.track_file_operation(
        file_path="/path/to/main.py",
        action="edit",
        conversation_id=conv_id,
        agent="code",
        diff="- old line\n+ new line",
    )
    print("Tracked file edit")

    await file_tracker.track_file_operation(
        file_path="/path/to/utils.py",
        action="create",
        conversation_id=conv_id,
        agent="code",
        diff="def helper():\n    pass",
    )
    print("Tracked file creation")

    # Get file history
    history = await file_tracker.get_file_history("/path/to/main.py")
    print(f"\nFile history for main.py: {len(history)} operations")

    # Get most edited files
    most_edited = await file_tracker.get_most_edited_files(limit=5)
    print(f"\nMost edited files: {most_edited}")

    # Get file blame
    blame = await file_tracker.get_file_blame("/path/to/main.py")
    print(f"\nFile blame: {blame}")

    # Get stats
    stats = await file_tracker.get_stats()
    print(f"\nFile tracking stats: {stats}")

    return file_tracker


async def test_preferences(db: Database):
    """Test preference storage."""
    print("\n=== Testing Preferences ===")

    pref_store = PreferenceStore(db)

    # Set some preferences
    await pref_store.set_preference("ui.theme", "dark", category="ui")
    await pref_store.set_preference("ui.verbosity", "normal", category="ui")
    await pref_store.set_preference("agent.default", "chat", category="agent")
    await pref_store.set_preference("provider.mode", "smart", category="provider")
    await pref_store.set_preference("cost.daily_limit", 10.0, category="cost")
    print("Set preferences")

    # Get preferences
    theme = await pref_store.get_preference("ui.theme")
    print(f"\nTheme: {theme}")

    # Get by category
    ui_prefs = await pref_store.get_ui_preferences()
    print(f"UI preferences: {ui_prefs}")

    # Get all preferences
    all_prefs = await pref_store.get_all_preferences()
    print(f"\nAll preferences: {all_prefs}")

    # Get stats
    stats = await pref_store.get_stats()
    print(f"\nPreference stats: {stats}")

    return pref_store


async def test_sessions(db: Database):
    """Test session management."""
    print("\n=== Testing Sessions ===")

    session_store = SessionStore(db)

    # Create a session
    session_id = await session_store.create_session(
        metadata={"user": "test_user", "platform": "cli"}
    )
    print(f"Created session: {session_id}")

    # Update session
    await session_store.update_session(
        active_agents=["chat", "code"], tokens=100, cost=0.05
    )
    print("Updated session")

    # Save session state
    await session_store.save_session_state(
        {"last_agent": "chat", "context": "discussing Python"}
    )
    print("Saved session state")

    # Get session
    session = await session_store.get_session(session_id)
    print(f"\nSession: {session}")

    # Get active session
    active = await session_store.get_active_session()
    print(f"Active session: {active['id'] if active else None}")

    # Get stats
    stats = await session_store.get_stats()
    print(f"\nSession stats: {stats}")

    # End session
    await session_store.end_session(metadata={"ended_by": "user"})
    print(f"\nEnded session {session_id}")

    return session_store


async def test_export_import(
    db: Database, conv_store: ConversationStore, conv_id: str
):
    """Test export and import operations."""
    print("\n=== Testing Export/Import ===")

    export_mgr = ExportManager(db, conv_store, export_dir="./storage/test_exports")

    # Export conversation to JSON
    json_path = await export_mgr.export_conversation_json(conv_id)
    print(f"Exported to JSON: {json_path}")

    # Export conversation to Markdown
    md_path = await export_mgr.export_conversation_markdown(conv_id)
    print(f"Exported to Markdown: {md_path}")

    # Create backup
    backup_path = await export_mgr.create_backup(compress=True)
    print(f"Created backup: {backup_path}")

    # Get export stats
    stats = await export_mgr.get_export_stats()
    print(f"\nExport stats: {stats}")

    # Test import
    import_mgr = ImportManager(db, conv_store, None)

    # Import the exported conversation (with skip strategy since it exists)
    result = await import_mgr.import_conversation_json(
        json_path, merge_strategy="skip"
    )
    print(f"\nImport result: {result}")

    # Verify import
    verification = await import_mgr.verify_import(conv_id)
    print(f"Verification: {verification}")

    return export_mgr, import_mgr


async def test_cleanup(db: Database):
    """Test cleanup operations."""
    print("\n=== Testing Cleanup ===")

    cleanup_mgr = CleanupManager(db)

    # Get cleanup recommendations
    recommendations = await cleanup_mgr.get_cleanup_recommendations()
    print(f"Cleanup recommendations: {recommendations}")

    # Analyze database size
    analysis = await cleanup_mgr.analyze_database_size()
    print(f"\nDatabase size analysis:")
    for table, info in analysis.items():
        if isinstance(info, dict) and "row_count" in info:
            print(f"  {table}: {info['row_count']} rows")

    # Cleanup orphaned data
    orphaned_messages = await cleanup_mgr.cleanup_orphaned_messages()
    orphaned_files = await cleanup_mgr.cleanup_orphaned_files()
    print(f"\nCleaned up {orphaned_messages} orphaned messages")
    print(f"Cleaned up {orphaned_files} orphaned files")

    # Vacuum database
    vacuum_result = await cleanup_mgr.vacuum_database()
    print(f"\nVacuum result: saved {vacuum_result['saved_mb']:.2f} MB")

    return cleanup_mgr


async def test_concurrent_access(db: Database):
    """Test concurrent database access."""
    print("\n=== Testing Concurrent Access ===")

    conv_store = ConversationStore(db)

    async def create_conversation(i: int):
        conv_id = await conv_store.create_conversation(
            active_agent=f"agent_{i}", metadata={"test": i}
        )
        await conv_store.add_message(
            conv_id, role="user", content=f"Test message {i}", tokens=5, cost=0.0001
        )
        return conv_id

    # Create multiple conversations concurrently
    tasks = [create_conversation(i) for i in range(10)]
    conv_ids = await asyncio.gather(*tasks)

    print(f"Created {len(conv_ids)} conversations concurrently")

    # Verify all were created
    stats = await conv_store.get_stats()
    print(f"Total conversations: {stats['total_conversations']}")


async def test_full_workflow():
    """Test complete storage workflow."""
    print("\n" + "=" * 60)
    print("STORAGE SYSTEM TEST SUITE")
    print("=" * 60)

    try:
        # Initialize database
        db = await test_database()

        # Test conversations
        conv_store, conv_id = await test_conversations(db)

        # Test agent state
        agent_store = await test_agent_state(db)

        # Test file tracking
        file_tracker = await test_file_tracking(db, conv_id)

        # Test preferences
        pref_store = await test_preferences(db)

        # Test sessions
        session_store = await test_sessions(db)

        # Test export/import
        export_mgr, import_mgr = await test_export_import(db, conv_store, conv_id)

        # Test cleanup
        cleanup_mgr = await test_cleanup(db)

        # Test concurrent access
        await test_concurrent_access(db)

        # Final stats
        print("\n" + "=" * 60)
        print("FINAL DATABASE STATS")
        print("=" * 60)

        db_stats = await db.get_stats()
        print(f"\nDatabase statistics:")
        for key, value in db_stats.items():
            print(f"  {key}: {value}")

        conv_stats = await conv_store.get_stats()
        print(f"\nConversation statistics:")
        for key, value in conv_stats.items():
            print(f"  {key}: {value}")

        print("\n" + "=" * 60)
        print("ALL TESTS PASSED!")
        print("=" * 60)

    except Exception as e:
        print(f"\n!!! TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
    finally:
        # Cleanup
        await db.close()
        print("\nDatabase closed.")


if __name__ == "__main__":
    asyncio.run(test_full_workflow())
