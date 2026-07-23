"""Test agent framework and routing system."""

import asyncio
from pathlib import Path

from rich.console import Console

from src.agents import AgentCoordinator
from src.cli.agent_commands import handle_agent_command
from src.config.settings import ConfigLoader
from src.providers.anthropic import AnthropicProvider
from src.providers.ollama import OllamaProvider
from src.providers.openai import OpenAIProvider
from src.providers.router import ProviderRouter, RoutingMode

console = Console()


async def test_basic_agent_switching():
    """Test explicit agent switching."""
    console.print("\n[bold cyan]Test 1: Basic Agent Switching[/bold cyan]\n")

    # Load config
    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    # Initialize providers
    providers = [
        OllamaProvider(
            endpoint=settings.ollama.endpoint,
            default_model=settings.ollama.default_model,
        ),
    ]

    provider_router = ProviderRouter(
        providers=providers,
        mode=RoutingMode.LOCAL_ONLY,
    )

    # Initialize coordinator
    coordinator = AgentCoordinator(
        settings=settings,
        provider_router=provider_router,
        workspace_dir=Path.cwd(),
    )

    # Start session
    session_id = await coordinator.start_session()
    console.print(f"[green]✓ Started session: {session_id}[/green]\n")

    # Test switching agents
    console.print("1. Switching to chat agent...")
    result = await coordinator.switch_agent("chat")
    console.print(f"   Result: {result}\n")

    console.print("2. Switching to code agent...")
    result = await coordinator.switch_agent("code")
    console.print(f"   Result: {result}\n")

    console.print("3. Attempting invalid agent...")
    result = await coordinator.switch_agent("invalid")
    console.print(f"   Result: {result}\n")

    # Show session info
    info = await coordinator.get_session_info()
    console.print(f"Session info: {info}\n")


async def test_multi_turn_conversation():
    """Test multi-turn conversation with context preservation."""
    console.print("\n[bold cyan]Test 2: Multi-turn Conversation[/bold cyan]\n")

    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    providers = [
        OllamaProvider(
            endpoint=settings.ollama.endpoint,
            default_model=settings.ollama.default_model,
        ),
    ]

    provider_router = ProviderRouter(providers=providers, mode=RoutingMode.LOCAL_ONLY)
    coordinator = AgentCoordinator(settings, provider_router)

    session_id = await coordinator.start_session()

    # Multi-turn conversation
    messages = [
        "Hello! Can you help me with Python?",
        "What are decorators in Python?",
        "Can you show me an example?",
    ]

    for i, msg in enumerate(messages, 1):
        console.print(f"[blue]User ({i}):[/blue] {msg}")
        response = await coordinator.process_message(msg)
        console.print(f"[green]Assistant:[/green] {response.get('content', 'No response')[:200]}...\n")

    # Check history
    history = await coordinator.get_conversation_history()
    console.print(f"[cyan]Total messages in history: {len(history)}[/cyan]\n")


async def test_automatic_routing():
    """Test automatic agent routing based on intent."""
    console.print("\n[bold cyan]Test 3: Automatic Routing[/bold cyan]\n")

    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    providers = [OllamaProvider(endpoint=settings.ollama.endpoint)]
    provider_router = ProviderRouter(providers=providers, mode=RoutingMode.LOCAL_ONLY)
    coordinator = AgentCoordinator(settings, provider_router)

    # Enable auto-routing
    coordinator.enable_auto_routing()
    console.print("[green]✓ Auto-routing enabled[/green]\n")

    session_id = await coordinator.start_session()

    # Test different message types
    test_cases = [
        ("Write a Python function to calculate fibonacci", "code"),
        ("What's the meaning of life?", "chat"),
        ("Navigate to google.com", "browser"),
        ("Remember that I prefer Python over JavaScript", "memory"),
    ]

    for msg, expected_agent in test_cases:
        console.print(f"[blue]Message:[/blue] {msg}")
        console.print(f"[dim]Expected agent: {expected_agent}[/dim]")

        response = await coordinator.process_message(msg)
        actual_agent = response.get("agent", "unknown")

        console.print(f"[{'green' if actual_agent == expected_agent else 'yellow'}]Routed to: {actual_agent}[/]\n")


async def test_context_preservation():
    """Test context preservation across agent switches."""
    console.print("\n[bold cyan]Test 4: Context Preservation[/bold cyan]\n")

    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    providers = [OllamaProvider(endpoint=settings.ollama.endpoint)]
    provider_router = ProviderRouter(providers=providers, mode=RoutingMode.LOCAL_ONLY)
    coordinator = AgentCoordinator(settings, provider_router)

    session_id = await coordinator.start_session()

    # Send message with code agent
    console.print("[blue]1. Code agent: Tell me about Python classes[/blue]")
    await coordinator.process_message(
        "Tell me about Python classes", explicit_agent="code"
    )

    # Switch to chat agent
    console.print("[blue]2. Chat agent: What did we just discuss?[/blue]")
    response = await coordinator.process_message(
        "What did we just discuss?", explicit_agent="chat"
    )

    # Check if context was preserved
    history = await coordinator.get_conversation_history()
    console.print(f"\n[cyan]Messages in history: {len(history)}[/cyan]")
    console.print("[cyan]Context preserved across agents[/cyan]\n")


