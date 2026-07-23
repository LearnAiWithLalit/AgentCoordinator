"""CLI commands for model management and discovery."""

import asyncio
from enum import Enum
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

# --- Enums for Typer CLI choices ---


class SortBy(str, Enum):
    name = "name"
    cost = "cost"
    context = "context"


class PricingSortBy(str, Enum):
    cost = "cost"
    name = "name"


class TaskOption(str, Enum):
    code = "code"
    chat = "chat"
    review = "review"
    simple = "simple"


class ComplexityOption(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


models_cli = typer.Typer(
    name="models",
    help="Manage and explore AI models.",
)


@models_cli.command(name="list")
def list_models(
    provider: str = typer.Option("openrouter", "--provider", help="Provider to list models from"),
    sort_by: SortBy = typer.Option(SortBy.name, "--sort-by", help="Sort models by"),
    filter_provider: Optional[str] = typer.Option(
        None, "--filter-provider", help="Filter by model provider (e.g., anthropic, openai)"
    ),
    max_cost: Optional[float] = typer.Option(
        None, "--max-cost", help="Maximum cost per 1M tokens"
    ),
    min_context: Optional[int] = typer.Option(
        None, "--min-context", help="Minimum context length"
    ),
    refresh: bool = typer.Option(False, "--refresh", help="Force refresh from API"),
) -> None:
    """List all available models."""
    asyncio.run(
        _list_models(provider, sort_by.value, filter_provider, max_cost, min_context, refresh)
    )


async def _list_models(provider, sort_by, filter_provider, max_cost, min_context, refresh):
    """Async implementation of list models."""
    from ..providers.openrouter import OpenRouterProvider
    from ..providers.model_cache import ModelCache, CachedModelProvider
    from ..config.config_manager import ConfigManager

    # Load config
    config_manager = ConfigManager()
    config = config_manager.config

    # Get OpenRouter config
    or_config = config.get("openrouter", {})
    if not or_config.get("api_key"):
        console.print("[red]Error: OpenRouter API key not configured[/red]")
        console.print("\nSet OPENROUTER_API_KEY environment variable or add to config/default.yaml")
        return

    # Initialize provider with cache
    provider_instance = OpenRouterProvider(or_config)
    cache = ModelCache()
    cached_provider = CachedModelProvider(provider_instance, cache)

    with console.status("[bold green]Fetching models..."):
        try:
            models = await cached_provider.get_available_models(force_refresh=refresh)
        except Exception as e:
            console.print(f"[red]Error fetching models: {str(e)}[/red]")
            return

    # Apply filters
    filtered = models

    if filter_provider:
        filtered = [m for m in filtered if m.get_provider_name() == filter_provider]

    if max_cost:
        filtered = [m for m in filtered if (m.price_input + m.price_output) <= max_cost / 1_000_000]

    if min_context:
        filtered = [m for m in filtered if m.context_length >= min_context]

    # Sort models
    if sort_by == "cost":
        filtered.sort(key=lambda m: m.price_input + m.price_output)
    elif sort_by == "context":
        filtered.sort(key=lambda m: m.context_length, reverse=True)
    else:
        filtered.sort(key=lambda m: m.id)

    # Group by provider
    by_provider = {}
    for model in filtered:
        prov = model.get_provider_name()
        if prov not in by_provider:
            by_provider[prov] = []
        by_provider[prov].append(model)

    # Display results
    console.print(f"\n[bold cyan]Available Models ({len(filtered)} models)[/bold cyan]\n")

    for prov_name in sorted(by_provider.keys()):
        prov_models = by_provider[prov_name]

        console.print(f"[bold yellow]{prov_name.title()} Models ({len(prov_models)} models)[/bold yellow]")

        table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
        table.add_column("Model ID", style="cyan")
        table.add_column("Cost (per 1M tokens)", justify="right")
        table.add_column("Context", justify="right")

        for model in prov_models[:10]:  # Show first 10 per provider
            input_cost = model.price_input * 1_000_000
            output_cost = model.price_output * 1_000_000

            cost_str = f"${input_cost:.2f}/${output_cost:.2f}"
            context_str = f"{model.context_length // 1000}K" if model.context_length >= 1000 else str(model.context_length)

            table.add_row(
                model.id,
                cost_str,
                context_str,
            )

        if len(prov_models) > 10:
            console.print(table)
            console.print(f"  [dim]... and {len(prov_models) - 10} more[/dim]\n")
        else:
            console.print(table)
            console.print()

    console.print(f"[dim]Use: ai-assistant models info <model-id> for details[/dim]")


@models_cli.command(name="info")
def model_info(
    model_id: str = typer.Argument(..., help="Model ID to show details for"),
) -> None:
    """Show detailed information about a model."""
    asyncio.run(_model_info(model_id))


async def _model_info(model_id):
    """Async implementation of model info."""
    from ..providers.openrouter import OpenRouterProvider
    from ..providers.model_cache import ModelCache, CachedModelProvider
    from ..config.config_manager import ConfigManager

    config_manager = ConfigManager()
    config = config_manager.config

    or_config = config.get("openrouter", {})
    if not or_config.get("api_key"):
        console.print("[red]Error: OpenRouter API key not configured[/red]")
        return

    provider_instance = OpenRouterProvider(or_config)
    cache = ModelCache()
    cached_provider = CachedModelProvider(provider_instance, cache)

    with console.status(f"[bold green]Fetching info for {model_id}..."):
        try:
            models = await cached_provider.get_available_models()
            model = next((m for m in models if m.id == model_id), None)
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            return

    if not model:
        console.print(f"[red]Model '{model_id}' not found[/red]")
        return

    # Create info panel
    info_text = f"""[bold]Model ID:[/bold] {model.id}
[bold]Name:[/bold] {model.name}
[bold]Provider:[/bold] {model.get_provider_name()}

[bold cyan]Pricing:[/bold cyan]
  Input:  ${model.price_input * 1_000_000:.2f} per 1M tokens
  Output: ${model.price_output * 1_000_000:.2f} per 1M tokens

[bold cyan]Capabilities:[/bold cyan]
  Context Length: {model.context_length:,} tokens
"""

    if model.description:
        info_text += f"\n[bold cyan]Description:[/bold cyan]\n{model.description}\n"

    # Estimated costs
    info_text += f"""
[bold cyan]Estimated Costs:[/bold cyan]
  1K tokens:  ${(model.price_input + model.price_output) * 1000:.4f}
  10K tokens: ${(model.price_input + model.price_output) * 10000:.4f}
  100K tokens: ${(model.price_input + model.price_output) * 100000:.2f}
"""

    panel = Panel(info_text, title=f"[bold green]Model Information[/bold green]", border_style="green")
    console.print(panel)


@models_cli.command(name="pricing")
def show_pricing(
    sort_by: PricingSortBy = typer.Option(PricingSortBy.cost, "--sort-by", help="Sort by"),
    top: int = typer.Option(20, "--top", help="Show top N models"),
) -> None:
    """Compare pricing across models."""
    asyncio.run(_show_pricing(sort_by.value, top))


async def _show_pricing(sort_by, top):
    """Async implementation of pricing comparison."""
    from ..providers.openrouter import OpenRouterProvider
    from ..providers.model_cache import ModelCache, CachedModelProvider
    from ..config.config_manager import ConfigManager

    config_manager = ConfigManager()
    config = config_manager.config

    or_config = config.get("openrouter", {})
    if not or_config.get("api_key"):
        console.print("[red]Error: OpenRouter API key not configured[/red]")
        return

    provider_instance = OpenRouterProvider(or_config)
    cache = ModelCache()
    cached_provider = CachedModelProvider(provider_instance, cache)

    with console.status("[bold green]Fetching pricing data..."):
        try:
            models = await cached_provider.get_available_models()
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            return

    # Sort models
    if sort_by == "cost":
        models.sort(key=lambda m: m.price_input + m.price_output)
    else:
        models.sort(key=lambda m: m.id)

    # Create pricing table
    console.print(f"\n[bold cyan]Model Pricing Comparison (Top {top})[/bold cyan]\n")

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("Model", style="cyan", width=40)
    table.add_column("Input", justify="right")
    table.add_column("Output", justify="right")
    table.add_column("Avg Cost", justify="right")
    table.add_column("Context", justify="right")

    for model in models[:top]:
        input_cost = model.price_input * 1_000_000
        output_cost = model.price_output * 1_000_000
        avg_cost = (input_cost + output_cost) / 2

        table.add_row(
            model.id,
            f"${input_cost:.2f}",
            f"${output_cost:.2f}",
            f"${avg_cost:.2f}",
            f"{model.context_length // 1000}K",
        )

    console.print(table)
    console.print("\n[dim]Costs shown per 1M tokens[/dim]")


@models_cli.command(name="test")
def test_model(
    model_id: str = typer.Argument(..., help="Model ID to test"),
    prompt: str = typer.Option("Write hello world in Python", "--prompt", help="Test prompt"),
) -> None:
    """Test a model with a simple prompt."""
    asyncio.run(_test_model(model_id, prompt))


async def _test_model(model_id, prompt):
    """Async implementation of model test."""
    import time
    from ..providers.openrouter import OpenRouterProvider
    from ..config.config_manager import ConfigManager

    config_manager = ConfigManager()
    config = config_manager.config

    or_config = config.get("openrouter", {})
    if not or_config.get("api_key"):
        console.print("[red]Error: OpenRouter API key not configured[/red]")
        return

    provider = OpenRouterProvider(or_config)

    console.print(f"\n[bold cyan]Testing: {model_id}[/bold cyan]")
    console.print(f"[dim]Prompt: {prompt}[/dim]\n")

    messages = [{"role": "user", "content": prompt}]

    start_time = time.time()

    with console.status("[bold green]Generating response..."):
        try:
            response = await provider.chat(messages, model=model_id)
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            return

    elapsed = time.time() - start_time

    # Display response
    console.print(f"[bold green]Response ({elapsed:.1f}s, {response.tokens_used} tokens, ${response.cost:.4f}):[/bold green]")
    console.print("─" * 60)
    console.print(response.content)
    console.print("─" * 60)

    # Show metrics
    speed = "Fast" if elapsed < 2 else "Medium" if elapsed < 5 else "Slow"
    quality_stars = "★★★★★"  # Placeholder

    console.print(f"\n[bold]Quality:[/bold] {quality_stars}")
    console.print(f"[bold]Speed:[/bold] {speed} ({elapsed:.1f}s)")
    console.print(f"[bold]Cost:[/bold] ${response.cost:.4f}")
    console.print(f"[bold]Recommended:[/bold] ✓ Good for testing")


@models_cli.command(name="recommend")
def recommend_model(
    task: TaskOption = typer.Option(..., "--task", help="Task type"),
    complexity: ComplexityOption = typer.Option(ComplexityOption.medium, "--complexity", help="Complexity level"),
    max_cost: Optional[float] = typer.Option(None, "--max-cost", help="Maximum cost per request"),
) -> None:
    """Get model recommendations for a task."""
    asyncio.run(_recommend_model(task.value, complexity.value, max_cost))


async def _recommend_model(task, complexity, max_cost):
    """Async implementation of model recommendation."""
    from ..providers.openrouter import OpenRouterProvider
    from ..providers.model_selector import ModelSelector, TaskType, ComplexityLevel
    from ..providers.model_cache import ModelCache, CachedModelProvider
    from ..config.config_manager import ConfigManager

    config_manager = ConfigManager()
    config = config_manager.config

    or_config = config.get("openrouter", {})
    if not or_config.get("api_key"):
        console.print("[red]Error: OpenRouter API key not configured[/red]")
        return

    provider_instance = OpenRouterProvider(or_config)
    cache = ModelCache()
    cached_provider = CachedModelProvider(provider_instance, cache)

    with console.status("[bold green]Analyzing models..."):
        try:
            models = await cached_provider.get_available_models()
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            return

    # Map to enum
    task_map = {
        "code": TaskType.CODE_GENERATION,
        "chat": TaskType.CHAT,
        "review": TaskType.CODE_REVIEW,
        "simple": TaskType.SIMPLE_TASKS,
    }

    complexity_map = {
        "low": ComplexityLevel.LOW,
        "medium": ComplexityLevel.MEDIUM,
        "high": ComplexityLevel.HIGH,
    }

    selector = ModelSelector(models)
    selected = selector.select_model(
        task_type=task_map[task],
        complexity=complexity_map[complexity],
        max_cost=max_cost,
    )

    console.print(f"\n[bold cyan]Recommended Model for {task.title()} ({complexity} complexity)[/bold cyan]\n")
    console.print(f"[bold green]→ {selected}[/bold green]\n")

    # Get alternatives
    recommendations = selector.get_model_recommendations(task_map[task], top_n=5)

    console.print("[bold]Top 5 Alternatives:[/bold]\n")

    table = Table(box=box.SIMPLE, show_header=True)
    table.add_column("Rank", justify="right")
    table.add_column("Model")
    table.add_column("Quality", justify="center")
    table.add_column("Speed", justify="center")
    table.add_column("Cost Efficiency", justify="center")

    for i, rec in enumerate(recommendations, 1):
        table.add_row(
            str(i),
            rec["model_id"],
            f"{rec['quality']:.2f}",
            f"{rec['speed']:.2f}",
            f"{rec['cost_efficiency']:.2f}",
        )

    console.print(table)


@models_cli.command(name="cache")
def manage_cache(
    clear: bool = typer.Option(False, "--clear", help="Clear cache"),
    stats: bool = typer.Option(False, "--stats", help="Show cache statistics"),
) -> None:
    """Manage model cache."""
    from ..providers.model_cache import ModelCache

    cache = ModelCache()

    if clear:
        cache.clear_cache()
        console.print("[green]✓ Cache cleared[/green]")
        return

    if stats:
        stats_data = cache.get_cache_stats()

        console.print("\n[bold cyan]Cache Statistics[/bold cyan]\n")
        console.print(f"[bold]Total Models:[/bold] {stats_data['total_models']}")
        console.print(f"[bold]Oldest Entry:[/bold] {stats_data['oldest_entry']}")
        console.print(f"[bold]Newest Entry:[/bold] {stats_data['newest_entry']}")

        console.print("\n[bold]By Provider:[/bold]")
        for provider, count in stats_data['by_provider'].items():
            console.print(f"  {provider}: {count} models")

        console.print()
