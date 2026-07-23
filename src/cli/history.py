"""Conversation history management."""

from typing import Optional
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from ..storage.database import Database
from ..config.manager import ConfigManager

console = Console()


async def show_history(
    limit: int = 20,
    search: Optional[str] = None,
    export_path: Optional[Path] = None,
) -> None:
    """Show conversation history.

    Args:
        limit: Number of messages to show
        search: Optional search query
        export_path: Optional export file path
    """
    config = ConfigManager()
    db_path = config.get("storage.database_path", "storage/conversations.db")
    db = Database(db_path)

    # Get conversations
    conversations = db.list_conversations(limit=1)

    if not conversations:
        console.print("[yellow]No conversation history found[/yellow]")
        return

    # Get latest conversation
    conversation_id = conversations[0]["id"]
    messages = db.get_conversation_messages(conversation_id, limit=limit)

    if not messages:
        console.print("[yellow]No messages in conversation[/yellow]")
        return

    # Filter by search if provided
    if search:
        messages = [m for m in messages if search.lower() in m["content"].lower()]

    if not messages:
        console.print(f"[yellow]No messages found matching '{search}'[/yellow]")
        return

    # Display messages
    console.print(f"\n[bold]Conversation History ({len(messages)} messages)[/bold]\n")

    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")

        if role == "user":
            console.print(Panel(
                content,
                title=f"[blue]You[/blue] - {timestamp}",
                border_style="blue",
            ))
        else:
            console.print(Panel(
                Markdown(content),
                title=f"[green]Assistant[/green] - {timestamp}",
                border_style="green",
            ))

    # Export if requested
    if export_path:
        _export_history(messages, export_path)


def _export_history(messages: list, export_path: Path) -> None:
    """Export history to file.

    Args:
        messages: List of messages
        export_path: Export file path
    """
    try:
        with open(export_path, "w") as f:
            for msg in messages:
                f.write(f"## {msg['role'].title()}\n\n")
                f.write(f"{msg['content']}\n\n")
                f.write("---\n\n")

        console.print(f"[green]✓ History exported to {export_path}[/green]")
    except Exception as e:
        console.print(f"[red]Export failed: {e}[/red]")
