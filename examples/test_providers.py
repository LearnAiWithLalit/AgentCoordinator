"""Example and test script for provider abstraction layer."""

import asyncio
import os
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config
from src.providers import (
    OllamaProvider,
    AnthropicProvider,
    OpenAIProvider,
    ProviderRouter,
    RoutingMode,
)

console = Console()


async def test_single_provider(provider_name: str, provider, messages: list[dict]):
    """Test a single provider."""
    console.print(f"\n[bold cyan]Testing {provider_name}...[/bold cyan]")

    try:
        # Health check
        is_healthy = await provider.health_check()
        console.print(f"Health: {'✓ Healthy' if is_healthy else '✗ Unhealthy'}", style="green" if is_healthy else "red")

        if not is_healthy:
            return

        # Regular chat
        console.print("\n[yellow]Sending chat request...[/yellow]")
        response = await provider.chat(messages)

        console.print(Panel(
            f"[bold]Response:[/bold]\n{response.content}\n\n"
            f"[dim]Model: {response.model}\n"
            f"Tokens: {response.tokens_used}\n"
            f"Cost: ${response.cost:.4f}[/dim]",
            title=f"{provider_name} Response",
            border_style="cyan"
        ))

        # Streaming chat
        console.print("\n[yellow]Testing streaming...[/yellow]")
        console.print("Stream: ", end="")

        stream_messages = [{"role": "user", "content": "Count from 1 to 5, one number per line."}]

        async for chunk in provider.stream_chat(stream_messages):
            if chunk.content:
                console.print(chunk.content, end="", style="cyan")

            if chunk.finish_reason:
                console.print(f"\n[dim]Finish reason: {chunk.finish_reason}[/dim]")
                break

        console.print(f"[green]✓ {provider_name} tests passed[/green]")

    except Exception as e:
        console.print(f"[red]✗ {provider_name} failed: {str(e)}[/red]")


async def test_router_failover():
    """Test router with automatic failover."""
    console.print("\n[bold magenta]Testing Router with Failover[/bold magenta]")

    # Load config
    config = load_config()

    # Initialize all available providers
    providers = []

    if config.ollama.enabled:
        try:
            providers.append(OllamaProvider(config.ollama.dict()))
            console.print("[green]✓ Ollama provider initialized[/green]")
        except Exception as e:
            console.print(f"[yellow]⚠ Ollama skipped: {e}[/yellow]")

    if config.anthropic.enabled and config.anthropic.api_key:
        try:
            providers.append(AnthropicProvider(config.anthropic.dict()))
            console.print("[green]✓ Anthropic provider initialized[/green]")
        except Exception as e:
            console.print(f"[yellow]⚠ Anthropic skipped: {e}[/yellow]")

    if config.openai.enabled and config.openai.api_key:
        try:
            providers.append(OpenAIProvider(config.openai.dict()))
            console.print("[green]✓ OpenAI provider initialized[/green]")
        except Exception as e:
            console.print(f"[yellow]⚠ OpenAI skipped: {e}[/yellow]")

    if not providers:
        console.print("[red]✗ No providers available. Configure at least one provider.[/red]")
        return

    # Create router in AUTO mode
    router = ProviderRouter(
        providers=providers,
        mode=RoutingMode.AUTO,
        max_retries=2,
        cost_limit=1.0,  # $1 limit for testing
    )

    # Test messages
    messages = [
        {"role": "user", "content": "What is the capital of France? Answer in one word."}
    ]

    # Test 1: Basic request with failover
    console.print("\n[yellow]Test 1: Basic request with automatic failover[/yellow]")
    try:
        response = await router.chat(messages)
        console.print(Panel(
            f"[bold]Provider:[/bold] {response.provider}\n"
            f"[bold]Model:[/bold] {response.model}\n"
            f"[bold]Response:[/bold] {response.content}\n"
            f"[bold]Tokens:[/bold] {response.tokens_used}\n"
            f"[bold]Cost:[/bold] ${response.cost:.4f}",
            title="Router Response",
            border_style="magenta"
        ))
    except Exception as e:
        console.print(f"[red]✗ Router failed: {e}[/red]")
        return

    # Test 2: Streaming with failover
    console.print("\n[yellow]Test 2: Streaming with failover[/yellow]")
    console.print("Stream: ", end="")

    stream_messages = [{"role": "user", "content": "Write a three-word sentence about AI."}]

    try:
        async for chunk in router.stream_chat(stream_messages):
            if chunk.content:
                console.print(chunk.content, end="", style="magenta")

            if chunk.finish_reason:
                if chunk.metadata:
                    console.print(f"\n[dim]Tokens: {chunk.metadata.get('total_tokens', 'N/A')}, "
                                f"Cost: ${chunk.metadata.get('cost', 0):.4f}[/dim]")
                break
    except Exception as e:
        console.print(f"\n[red]✗ Streaming failed: {e}[/red]")

    # Test 3: Health check all providers
    console.print("\n[yellow]Test 3: Health check all providers[/yellow]")
    health_status = await router.health_check_all()

    health_table = Table(title="Provider Health Status")
    health_table.add_column("Provider", style="cyan")
    health_table.add_column("Status", style="bold")

    for provider, is_healthy in health_status.items():
        status = "[green]✓ Healthy[/green]" if is_healthy else "[red]✗ Unhealthy[/red]"
        health_table.add_row(provider, status)

    console.print(health_table)

    # Test 4: Get statistics
    console.print("\n[yellow]Test 4: Router statistics[/yellow]")
    stats = router.get_stats()

    stats_table = Table(title="Router Statistics")
    stats_table.add_column("Provider", style="cyan")
    stats_table.add_column("Healthy", style="bold")
    stats_table.add_column("Failures", style="yellow")
    stats_table.add_column("Tokens", style="blue")
    stats_table.add_column("Cost", style="green")

    for provider_stats in stats['providers']:
        stats_table.add_row(
            provider_stats['provider'],
            "✓" if provider_stats['healthy'] else "✗",
            str(provider_stats['failure_count']),
            str(provider_stats['total_tokens']),
            f"${provider_stats['total_cost']:.4f}"
        )

    console.print(stats_table)
    console.print(f"\n[bold]Total Cost:[/bold] ${stats['total_cost']:.4f}")
    console.print(f"[bold]Routing Mode:[/bold] {stats['mode']}")
    console.print(f"[bold]Cost Limit:[/bold] ${stats['cost_limit']:.2f}")


