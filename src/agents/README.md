"""Agent Framework and Routing System

This module implements a multi-agent framework with intelligent routing,
context management, and collaboration support.

## Components

### Core Framework
- `BaseAgent`: Abstract base class for all agents
- `AgentContext`: Shared conversation context with history
- `AgentManager`: Coordinates agent interactions
- `AgentRouter`: Routes messages to appropriate agents
- `AgentCoordinator`: High-level system coordinator

### Agents
- `CodeAgent`: Code assistant with file system access
- `ChatAgent`: General conversation with Hermes mode
- `BrowserAgent`: Web automation (scaffold for Task #7)
- `MemoryAgent`: Context management (scaffold for Task #8)

### Supporting Systems
- `IntentClassifier`: Classifies user intent for routing
- `ContextManager`: Manages conversation persistence
- `CollaborationManager`: Multi-agent collaboration

## Usage

### Basic Setup

```python
from pathlib import Path
from src.agents import AgentCoordinator
from src.config.settings import ConfigLoader
from src.providers.router import ProviderRouter, RoutingMode
from src.providers.ollama import OllamaProvider

# Load configuration
config = ConfigLoader(Path("config")).load()

# Setup provider
providers = [OllamaProvider(endpoint=config.ollama.endpoint)]
provider_router = ProviderRouter(providers, mode=RoutingMode.LOCAL_ONLY)

# Initialize coordinator
coordinator = AgentCoordinator(
    settings=config,
    provider_router=provider_router,
    workspace_dir=Path.cwd()
)
```

### Start a Conversation

```python
# Start session
session_id = await coordinator.start_session()

# Process messages (auto-routing enabled by default)
response = await coordinator.process_message("Write a Python function")
print(response['content'])
print(f"Handled by: {response['agent']}")
```

### Explicit Agent Selection

```python
# Switch to specific agent
await coordinator.switch_agent("chat")

# Or use explicit agent in message
response = await coordinator.process_message(
    "What's the weather?",
    explicit_agent="chat"
)
```

### CLI Commands

```python
from src.cli.agent_commands import handle_agent_command

# List agents
await handle_agent_command(coordinator, "/agents")

# Switch agent
await handle_agent_command(coordinator, "/agent", ["chat"])

# Quick switches
await handle_agent_command(coordinator, "/code")
await handle_agent_command(coordinator, "/chat")

# View context
await handle_agent_command(coordinator, "/context")

# View history
await handle_agent_command(coordinator, "/history", ["20"])

# Toggle auto-routing
await handle_agent_command(coordinator, "/auto", ["on"])

# System stats
await handle_agent_command(coordinator, "/stats")
```

## Agent Capabilities

### Code Agent
- Read/write files
- Run shell commands
- Search code
- Code review and debugging
- Syntax highlighting
- Collaboration with memory agent

### Chat Agent
- General conversation
- Two modes:
  - **Friendly**: Warm, approachable assistant
  - **Hermes**: Deep analysis, creative writing
- Mode switching: `/hermes` or `/friendly`

### Browser Agent (Scaffold)
- Navigate to URLs
- Take screenshots
- Click elements
- Inspect page content
- Web automation
- *Full implementation in Task #7*

### Memory Agent (Scaffold)
- Store conversation context
- Semantic search
- Recall information
- Summarization
- Long-term memory
- *Full implementation in Task #8*

## Context Management

Contexts are automatically managed and persisted:

```python
# Get context info
info = await coordinator.get_session_info()
print(f"Current agent: {info['current_agent']}")
print(f"Message count: {info['message_count']}")

# Get history
history = await coordinator.get_conversation_history(limit=20)

# Clear conversation
await coordinator.clear_conversation()
```

## Intent Classification

Automatic routing uses intent classification:

```python
from src.agents.classifier import IntentClassifier, IntentType

classifier = IntentClassifier(use_llm=False)
intent = await classifier.classify("Write a Python function")

print(f"Intent: {intent.intent_type}")  # IntentType.CODE
print(f"Confidence: {intent.confidence}")  # 0.85
print(f"Reasoning: {intent.reasoning}")
```

## Multi-Agent Collaboration

Agents can request help from each other:

```python
# In CodeAgent.process()
memory_result = await self.ask_memory_agent(
    "What did the user say about Python?",
    context
)
```

## Architecture

```
┌─────────────────────────────────────────┐
│         AgentCoordinator                │
│  (High-level interface)                 │
└────────────┬────────────────────────────┘
             │
    ┌────────┴─────────┐
    │   AgentManager   │
    │  (Orchestration) │
    └────────┬─────────┘
             │
    ┌────────┴─────────┐
    │   AgentRouter    │
    │   (Routing)      │
    └────────┬─────────┘
             │
    ┌────────┴─────────────────────────┐
    │  IntentClassifier  ContextManager│
    └──────────────────────────────────┘
             │
    ┌────────┴─────────┐
    │    Agents        │
    │ Code│Chat│Browser│Memory
    └──────────────────┘
```

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
python examples/test_agents.py

# Run specific test
python examples/test_agents.py switching
python examples/test_agents.py routing
python examples/test_agents.py classification
```

## Extension

To add a new agent:

1. Create agent class extending `BaseAgent`
2. Implement `process()` and `can_handle()` methods
3. Register tools with `register_tool()`
4. Register agent with router in coordinator

```python
class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="my_agent",
            description="My custom agent",
            capabilities=["capability1", "capability2"],
            system_prompt="System prompt here"
        )
    
    async def process(self, message: str, context: AgentContext):
        # Implementation
        return self.format_response("Response")
    
    def can_handle(self, message: str, context=None):
        return "keyword" in message.lower()

# Register in coordinator._initialize_agents()
my_agent = MyAgent()
self.agent_router.register_agent(my_agent)
```

## Configuration

Agent system respects settings from config files:

```yaml
# config/config.yaml
agents:
  auto_routing: true
  default_agent: "code"
  context_max_messages: 100
  
  code:
    workspace_dir: "/path/to/workspace"
    tools_enabled: ["read_file", "write_file", "run_command"]
  
  chat:
    default_mode: "friendly"
```

## Future Enhancements

- **Task #7**: Full browser agent with dev browser integration
- **Task #8**: Memory agent with vector search and embeddings
- **Task #9**: Enhanced cost tracking per agent
- Advanced collaboration patterns (agent teams)
- Agent performance analytics
- Custom tool registration API
- Streaming responses for all agents
"""
