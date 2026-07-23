"""Local-first data persistence layer for AI Assistant.

This module provides comprehensive local storage for:
- Conversations and messages
- Agent state and configuration
- File change tracking
- User preferences
- Session management
- Usage statistics and cost tracking

All data is stored locally in SQLite with no cloud dependencies.
"""

from .database import Database
from .conversations import ConversationStore
from .agent_state import AgentStateStore
from .file_tracker import FileTracker
from .preferences import PreferenceStore
from .sessions import SessionStore
from .export import ExportManager
from .import_manager import ImportManager
from .cleanup import CleanupManager

__all__ = [
    "Database",
    "ConversationStore",
    "AgentStateStore",
    "FileTracker",
    "PreferenceStore",
    "SessionStore",
    "ExportManager",
    "ImportManager",
    "CleanupManager",
]
