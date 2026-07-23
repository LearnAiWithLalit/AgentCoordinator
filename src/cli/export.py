"""Conversation export functionality."""

import json
from pathlib import Path
from typing import Optional
from datetime import datetime

from rich.console import Console

from ..storage.database import Database
from ..config.manager import ConfigManager

console = Console()


async def export_data(
    format: str,
    output_path: Path,
    session_id: Optional[str] = None,
) -> None:
    """Export conversation data.

    Args:
        format: Export format (json/markdown/html)
        output_path: Output file path
        session_id: Optional specific session ID
    """
    config = ConfigManager()
    db_path = config.get("storage.database_path", "storage/conversations.db")
    db = Database(db_path)

    # Get conversation
    if session_id:
        conversation = db.get_conversation(session_id)
        if not conversation:
            console.print(f"[red]Session {session_id} not found[/red]")
            return
    else:
        # Get latest conversation
        conversations = db.list_conversations(limit=1)
        if not conversations:
            console.print("[yellow]No conversations to export[/yellow]")
            return
        conversation = conversations[0]

    # Get messages
    messages = db.get_conversation_messages(conversation["id"])

    if not messages:
        console.print("[yellow]No messages to export[/yellow]")
        return

    # Export based on format
    if format == "json":
        _export_json(conversation, messages, output_path)
    elif format == "markdown":
        _export_markdown(conversation, messages, output_path)
    elif format == "html":
        _export_html(conversation, messages, output_path)
    else:
        console.print(f"[red]Unsupported format: {format}[/red]")
        console.print("Supported formats: json, markdown, html")


def _export_json(conversation: dict, messages: list, output_path: Path) -> None:
    """Export as JSON.

    Args:
        conversation: Conversation data
        messages: Message list
        output_path: Output path
    """
    data = {
        "conversation": conversation,
        "messages": messages,
        "exported_at": datetime.now().isoformat(),
    }

    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)


def _export_markdown(conversation: dict, messages: list, output_path: Path) -> None:
    """Export as Markdown.

    Args:
        conversation: Conversation data
        messages: Message list
        output_path: Output path
    """
    with open(output_path, "w") as f:
        # Header
        f.write(f"# Conversation Export\n\n")
        f.write(f"**Session ID:** {conversation['id']}\n")
        f.write(f"**Created:** {conversation.get('created_at', 'N/A')}\n")
        f.write(f"**Agent:** {conversation.get('agent', 'N/A')}\n")
        f.write(f"**Exported:** {datetime.now().isoformat()}\n\n")
        f.write("---\n\n")

        # Messages
        for msg in messages:
            role = msg["role"].title()
            content = msg["content"]
            timestamp = msg.get("timestamp", "")

            f.write(f"## {role}")
            if timestamp:
                f.write(f" - {timestamp}")
            f.write("\n\n")
            f.write(f"{content}\n\n")
            f.write("---\n\n")


def _export_html(conversation: dict, messages: list, output_path: Path) -> None:
    """Export as HTML.

    Args:
        conversation: Conversation data
        messages: Message list
        output_path: Output path
    """
    with open(output_path, "w") as f:
        f.write("<!DOCTYPE html>\n")
        f.write("<html>\n<head>\n")
        f.write("<meta charset='utf-8'>\n")
        f.write("<title>Conversation Export</title>\n")
        f.write("<style>\n")
        f.write("""
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
            .header { background: #f0f0f0; padding: 20px; border-radius: 5px; margin-bottom: 20px; }
            .message { margin-bottom: 20px; padding: 15px; border-radius: 5px; }
            .user { background: #e3f2fd; }
            .assistant { background: #f1f8e9; }
            .role { font-weight: bold; margin-bottom: 10px; }
            .timestamp { color: #666; font-size: 0.9em; }
            .content { white-space: pre-wrap; }
        """)
        f.write("</style>\n</head>\n<body>\n")

        # Header
        f.write("<div class='header'>\n")
        f.write("<h1>Conversation Export</h1>\n")
        f.write(f"<p><strong>Session ID:</strong> {conversation['id']}</p>\n")
        f.write(f"<p><strong>Created:</strong> {conversation.get('created_at', 'N/A')}</p>\n")
        f.write(f"<p><strong>Agent:</strong> {conversation.get('agent', 'N/A')}</p>\n")
        f.write(f"<p><strong>Exported:</strong> {datetime.now().isoformat()}</p>\n")
        f.write("</div>\n")

        # Messages
        for msg in messages:
            role = msg["role"]
            content = msg["content"].replace("<", "&lt;").replace(">", "&gt;")
            timestamp = msg.get("timestamp", "")

            f.write(f"<div class='message {role}'>\n")
            f.write(f"<div class='role'>{role.title()}")
            if timestamp:
                f.write(f" <span class='timestamp'>({timestamp})</span>")
            f.write("</div>\n")
            f.write(f"<div class='content'>{content}</div>\n")
            f.write("</div>\n")

        f.write("</body>\n</html>\n")
