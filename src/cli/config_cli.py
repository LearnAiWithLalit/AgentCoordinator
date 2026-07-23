"""Configuration CLI commands."""

import typer
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from ..config.manager import ConfigManager

console = Console()
config_app = typer.Typer(name="config", help="Configuration management commands")


@config_app.command("show")
def show_config(
    section: Optional[str] = typer.Argument(None, help="Specific section to show"),
) -> None:
    """Display current configuration."""
    config = ConfigManager()
    display_config(config, section)


@config_app.command("get")
def get_config(
    key: str = typer.Argument(..., help="Configuration key to retrieve"),
) -> None:
    """Get a specific configuration value."""
    config = ConfigManager()

    try:
        value = config.get(key)
        console.print(f"[cyan]{key}:[/cyan] {value}")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@config_app.command("set")
def set_config(
    key: str = typer.Argument(..., help="Configuration key"),
    value: str = typer.Argument(..., help="Configuration value"),
    config_path: Optional[Path] = typer.Option(None, "--config", "-c"),
) -> None:
    """Set a configuration value."""
    config = ConfigManager(config_path)

    try:
        config.set(key, value)
        config.save()
        console.print(f"[green]✓ Set {key} = {value}[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@config_app.command("reset")
def reset_config(
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
) -> None:
    """Reset configuration to defaults."""
    if not force:
        confirm = Confirm.ask("Reset all configuration to defaults?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            return

    config = ConfigManager()
    config.reset_to_defaults()
    console.print("[green]✓ Configuration reset to defaults[/green]")


@config_app.command("validate")
def validate_config(
    config_path: Optional[Path] = typer.Option(None, "--config", "-c"),
) -> None:
    """Validate configuration file."""
    try:
        config = ConfigManager(config_path)
        errors = config.validate()

        if not errors:
            console.print("[green]✓ Configuration is valid[/green]")
        else:
            console.print("[red]Configuration has errors:[/red]")
            for error in errors:
                console.print(f"  • {error}")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@config_app.command("export")
def export_config(
    output: Path = typer.Argument(..., help="Output file path"),
) -> None:
    """Export configuration to file."""
    config = ConfigManager()

    try:
        config.export_to_file(output)
        console.print(f"[green]✓ Configuration exported to {output}[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@config_app.command("import")
def import_config(
    input_path: Path = typer.Argument(..., help="Input file path"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
) -> None:
    """Import configuration from file."""
    if not force:
        confirm = Confirm.ask(f"Import configuration from {input_path}?")
        if not confirm:
            console.print("[yellow]Cancelled[/yellow]")
            return

    try:
        config = ConfigManager()
        config.import_from_file(input_path)
        console.print(f"[green]✓ Configuration imported from {input_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@config_app.command("edit")
def edit_config() -> None:
    """Interactive configuration editor."""
    config = ConfigManager()
    interactive_config_editor(config)


def display_config(config: Optional[ConfigManager] = None, section: Optional[str] = None) -> None:
    """Display configuration in formatted tables.

    Args:
        config: Configuration manager instance
        section: Optional specific section to display
    """
    if config is None:
        config = ConfigManager()

    config_data = config.get_all()

    if section:
        # Display specific section
        if section in config_data:
            _display_section(section, config_data[section])
        else:
            console.print(f"[red]Section '{section}' not found[/red]")
    else:
        # Display all sections
        console.print("\n[bold cyan]Current Configuration[/bold cyan]\n")

        # Mode and model
        _display_section("General", {
            "mode": config_data.get("mode", "balanced"),
            "model": config_data.get("model", "auto"),
        })

        # Providers
        if "providers" in config_data:
            _display_providers(config_data["providers"])

        # Budget
        if "budget" in config_data:
            _display_section("Budget", config_data["budget"])

        # Storage
        if "storage" in config_data:
            _display_section("Storage", config_data["storage"])


def _display_section(name: str, data: dict) -> None:
    """Display a configuration section.

    Args:
        name: Section name
        data: Section data
    """
    table = Table(title=name, show_header=True, header_style="bold cyan")
    table.add_column("Key", style="cyan", width=25)
    table.add_column("Value", style="white")

    for key, value in data.items():
        if isinstance(value, dict):
            value = str(value)
        table.add_row(key, str(value))

    console.print(table)
    console.print()


def _display_providers(providers: dict) -> None:
    """Display providers configuration.

    Args:
        providers: Providers configuration
    """
    table = Table(title="Providers", show_header=True, header_style="bold cyan")
    table.add_column("Provider", style="cyan", width=15)
    table.add_column("Enabled", style="green", width=10)
    table.add_column("Priority", style="yellow", width=10)
    table.add_column("Model", style="white")

    for name, config in providers.items():
        if isinstance(config, dict):
            enabled = "✓" if config.get("enabled", False) else "○"
            priority = str(config.get("priority", 0))
            model = config.get("model", "N/A")
            table.add_row(name, enabled, priority, model)

    console.print(table)
    console.print()


def interactive_config_editor(config: ConfigManager) -> None:
    """Interactive configuration editor.

    Args:
        config: Configuration manager instance
    """
    console.print("\n[bold cyan]Interactive Configuration Editor[/bold cyan]\n")
    console.print("Press Ctrl-C to exit without saving\n")

    try:
        while True:
            console.print("\n[bold]What would you like to configure?[/bold]")
            console.print("1. Operating Mode")
            console.print("2. Model Selection")
            console.print("3. Providers")
            console.print("4. Budget Limits")
            console.print("5. Save and Exit")
            console.print("6. Exit without Saving")

            choice = Prompt.ask("\nChoice", choices=["1", "2", "3", "4", "5", "6"])

            if choice == "1":
                _edit_mode(config)
            elif choice == "2":
                _edit_model(config)
            elif choice == "3":
                _edit_providers(config)
            elif choice == "4":
                _edit_budget(config)
            elif choice == "5":
                config.save()
                console.print("[green]✓ Configuration saved[/green]")
                break
            elif choice == "6":
                console.print("[yellow]Exited without saving[/yellow]")
                break

    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")


def _edit_mode(config: ConfigManager) -> None:
    """Edit operating mode.

    Args:
        config: Configuration manager instance
    """
    modes = ["balanced", "performance", "cost_optimized", "local_only"]
    current = config.get("mode", "balanced")

    console.print(f"\n[dim]Current mode: {current}[/dim]")
    console.print("\n[bold]Available modes:[/bold]")
    for i, mode in enumerate(modes, 1):
        console.print(f"{i}. {mode}")

    choice = Prompt.ask("\nSelect mode", choices=[str(i) for i in range(1, len(modes) + 1)])
    selected_mode = modes[int(choice) - 1]

    config.set("mode", selected_mode)
    console.print(f"[green]✓ Mode set to {selected_mode}[/green]")


def _edit_model(config: ConfigManager) -> None:
    """Edit model selection.

    Args:
        config: Configuration manager instance
    """
    current = config.get("model", "auto")
    console.print(f"\n[dim]Current model: {current}[/dim]")

    model = Prompt.ask("\nEnter model name (or 'auto' for automatic selection)")
    config.set("model", model)
    console.print(f"[green]✓ Model set to {model}[/green]")


def _edit_providers(config: ConfigManager) -> None:
    """Edit provider settings.

    Args:
        config: Configuration manager instance
    """
    providers = config.get("providers", {})

    console.print("\n[bold]Providers:[/bold]")
    provider_list = list(providers.keys())
    for i, name in enumerate(provider_list, 1):
        enabled = providers[name].get("enabled", False)
        status = "✓" if enabled else "○"
        console.print(f"{i}. {name} {status}")

    choice = Prompt.ask(
        "\nSelect provider to toggle",
        choices=[str(i) for i in range(1, len(provider_list) + 1)]
    )

    provider_name = provider_list[int(choice) - 1]
    current_enabled = providers[provider_name].get("enabled", False)
    new_enabled = not current_enabled

    config.set(f"providers.{provider_name}.enabled", new_enabled)
    status = "enabled" if new_enabled else "disabled"
    console.print(f"[green]✓ {provider_name} {status}[/green]")


def _edit_budget(config: ConfigManager) -> None:
    """Edit budget limits.

    Args:
        config: Configuration manager instance
    """
    daily_limit = config.get("budget.daily_limit", 10.0)
    monthly_limit = config.get("budget.monthly_limit", 100.0)

    console.print(f"\n[dim]Current daily limit: ${daily_limit}[/dim]")
    console.print(f"[dim]Current monthly limit: ${monthly_limit}[/dim]\n")

    console.print("[bold]What would you like to set?[/bold]")
    console.print("1. Daily limit")
    console.print("2. Monthly limit")
    console.print("3. Both")

    choice = Prompt.ask("Choice", choices=["1", "2", "3"])

    if choice in ["1", "3"]:
        new_daily = Prompt.ask("Enter daily limit", default=str(daily_limit))
        config.set("budget.daily_limit", float(new_daily))
        console.print(f"[green]✓ Daily limit set to ${new_daily}[/green]")

    if choice in ["2", "3"]:
        new_monthly = Prompt.ask("Enter monthly limit", default=str(monthly_limit))
        config.set("budget.monthly_limit", float(new_monthly))
        console.print(f"[green]✓ Monthly limit set to ${new_monthly}[/green]")
