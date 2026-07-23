"""Keyboard shortcuts and bindings."""

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys


def create_keybindings() -> KeyBindings:
    """Create custom key bindings for the CLI.

    Returns:
        KeyBindings instance
    """
    kb = KeyBindings()

    @kb.add(Keys.ControlD)
    def exit_app(event):
        """Exit application on Ctrl-D."""
        event.app.exit()

    @kb.add(Keys.ControlC)
    def interrupt(event):
        """Interrupt current operation on Ctrl-C."""
        raise KeyboardInterrupt()

    @kb.add(Keys.ControlL)
    def clear_screen(event):
        """Clear screen on Ctrl-L."""
        event.app.renderer.clear()

    @kb.add(Keys.ControlR)
    def reverse_search(event):
        """Start reverse history search on Ctrl-R."""
        event.app.current_buffer.start_history_search()

    @kb.add("escape", "c")
    def clear_input(event):
        """Clear input on Esc+C."""
        event.app.current_buffer.reset()

    @kb.add("escape", "h")
    def show_help(event):
        """Show help on Esc+H."""
        # This would trigger help display
        pass

    return kb


# Common keyboard shortcuts documentation
SHORTCUTS = {
    "Ctrl-D": "Exit session",
    "Ctrl-C": "Interrupt current operation",
    "Ctrl-L": "Clear screen",
    "Ctrl-R": "Search command history",
    "↑/↓": "Browse command history",
    "Tab": "Auto-complete commands",
    "Esc+C": "Clear current input",
    "Esc+H": "Show help",
}


def get_shortcuts_help() -> str:
    """Get formatted shortcuts help text.

    Returns:
        Formatted help string
    """
    lines = ["[bold]Keyboard Shortcuts:[/bold]\n"]
    for key, description in SHORTCUTS.items():
        lines.append(f"  [cyan]{key:12}[/cyan] {description}")
    return "\n".join(lines)
