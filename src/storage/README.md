"""
Local-First Data Persistence Layer
====================================

A comprehensive SQLite-based storage system for the AI Assistant providing:
- Conversation and message persistence
- Agent state management
- File change tracking
- User preferences storage
- Session management
- Usage statistics tracking
- Export/import capabilities
- Data cleanup and maintenance

Installation
------------

Install required dependencies:

```bash
pip install aiosqlite
```

Quick Start
-----------

```python
import asyncio
from src.storage import Database, ConversationStore

async def main():
    # Initialize database
    db = Database("./storage/ai-assistant.db")
    await db.initialize()
    
    # Create conversation store
    conv_store = ConversationStore(db)
    
    # Create a conversation
    conv_id = await conv_store.create_conversation(active_agent="chat")
    
    # Add messages
    await conv_store.add_message(
        conversation_id=conv_id,
        role="user",
        content="Hello!",
        tokens=5,
        cost=0.0001
    )
    
    # Get conversation
    conv = await conv_store.get_conversation(conv_id)
    print(conv)
    
    await db.close()

asyncio.run(main())
```

Components
----------

### Database (database.py)
- SQLite connection management with async support
- Schema migrations (v1: core tables, v2: file tracking)
- Connection pooling
- Transaction support
- Automatic backups on startup

### ConversationStore (conversations.py)
- Create and manage conversations
- Add messages with full metadata
- Search conversations (full-text search)
- Export to JSON/Markdown
- Get conversation statistics

### AgentStateStore (agent_state.py)
- Save/restore agent state
- Configuration persistence
- State snapshots
- Restore from snapshots

### FileTracker (file_tracker.py)
- Track file operations (read, write, edit, delete, create)
- File history with diffs
- File blame (which agent modified what)
- Modification pattern analysis

### PreferenceStore (preferences.py)
- Store user preferences by category
- Default preference loading
- Export/import preferences
- Category-based retrieval

### SessionStore (sessions.py)
- Session lifecycle management
- Track active agents
- Token and cost tracking per session
- Session state save/restore for resume

### ExportManager (export.py)
- Export conversations (JSON, Markdown)
- Export usage statistics (CSV)
- Full database backup (compressed)
- Automatic backup with retention

### ImportManager (import_manager.py)
- Import conversations from JSON/Markdown
- Import usage statistics from CSV
- Restore from backup
- Merge strategies (skip, update, keep_both, overwrite)

### CleanupManager (cleanup.py)
- Cleanup old conversations/sessions/files
- Remove orphaned data
- Database vacuum
- Compression of old backups
- Cleanup recommendations

Database Schema
---------------

### Conversations
- id, started_at, ended_at, total_turns, total_tokens, total_cost
- active_agent, metadata

### Messages
- id, conversation_id, timestamp, role, agent, content
- tokens, cost, metadata
- Full-text search index

### Agent State
- agent_name, current_mode, config, last_active, session_count

### Files Edited
- id, conversation_id, file_path, timestamp, action
- diff, agent

### Usage Stats
- id, date, provider, agent, model
- input_tokens, output_tokens, cost, request_count

### Preferences
- key, value, category, updated_at

### Sessions
- id, started_at, ended_at, active_agents
- total_tokens, total_cost, metadata

### State Snapshots
- id, created_at, snapshot_type, agent_name
- state_data, description

Configuration
-------------

Edit `config/storage.yaml`:

```yaml
storage:
  database_path: ./storage/ai-assistant.db
  backup_dir: ./storage/backups
  export_dir: ./storage/exports
  
  connection_pool_size: 5
  query_timeout_seconds: 30.0
  
  conversation_retention_days: 365
  backup_retention_count: 30
  
  auto_backup: true
  backup_on_startup: true
  backup_frequency: daily
  
  auto_cleanup: true
  cleanup_frequency: weekly
```

Testing
-------

Run the test suite:

```bash
python examples/test_storage.py
```

Run the integration demo:

```bash
python examples/storage_integration.py
```

Examples
--------

### Complete Workflow

```python
from examples.storage_integration import StorageManager

# Initialize
storage = StorageManager()
await storage.initialize()

# Start session
session_id = await storage.start_session(metadata={"user": "alice"})

# Create conversation
conv_id = await storage.conversations.create_conversation(active_agent="chat")

# Process turn
await storage.process_turn(
    conversation_id=conv_id,
    user_message="Hello!",
    assistant_response="Hi there!",
    agent="chat",
    tokens={"input": 5, "output": 10},
    cost=0.0003,
    files_touched=[{"path": "test.py", "action": "read"}]
)

# Export
await storage.export_manager.export_conversation_json(conv_id)

# Cleanup
await storage.daily_maintenance()

# Close
await storage.close()
```

### Search Conversations

```python
results = await conv_store.search_conversations("Python", limit=10)
for result in results:
    print(f"{result['id']}: {result['snippet']}")
```

### File History

```python
history = await file_tracker.get_file_history("main.py", limit=10)
for op in history:
    print(f"{op['timestamp']}: {op['action']} by {op['agent']}")
```

### Cleanup Operations

```python
# Get recommendations
recommendations = await cleanup_manager.get_cleanup_recommendations()

# Cleanup old data
results = await cleanup_manager.cleanup_all(retention_days=365)

# Vacuum database
vacuum_result = await cleanup_manager.vacuum_database()
```

Features
--------

✓ Local-first (no cloud dependencies)
✓ Async/await with aiosqlite
✓ Full-text search on messages
✓ Transaction support
✓ Automatic schema migrations
✓ Backup on startup
✓ Export to multiple formats
✓ Import with merge strategies
✓ Automatic cleanup
✓ Privacy-focused
✓ Efficient indexing
✓ Connection pooling

Privacy & Security
------------------

- All data stored locally in SQLite
- No cloud synchronization
- Optional encryption for sensitive data (future)
- Clear data deletion
- Exclude sensitive fields from backups
- Audit log of data access

Maintenance
-----------

### Daily Tasks
- Create automatic backup
- Cleanup temporary files
- Check for orphaned data

### Weekly Tasks
- Full cleanup (retention policies)
- Compress old backups
- Vacuum database
- Rebuild FTS index

### Monthly Tasks
- Analyze database size
- Review cleanup recommendations
- Archive old conversations

Performance
-----------

- Connection pooling (default: 5 connections)
- Indexed queries for fast retrieval
- Batch operations for bulk inserts
- FTS5 for full-text search
- Automatic VACUUM for optimization

Integration
-----------

Integrates with:
- Agent Framework (Task #4) - state persistence
- Provider Router (Task #2) - usage logging
- Memory Agent (Task #8) - coordination
- Token Tracking (Task #9) - shared usage stats

License
-------

Part of the AI Assistant project.

"""