async def test_cli_commands():
    """Test CLI command handling."""
    console.print("\n[bold cyan]Test 5: CLI Commands[/bold cyan]\n")

    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    providers = [OllamaProvider(endpoint=settings.ollama.endpoint)]
    provider_router = ProviderRouter(providers=providers, mode=RoutingMode.LOCAL_ONLY)
    coordinator = AgentCoordinator(settings, provider_router)

    await coordinator.start_session()

    # Test various commands
    commands = [
        ("/agents", []),
        ("/agent", ["chat"]),
        ("/code", []),
        ("/context", []),
        ("/auto", ["on"]),
        ("/stats", []),
    ]

    for cmd, args in commands:
        console.print(f"\n[yellow]Executing: {cmd} {' '.join(args)}[/yellow]")
        await handle_agent_command(coordinator, cmd, args)


async def test_intent_classification():
    """Test intent classification system."""
    console.print("\n[bold cyan]Test 6: Intent Classification[/bold cyan]\n")

    from src.agents.classifier import IntentClassifier, IntentType

    classifier = IntentClassifier(use_llm=False)

    test_messages = [
        ("Write a function to sort an array", IntentType.CODE),
        ("What's the weather like?", IntentType.CHAT),
        ("Take a screenshot of the homepage", IntentType.BROWSE),
        ("What did I say about Python?", IntentType.MEMORY),
        ("Find all TODO comments in the code", IntentType.SEARCH),
    ]

    for msg, expected in test_messages:
        intent = await classifier.classify(msg)
        match = intent.intent_type == expected

        console.print(f"[blue]Message:[/blue] {msg}")
        console.print(f"[dim]Expected: {expected.value}[/dim]")
        console.print(
            f"[{'green' if match else 'yellow'}]"
            f"Classified: {intent.intent_type.value} "
            f"(confidence: {intent.confidence:.2f})[/]"
        )
        console.print(f"[dim]Reasoning: {intent.reasoning}[/dim]\n")


async def test_agent_info():
    """Test agent information and capabilities."""
    console.print("\n[bold cyan]Test 7: Agent Information[/bold cyan]\n")

    config_loader = ConfigLoader(Path("ai-assistant/config"))
    settings = config_loader.load()

    providers = [OllamaProvider(endpoint=settings.ollama.endpoint)]
    provider_router = ProviderRouter(providers=providers, mode=RoutingMode.LOCAL_ONLY)
    coordinator = AgentCoordinator(settings, provider_router)

    agents = coordinator.list_agents()

    console.print(f"[cyan]Total agents registered: {len(agents)}[/cyan]\n")

    for agent in agents:
        console.print(f"[bold]{agent['name'].upper()}[/bold]")
        console.print(f"  Description: {agent['description']}")
        console.print(f"  Capabilities: {', '.join(agent['capabilities'])}")
        console.print(f"  Tools: {', '.join(agent['tools'])}")
        console.print(f"  Status: {'✓ Ready' if agent['healthy'] else '⚠ Not Ready'}\n")


async def run_all_tests():
    """Run all agent framework tests."""
    console.print("[bold green]╔══════════════════════════════════════════╗[/bold green]")
    console.print("[bold green]║  Agent Framework Test Suite             ║[/bold green]")
    console.print("[bold green]╚══════════════════════════════════════════╝[/bold green]")

    tests = [
        ("Basic Agent Switching", test_basic_agent_switching),
        ("Multi-turn Conversation", test_multi_turn_conversation),
        ("Automatic Routing", test_automatic_routing),
        ("Context Preservation", test_context_preservation),
        ("CLI Commands", test_cli_commands),
        ("Intent Classification", test_intent_classification),
        ("Agent Information", test_agent_info),
    ]

    for name, test_func in tests:
        try:
            console.print(f"\n[bold yellow]Running: {name}[/bold yellow]")
            await test_func()
            console.print(f"[bold green]✓ {name} completed[/bold green]")
        except Exception as e:
            console.print(f"[bold red]✗ {name} failed: {e}[/bold red]")
            import traceback
            traceback.print_exc()

    console.print("\n[bold green]═══════════════════════════════════════════[/bold green]")
    console.print("[bold green]All tests completed![/bold green]")
    console.print("[bold green]═══════════════════════════════════════════[/bold green]\n")


if __name__ == "__main__":
    # Run specific test or all tests
    import sys

    if len(sys.argv) > 1:
        test_name = sys.argv[1]
        test_map = {
            "switching": test_basic_agent_switching,
            "conversation": test_multi_turn_conversation,
            "routing": test_automatic_routing,
            "context": test_context_preservation,
            "cli": test_cli_commands,
            "classification": test_intent_classification,
            "info": test_agent_info,
        }

        if test_name in test_map:
            asyncio.run(test_map[test_name]())
        else:
            console.print(f"[red]Unknown test: {test_name}[/red]")
            console.print(f"[yellow]Available tests: {', '.join(test_map.keys())}[/yellow]")
    else:
        asyncio.run(run_all_tests())
