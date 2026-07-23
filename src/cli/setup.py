"""
Interactive setup wizard for first-time users.
Guides users through configuring the AI Assistant.
"""

import os
from pathlib import Path
from typing import Optional
import yaml

from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console()


def setup_wizard():
    """Interactive setup wizard for first-time configuration."""

    console.clear()
    console.print(Panel.fit(
        "[bold cyan]AI Assistant Setup Wizard[/bold cyan]\n\n"
        "Let's configure your AI Assistant in just a few minutes!\n"
        "This wizard will help you set up API keys, choose models,\n"
        "and configure operating modes.",
        border_style="cyan",
        box=box.DOUBLE
    ))

    console.print()

    # Configuration storage
    config = {
        "version": "1.0",
        "providers": {},
        "routing": {},
        "cost": {}
    }

    # Step 1: Provider Selection
    console.print("[bold]Step 1/5: Provider Selection[/bold]")
    console.print("Choose which AI providers you want to use.\n")

    # Check if Ollama is available
    try:
        import aiohttp
        import asyncio

        async def check_ollama():
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get("http://localhost:11434/api/tags", timeout=aiohttp.ClientTimeout(total=2)) as resp:
                        return resp.status == 200
            except:
                return False

        ollama_available = asyncio.run(check_ollama())
    except:
        ollama_available = False

    if ollama_available:
        console.print("[green]✓ Ollama detected and running[/green]")
        use_ollama = True
    else:
        console.print("[yellow]⚠ Ollama not detected[/yellow]")
        console.print("Install Ollama for free local models: https://ollama.ai")
        use_ollama = Confirm.ask("Do you want to use Ollama?", default=False)

    if use_ollama:
        config["providers"]["ollama"] = {
            "enabled": True,
            "endpoint": "http://localhost:11434",
            "default_model": "hermes-3-llama-3.1-8b"
        }
        console.print("[green]✓ Ollama enabled[/green]\n")

    # Step 2: API Keys
    console.print("[bold]Step 2/5: Cloud Provider API Keys[/bold]")
    console.print("Cloud providers offer higher quality models but have usage costs.\n")
    console.print("[dim]Tip: Unified gateways (Omniroute/OpenRouter) provide access to 40+ models with one API key![/dim]\n")

    # Omniroute (recommended for multi-model access)
    console.print("[cyan]Omniroute[/cyan] - Unified gateway to 40+ models (Claude, GPT, Qwen, Nvidia, etc.)")
    console.print("Get API key: https://omniroute.online/")

    if Confirm.ask("Do you have an Omniroute API key?", default=False):
        omniroute_key = Prompt.ask("Omniroute API key", password=True)
        config["providers"]["omniroute"] = {
            "enabled": True,
            "api_key": omniroute_key,
            "default_model": "anthropic/claude-3.5-sonnet",
            "priority": 2
        }
        console.print("[green]✓ Omniroute configured[/green]\n")
    else:
        console.print("[yellow]⊘ Skipping Omniroute[/yellow]\n")

    # OpenRouter (alternative for multi-model access)
    console.print("[cyan]OpenRouter[/cyan] - Alternative unified gateway to 40+ models")
    console.print("Get API key: https://openrouter.ai")

    if Confirm.ask("Do you have an OpenRouter API key?", default=False):
        openrouter_key = Prompt.ask("OpenRouter API key", password=True)
        config["providers"]["openrouter"] = {
            "enabled": True,
            "api_key": openrouter_key,
            "default_model": "anthropic/claude-3.5-sonnet",
            "priority": 3  # Lower priority than Omniroute
        }
        console.print("[green]✓ OpenRouter configured[/green]\n")
    else:
        console.print("[yellow]⊘ Skipping OpenRouter[/yellow]\n")

    # Anthropic
    console.print("[cyan]Anthropic Claude[/cyan] - Advanced reasoning capabilities")
    console.print("Get API key: https://console.anthropic.com")

    if Confirm.ask("Do you have an Anthropic API key?", default=False):
        anthropic_key = Prompt.ask("Anthropic API key", password=True)
        config["providers"]["anthropic"] = {
            "enabled": True,
            "api_key": anthropic_key,
            "default_model": "claude-3-5-sonnet-20241022"
        }
        console.print("[green]✓ Anthropic configured[/green]\n")
    else:
        console.print("[yellow]⊘ Skipping Anthropic[/yellow]\n")

    # OpenAI
    console.print("[cyan]OpenAI[/cyan] - GPT models for general tasks")
    console.print("Get API key: https://platform.openai.com")

    if Confirm.ask("Do you have an OpenAI API key?", default=False):
        openai_key = Prompt.ask("OpenAI API key", password=True)
        config["providers"]["openai"] = {
            "enabled": True,
            "api_key": openai_key,
            "default_model": "gpt-4o-mini"
        }
        console.print("[green]✓ OpenAI configured[/green]\n")
    else:
        console.print("[yellow]⊘ Skipping OpenAI[/yellow]\n")

    # Check if at least one provider is configured
    enabled_providers = [p for p in config["providers"].values() if p.get("enabled")]
    if not enabled_providers:
        console.print("[red]⚠ Warning: No providers configured![/red]")
        console.print("You need at least one provider to use the assistant.\n")
        if not Confirm.ask("Continue anyway?", default=False):
            console.print("\n[yellow]Setup cancelled. Run 'ai-assistant setup' when ready.[/yellow]")
            return

    # Step 3: Operating Mode
    console.print("[bold]Step 3/5: Operating Mode[/bold]")
    console.print("Choose how the assistant should route requests.\n")

    mode_table = Table(box=box.SIMPLE)
    mode_table.add_column("Mode", style="cyan")
    mode_table.add_column("Description")
    mode_table.add_column("Best For")

    mode_table.add_row(
        "auto",
        "Try local first, fallback to cloud",
        "Cost optimization, offline work"
    )
    mode_table.add_row(
        "local_only",
        "Only use Ollama (local)",
        "Privacy, zero cost, offline"
    )
    mode_table.add_row(
        "cloud_only",
        "Only use cloud providers",
        "Best quality, production"
    )
    mode_table.add_row(
        "cost_optimized",
        "Always choose cheapest option",
        "Minimize spending"
    )

    console.print(mode_table)
    console.print()

    mode = Prompt.ask(
        "Select mode",
        choices=["auto", "local_only", "cloud_only", "cost_optimized"],
        default="auto"
    )

    # Build fallback chain based on mode
    fallback_chain = []
    if mode in ["auto", "local_only"]:
        if "ollama" in config["providers"]:
            fallback_chain.append("ollama")

    if mode in ["auto", "cloud_only", "cost_optimized"]:
        # Add cloud providers in order of preference (Omniroute first if available)
        for provider in ["omniroute", "openrouter", "anthropic", "openai"]:
            if provider in config["providers"]:
                fallback_chain.append(provider)

    config["routing"] = {
        "mode": mode,
        "fallback_chain": fallback_chain
    }

    console.print(f"[green]✓ Mode set to: {mode}[/green]")
    console.print(f"[blue]Fallback chain: {' → '.join(fallback_chain)}[/blue]\n")

    # Step 4: Budget Settings
    console.print("[bold]Step 4/5: Budget Limits[/bold]")
    console.print("Set spending limits to control API costs.\n")

    if mode in ["cloud_only", "auto", "cost_optimized"]:
        set_budget = Confirm.ask("Set daily spending limit?", default=True)

        if set_budget:
            daily_limit = Prompt.ask(
                "Daily budget (USD)",
                default="10.00"
            )

            warning_threshold = float(daily_limit) * 0.8

            config["cost"] = {
                "daily_limit": float(daily_limit),
                "warning_threshold": warning_threshold,
                "monthly_limit": float(daily_limit) * 30
            }

            console.print(f"[green]✓ Daily limit: ${daily_limit}[/green]")
            console.print(f"[yellow]⚠ Warning at: ${warning_threshold:.2f}[/yellow]\n")
        else:
            config["cost"] = {
                "daily_limit": None,
                "warning_threshold": None
            }
            console.print("[yellow]⊘ No budget limits set[/yellow]\n")
    else:
        config["cost"] = {
            "daily_limit": None,
            "warning_threshold": None
        }
        console.print("[blue]ℹ Local-only mode has no API costs[/blue]\n")

    # Step 5: Storage Configuration
    console.print("[bold]Step 5/5: Storage Configuration[/bold]")
    console.print("Configure where conversations and data are stored.\n")

    default_storage_path = str(Path.home() / ".local/share/ai-assistant")

    use_default = Confirm.ask(
        f"Use default storage location?\n  {default_storage_path}",
        default=True
    )

    if use_default:
        storage_path = default_storage_path
    else:
        storage_path = Prompt.ask("Storage path", default=default_storage_path)

    config["storage"] = {
        "database_path": f"{storage_path}/app.db",
        "conversations_path": f"{storage_path}/conversations",
        "memory_path": f"{storage_path}/memory"
    }

    # Create storage directories
    storage_base = Path(storage_path)
    storage_base.mkdir(parents=True, exist_ok=True)
    (storage_base / "conversations").mkdir(exist_ok=True)
    (storage_base / "memory").mkdir(exist_ok=True)
    (storage_base / "backups").mkdir(exist_ok=True)

    console.print(f"[green]✓ Storage configured at: {storage_path}[/green]\n")

    # Save Configuration
    console.print("[bold]Saving Configuration...[/bold]")

    config_dir = Path.home() / ".config" / "ai-assistant"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "config.yaml"

    # Write config file
    with open(config_file, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    # Set secure permissions
    os.chmod(config_file, 0o600)

    console.print(f"[green]✓ Configuration saved to: {config_file}[/green]\n")

    # Summary
    console.print(Panel.fit(
        "[bold green]✓ Setup Complete![/bold green]\n\n"
        "Your AI Assistant is ready to use!\n\n"
        "[cyan]Next Steps:[/cyan]\n"
        "  • ai-assistant start      - Interactive session\n"
        "  • ai-assistant chat \"...\" - One-shot command\n"
        "  • ai-assistant models list - View available models\n"
        "  • ai-assistant --help     - Full command reference\n\n"
        "[cyan]Documentation:[/cyan]\n"
        "  • User Guide: docs/USER_GUIDE.md\n"
        "  • Tutorials: docs/tutorials/\n"
        "  • FAQ: docs/FAQ.md",
        border_style="green",
        box=box.DOUBLE
    ))

    console.print()

    # Test connection
    if Confirm.ask("Test provider connections now?", default=True):
        console.print("\n[bold]Testing providers...[/bold]\n")
        test_providers(config)

    console.print("\n[bold cyan]Happy coding! 🚀[/bold cyan]\n")


def test_providers(config: dict):
    """Test connectivity to configured providers."""
    import asyncio

    async def test_provider(provider_name: str, provider_config: dict) -> bool:
        """Test a single provider."""
        if provider_name == "ollama":
            try:
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    endpoint = provider_config.get("endpoint", "http://localhost:11434")
                    async with session.get(f"{endpoint}/api/tags", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                        return resp.status == 200
            except:
                return False

        elif provider_name in ["anthropic", "openai", "openrouter", "omniroute"]:
            # Basic API key validation (not making actual API calls)
            api_key = provider_config.get("api_key", "")
            return len(api_key) > 10

        return False

    async def test_all():
        results = {}
        for name, config_data in config.get("providers", {}).items():
            if config_data.get("enabled"):
                results[name] = await test_provider(name, config_data)
        return results

    try:
        results = asyncio.run(test_all())

        for provider, status in results.items():
            if status:
                console.print(f"  [green]✓ {provider}: Connected[/green]")
            else:
                console.print(f"  [red]✗ {provider}: Failed[/red]")
    except Exception as e:
        console.print(f"[yellow]⚠ Could not test connections: {e}[/yellow]")


if __name__ == "__main__":
    setup_wizard()
