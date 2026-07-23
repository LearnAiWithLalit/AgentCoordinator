# User Guide

Complete guide to using the AI Assistant effectively.

## Table of Contents

- [Getting Started](#getting-started)
- [Agents](#agents)
- [Providers](#providers)
- [Cost Management](#cost-management)
- [Configuration](#configuration)
- [Commands Reference](#commands-reference)
- [Best Practices](#best-practices)

## Getting Started

### First Session

After installation, start your first session:

```bash
# Activate virtual environment
cd ai-assistant
source venv/bin/activate

# Start the assistant
python -m src.cli.agent_commands
```

### Basic Commands

```python
# Send a message
> Hello! What can you help me with?

# Switch agents
> /code           # Switch to Code Agent
> /chat           # Switch to Chat Agent
> /browser        # Switch to Browser Agent
> /memory         # Switch to Memory Agent

# Check status
> /status         # Show current provider, costs, etc.
> /providers      # List available providers
> /config         # Show configuration

# Exit
> /exit or Ctrl+D
```

### Your First Query

```python
# Start with a simple question
> Explain how this AI assistant works

# Or ask for code help
> /code
> Create a Python function to validate email addresses
```

## Agents

The AI Assistant has four specialized agents, each optimized for different tasks.

### 🔧 Code Agent

**Best for**: Software development, code generation, debugging

**Capabilities**:
- Code generation and refactoring
- File operations (read, write, edit)
- Code search and analysis
- Git integration
- Testing and debugging
- Multi-language support

**Usage**:

```python
# Switch to Code Agent
> /code

# Generate code
> Create a REST API endpoint for user authentication

# Refactor code
> Refactor the UserController class to follow SOLID principles

# File operations
> Read the auth.py file and explain what it does

# Code search
> Find all functions that use the deprecated 'requests' library

# Git operations
> Show me uncommitted changes
> Create a commit with message "Add authentication"
```

**Example Session**:

```python
> /code
Code Agent activated.

> Create a Python function to calculate the Fibonacci sequence

Here's an efficient implementation:

```python
def fibonacci(n: int) -> int:
    """Calculate the nth Fibonacci number using iteration."""
    if n <= 0:
        return 0
    elif n == 1:
        return 1
    
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b

# Usage
print(fibonacci(10))  # Output: 55
```

Cost: $0.0023 | Provider: ollama | Model: codellama
```

**Code Agent Tools**:
- `read_file(path)` - Read file contents
- `write_file(path, content)` - Write to file
- `search_code(pattern, path)` - Search codebase
- `git_status()` - Check git status
- `run_tests(path)` - Execute tests
- `analyze_code(path)` - Code analysis

### 💬 Chat Agent (Hermes)

**Best for**: General conversation, explanations, brainstorming

**Modes**:

**1. Standard Mode** (Default)
- Balanced responses
- General conversation
- Helpful and informative

**2. Hermes Mode**
- Concise, focused responses
- Technical accuracy
- No unnecessary elaboration

**3. Assistant Mode**
- Detailed, helpful guidance
- Step-by-step explanations
- Beginner-friendly

**4. Teacher Mode**
- Educational focus
- Conceptual explanations
- Examples and analogies

**Usage**:

```python
# Switch to Chat Agent
> /chat

# Set mode
> /mode hermes      # Concise mode
> /mode assistant   # Helpful mode
> /mode teacher     # Educational mode
> /mode standard    # Default mode

# General conversation
> Explain the difference between async and sync programming

# Brainstorming
> What are some creative ways to optimize database queries?

# Technical explanations
> How does the Python GIL work?
```

**Example - Teacher Mode**:

```python
> /chat
> /mode teacher

> Explain recursion to me

Chat Agent (Teacher Mode):

Think of recursion like Russian nesting dolls. Each doll contains a smaller 
version of itself until you reach the smallest one that can't be opened further.

In programming, recursion means a function calling itself with a simpler version 
of the problem until it reaches a "base case" that's simple enough to solve directly.

Example:
```python
def countdown(n):
    if n == 0:           # Base case
        print("Done!")
        return
    print(n)
    countdown(n - 1)     # Recursive call

countdown(3)
# Prints: 3, 2, 1, Done!
```

Each call to countdown creates a smaller problem (n-1) until reaching 0.

Would you like me to explain a specific use case?
```

**Personality Customization**:

You can customize the chat agent's personality:

```yaml
# config.yaml
agents:
  chat:
    personality:
      tone: friendly        # professional, friendly, casual
      verbosity: medium     # concise, medium, detailed
      formality: balanced   # formal, balanced, casual
```

### 🌐 Browser Agent

**Best for**: Web automation, testing, research

**Capabilities**:
- Browser automation with Playwright
- Screenshot capture
- Web form interaction
- Testing workflows
- Web scraping
- Visual verification

**Usage**:

```python
# Switch to Browser Agent
> /browser

# Navigate and capture
> Navigate to https://example.com and take a screenshot

# Form interaction
> Fill out the login form with test credentials and submit

# Testing workflow
> Test the checkout flow on the staging site

# Web scraping
> Extract all product prices from the homepage

# Visual testing
> Compare the current homepage with the baseline screenshot
```

**Example - Testing Workflow**:

```python
> /browser

> Test the user registration flow on localhost:3000

Browser Agent:

Starting browser automation...

1. Navigating to http://localhost:3000
   ✓ Page loaded successfully

2. Finding registration form...
   ✓ Form found

3. Filling form fields:
   - Email: test@example.com ✓
   - Password: ******** ✓
   - Confirm Password: ******** ✓

4. Submitting form...
   ✓ Form submitted

5. Verification:
   ✓ Redirected to /welcome
   ✓ Success message displayed
   ✓ User cookie set

Screenshot saved: ./screenshots/registration_test_20260723_170820.png

Test Status: PASSED
Duration: 2.3s
Cost: $0.0045
```

**Browser Agent Commands**:
- `navigate(url)` - Go to URL
- `screenshot(selector)` - Capture screenshot
- `click(selector)` - Click element
- `fill(selector, value)` - Fill form field
- `wait(condition)` - Wait for condition
- `extract(selector)` - Extract data

### 🧠 Memory Agent

**Best for**: Knowledge management, RAG, memory storage

**Capabilities**:
- Store long-term memories
- Semantic search with ChromaDB
- RAG (Retrieval Augmented Generation)
- Project knowledge base
- Context retrieval
- Memory management

**Usage**:

```python
# Switch to Memory Agent
> /memory

# Store memory
> Remember: Our API uses JWT tokens with 24-hour expiration

# Search memories
> What do you remember about our authentication system?

# Store code knowledge
> Remember this pattern: We use repository pattern for all data access

# Retrieve context
> What patterns do we use in this project?

# Memory management
> List all memories about authentication
> Delete memory about old API endpoints
```

**Example - Knowledge Management**:

```python
> /memory

> Remember: In our codebase, all database models inherit from BaseModel 
  and use SQLAlchemy. We follow the pattern: models -> repositories -> services

Memory stored successfully.
Memory ID: mem_abc123
Category: coding_patterns

> What patterns do we follow for database access?

Based on stored memories:

Your codebase follows this architecture pattern:
1. Models: SQLAlchemy classes inheriting from BaseModel
2. Repositories: Data access layer using repository pattern
3. Services: Business logic layer

This follows the clean architecture principle separating concerns:
- Models define data structure
- Repositories handle database operations  
- Services contain business rules

Would you like me to show examples from your stored memories?

Memories used: 2
Cost: $0.0012
```

**Memory Categories**:
- `coding_patterns` - Code patterns and conventions
- `decisions` - Architectural decisions
- `bugs` - Known bugs and solutions
- `features` - Feature documentation
- `custom` - User-defined categories

**Memory Search**:

```python
# Semantic search
> Find memories about "user authentication and security"

# Category search
> List all memories in category:coding_patterns

# Date range
> Show memories from the last week

# Full-text search
> Search memories containing "JWT"
```

## Providers

The assistant supports three provider types with automatic failover.

### Ollama (Local)

**Pros**:
- ✅ Free - no API costs
- ✅ Privacy - runs locally
- ✅ Works offline
- ✅ Fast for smaller models

**Cons**:
- ❌ Requires local resources (RAM/CPU)
- ❌ Quality depends on hardware
- ❌ Limited to available models

**Recommended Models**:
- `codellama` (7B/13B) - Code generation
- `llama3.1` (8B) - General purpose
- `mistral` (7B) - Fast responses
- `deepseek-coder` (6.7B) - Code understanding

**Setup**:
```bash
ollama pull codellama
ollama pull mistral
```

### Anthropic Claude

**Pros**:
- ✅ Highest quality responses
- ✅ Large context window (200K tokens)
- ✅ Excellent code understanding
- ✅ Strong reasoning capabilities

**Cons**:
- ❌ Costs money ($3-75/million tokens)
- ❌ Requires internet
- ❌ Rate limits apply

**Models**:
- `claude-opus-4` - Highest quality, most expensive
- `claude-3-5-sonnet-20241022` - Balanced quality/cost
- `claude-3-5-haiku-20241022` - Fast and affordable

**Best For**: Complex reasoning, large codebases, production use

### OpenAI

**Pros**:
- ✅ Wide model selection
- ✅ Good performance
- ✅ Competitive pricing

**Cons**:
- ❌ Costs money ($0.15-60/million tokens)
- ❌ Requires internet
- ❌ Rate limits apply

**Models**:
- `gpt-4o` - Latest, high quality
- `gpt-4o-mini` - Affordable, good performance
- `gpt-4-turbo` - Large context window
- `gpt-3.5-turbo` - Fast and cheap

**Best For**: Quick iterations, cost-sensitive projects

### Operating Modes

**Auto Mode** (Recommended)
```yaml
routing:
  mode: auto
  fallback_chain:
    - ollama      # Try free local first
    - anthropic   # Then Claude
    - openai      # Finally OpenAI
```

Best for: Development, cost optimization

**Local Only Mode**
```yaml
routing:
  mode: local_only
```

Best for: Privacy, offline work, zero cost

**Cloud Only Mode**
```yaml
routing:
  mode: cloud_only
  fallback_chain:
    - anthropic
    - openai
```

Best for: Production, highest quality

### Failover Behavior

The system automatically switches providers on failure:

```
Request → Ollama (local, free)
          ↓ (if fails/timeout)
       Anthropic (cloud, quality)
          ↓ (if fails/rate limit)
       OpenAI (cloud, backup)
          ↓ (if all fail)
       Error returned
```

**Circuit Breaker**: After 3 failures, provider is temporarily disabled for 60s.

## Cost Management

Track and control AI spending with built-in cost management.

### Setting Budgets

```python
# Daily limit
> /budget daily 10.00

# Per-request limit
> /budget request 1.00

# Warning threshold
> /budget warn 8.00
```

Or in config:

```yaml
cost:
  daily_limit: 10.0        # USD per day
  monthly_limit: 200.0     # USD per month
  per_request_max: 1.0     # USD per request
  warning_threshold: 0.8   # 80% of limit
```

### Tracking Usage

```python
# Check current spending
> /cost

Current Spending:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Today:    $2.34 / $10.00 (23%)
This Week: $8.12
This Month: $45.67 / $200.00

By Provider:
  Ollama:     $0.00 (1,234 requests)
  Anthropic:  $2.14 (23 requests)
  OpenAI:     $0.20 (12 requests)

# Detailed report
> /cost report

# Export to CSV
> /cost export spending_july.csv
```

### Cost Optimization Tips

1. **Use Auto Mode**: Tries free local models first
2. **Set Lower Limits**: Forces you to use cheaper models
3. **Choose Smaller Models**: `haiku` vs `opus`, `gpt-4o-mini` vs `gpt-4o`
4. **Optimize Prompts**: Shorter prompts = lower cost
5. **Use Local for Simple Tasks**: Save cloud for complex work

### Cost Alerts

Get notified when approaching limits:

```yaml
cost:
  alerts:
    enabled: true
    email: your@email.com  # Optional
    thresholds:
      - 0.5   # 50% of limit
      - 0.8   # 80% of limit
      - 0.95  # 95% of limit
```

Example alert:
```
⚠️  Cost Alert: 80% of daily limit reached
    Spent: $8.00 / $10.00
    Remaining: $2.00
    
    Tip: Switch to local-only mode to avoid overspending
    Command: /mode local_only
```

### Cost Comparison

| Provider | Model | Input | Output | Example Cost |
|----------|-------|--------|--------|--------------|
| Ollama | codellama | Free | Free | $0.00 |
| Anthropic | claude-3-5-haiku | $0.80/M | $4.00/M | $0.0024 |
| Anthropic | claude-3-5-sonnet | $3.00/M | $15.00/M | $0.0090 |
| OpenAI | gpt-4o-mini | $0.15/M | $0.60/M | $0.0004 |
| OpenAI | gpt-4o | $5.00/M | $15.00/M | $0.0100 |

*Example: 500 input tokens, 500 output tokens*

## Configuration

### Configuration Files

Configuration uses 4-tier precedence:

1. **Environment Variables** (highest)
2. **User Config** (`~/.config/ai-assistant/config.yaml`)
3. **Project Config** (`./config/user.yaml`)
4. **Default Config** (`./config/default.yaml`) (lowest)

### Common Settings

**Provider Configuration**:
```yaml
providers:
  ollama:
    enabled: true
    endpoint: http://localhost:11434
    default_model: codellama
    timeout: 120
    
  anthropic:
    enabled: true
    api_key: ${ANTHROPIC_API_KEY}
    default_model: claude-3-5-sonnet-20241022
    max_tokens: 4096
    
  openai:
    enabled: true
    api_key: ${OPENAI_API_KEY}
    default_model: gpt-4o-mini
    max_tokens: 4096
```

**Routing Configuration**:
```yaml
routing:
  mode: auto  # auto | local_only | cloud_only
  fallback_chain:
    - ollama
    - anthropic
    - openai
  max_retries: 3
  timeout: 60
```

**Agent Configuration**:
```yaml
agents:
  default: code
  auto_switch: true
  
  code:
    primary_model: codellama
    fallback_model: claude-3-5-sonnet-20241022
    tools_enabled: true
    
  chat:
    primary_model: mistral
    personality:
      tone: friendly
      verbosity: medium
```

**Storage Configuration**:
```yaml
storage:
  database_path: ~/.local/share/ai-assistant/app.db
  conversations_path: ~/.local/share/ai-assistant/conversations
  memory_path: ~/.local/share/ai-assistant/memory
  max_history: 100
  auto_backup: true
  backup_interval_hours: 24
```

### Environment Variables

All settings can be overridden with environment variables:

```bash
# Provider API Keys
export ANTHROPIC_API_KEY="sk-ant-..."
export OPENAI_API_KEY="sk-..."

# Routing
export AI_ASSISTANT_ROUTING_MODE="auto"

# Cost Limits
export AI_ASSISTANT_COST_DAILY_LIMIT="10.0"

# Storage
export AI_ASSISTANT_STORAGE_PATH="~/.local/share/ai-assistant"
```

Format: `AI_ASSISTANT_<SECTION>_<KEY>`

### Per-Project Configuration

Create project-specific settings:

```yaml
# ./config/user.yaml
routing:
  mode: local_only  # This project uses only local models
  
cost:
  daily_limit: 5.0  # Lower limit for this project
  
agents:
  default: code  # Always start with code agent
```

## Commands Reference

### Global Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/help` | Show help message | `/help` |
| `/status` | Show current status | `/status` |
| `/providers` | List providers | `/providers` |
| `/config` | Show configuration | `/config` |
| `/cost` | Show cost summary | `/cost` |
| `/budget` | Set budget limits | `/budget daily 10.00` |
| `/mode` | Set routing mode | `/mode local_only` |
| `/clear` | Clear screen | `/clear` |
| `/history` | Show conversation history | `/history` |
| `/export` | Export conversation | `/export conv.json` |
| `/exit` | Exit application | `/exit` |

### Agent Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/code` | Switch to Code Agent | `/code` |
| `/chat` | Switch to Chat Agent | `/chat` |
| `/browser` | Switch to Browser Agent | `/browser` |
| `/memory` | Switch to Memory Agent | `/memory` |

### Code Agent Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/read` | Read file | `/read auth.py` |
| `/write` | Write file | `/write test.py` |
| `/search` | Search code | `/search "def login"` |
| `/git` | Git operations | `/git status` |
| `/test` | Run tests | `/test tests/` |
| `/analyze` | Code analysis | `/analyze src/` |

### Chat Agent Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/mode` | Set chat mode | `/mode hermes` |
| `/personality` | Set personality | `/personality casual` |
| `/tone` | Set tone | `/tone professional` |

### Browser Agent Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/navigate` | Go to URL | `/navigate https://example.com` |
| `/screenshot` | Take screenshot | `/screenshot` |
| `/click` | Click element | `/click #submit-btn` |
| `/fill` | Fill form field | `/fill #email test@example.com` |

### Memory Agent Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/remember` | Store memory | `/remember Use JWT for auth` |
| `/recall` | Search memories | `/recall authentication` |
| `/list` | List memories | `/list` |
| `/delete` | Delete memory | `/delete mem_123` |
| `/categories` | List categories | `/categories` |

## Best Practices

### 1. Use the Right Agent

- **Code Agent**: For code generation, file operations
- **Chat Agent**: For explanations, discussions
- **Browser Agent**: For web automation, testing
- **Memory Agent**: For knowledge management

### 2. Optimize Costs

- Use auto mode to try local first
- Set reasonable budget limits
- Use smaller models for simple tasks
- Monitor spending regularly

### 3. Write Clear Prompts

Good:
```
Create a Python function that validates email addresses using regex. 
Include error handling and docstrings.
```

Better:
```
Create a Python function with these requirements:
- Validates email addresses using regex
- Returns True/False
- Handles None and empty strings gracefully
- Includes type hints and docstring
- Write pytest tests
```

### 4. Use Memory Effectively

Store important information:
```
> /memory
> Remember: Our API rate limit is 1000 requests/hour per API key
> Remember: Database backups run daily at 2 AM UTC
> Remember: Use feature flags for gradual rollouts
```

### 5. Leverage Failover

Configure smart fallback:
```yaml
routing:
  mode: auto
  fallback_chain:
    - ollama          # Free, fast for simple tasks
    - anthropic       # High quality for complex tasks
    - openai          # Backup option
```

### 6. Regular Backups

Enable automatic backups:
```yaml
storage:
  auto_backup: true
  backup_interval_hours: 24
  backup_retention_days: 30
```

### 7. Monitor Health

Check provider health regularly:
```python
> /providers

Providers Status:
━━━━━━━━━━━━━━━━━━━━━━━━
✅ Ollama    (http://localhost:11434)
✅ Anthropic (claude-3-5-sonnet-20241022)
⚠️  OpenAI   (rate limited, retrying in 45s)

Active: Ollama
Failovers today: 2
```

### 8. Use Streaming for Long Responses

Streaming provides immediate feedback:
```python
# Enable streaming in config
streaming:
  enabled: true
  chunk_size: 1
```

### 9. Organize Conversations

Export important conversations:
```python
> /export authentication_implementation.json
> /export --format markdown feature_discussion.md
```

### 10. Keep Configuration in Version Control

Store project config (without secrets):
```yaml
# .ai-assistant.yaml (committed to git)
routing:
  mode: auto
  
agents:
  default: code
  
cost:
  daily_limit: 5.0

# Secrets in environment variables
# ANTHROPIC_API_KEY in .env (gitignored)
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+C` | Cancel current request |
| `Ctrl+D` | Exit application |
| `Ctrl+L` | Clear screen |
| `Ctrl+R` | Search history |
| `↑`/`↓` | Navigate history |
| `Tab` | Auto-complete commands |

## Next Steps

- **[Configuration Reference](CONFIGURATION.md)** - Detailed configuration options
- **[API Reference](API_REFERENCE.md)** - Programmatic usage
- **[Tutorials](tutorials/)** - Step-by-step guides
- **[Examples](../examples/)** - Sample code
- **[Troubleshooting](TROUBLESHOOTING.md)** - Common issues

---

**Happy coding!** 🚀 For questions, check the [FAQ](FAQ.md) or join our community.