async def main():
    """Main test runner."""
    console.print(Panel.fit(
        "[bold cyan]AI Assistant Provider Abstraction Layer[/bold cyan]\n"
        "[dim]Testing multi-provider support with automatic failover[/dim]",
        border_style="cyan"
    ))

    # Load configuration
    try:
        config = load_config()
        console.print("[green]✓ Configuration loaded[/green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to load configuration: {e}[/red]")
        return

    # Show configuration
    console.print(f"\n[bold]Active Providers:[/bold]")
    if config.ollama.enabled:
        console.print(f"  • Ollama ({config.ollama.endpoint})")
    if config.anthropic.enabled:
        has_key = bool(config.anthropic.api_key)
        console.print(f"  • Anthropic {'[green]✓[/green]' if has_key else '[red]✗ (no API key)[/red]'}")
    if config.openai.enabled:
        has_key = bool(config.openai.api_key)
        console.print(f"  • OpenAI {'[green]✓[/green]' if has_key else '[red]✗ (no API key)[/red]'}")

    console.print(f"\n[bold]Failover Mode:[/bold] {config.failover.mode}")
    console.print(f"[bold]Cost Limit:[/bold] ${config.cost.daily_limit or 'unlimited'}")

    # Test individual providers (commented out by default to save on API costs)
    # Uncomment to test each provider individually
    """
    test_messages = [{"role": "user", "content": "Say 'Hello from provider test!'"}]

    if config.ollama.enabled:
        provider = OllamaProvider(config.ollama.dict())
        await test_single_provider("Ollama", provider, test_messages)

    if config.anthropic.enabled and config.anthropic.api_key:
        provider = AnthropicProvider(config.anthropic.dict())
        await test_single_provider("Anthropic", provider, test_messages)

    if config.openai.enabled and config.openai.api_key:
        provider = OpenAIProvider(config.openai.dict())
        await test_single_provider("OpenAI", provider, test_messages)
    """

    # Test router with failover
    await test_router_failover()

    console.print("\n[bold green]✓ All tests completed[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())
