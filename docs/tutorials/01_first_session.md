# Tutorial 1: Your First Session

Learn the basics by completing your first AI Assistant session.

## What You'll Learn

- Starting the assistant
- Sending your first message
- Switching between agents
- Checking costs
- Exiting properly

## Prerequisites

- AI Assistant installed (see [Installation Guide](../INSTALLATION.md))
- At least one provider configured (Ollama or cloud)

## Step 1: Start the Assistant

Open your terminal and navigate to the project directory:

```bash
cd ai-assistant
source venv/bin/activate  # Activate virtual environment
python -m src.cli.agent_commands
```

You should see:

```
╔══════════════════════════════════════════════════════╗
║          AI Assistant v1.0.0                         ║
║     Multi-Provider AI Coding Assistant               ║
╚══════════════════════════════════════════════════════╝

Providers initialized:
  ✅ Ollama (codellama)
  ⚠️  Anthropic (not configured)
  ⚠️  OpenAI (not configured)

Active Agent: Code Agent
Routing Mode: auto

Type /help for commands or start chatting!
>
```

## Step 2: Send Your First Message

Type a simple message:

```
> Hello! What can you help me with?
```

The assistant will respond:

```
Code Agent:

Hello! I'm your AI coding assistant. I can help you with:

1. **Code Generation**: Write functions, classes, entire modules
2. **Debugging**: Find and fix bugs in your code
3. **Refactoring**: Improve code quality and structure
4. **File Operations**: Read, write, and edit files
5. **Git Integration**: Commit changes, check status
6. **Code Search**: Find patterns across your codebase
7. **Testing**: Write and run tests

What would you like to work on?

Cost: $0.0000 | Provider: ollama | Model: codellama
```

## Step 3: Try Code Generation

Let's generate some code:

```
> Create a Python function that validates email addresses
```

Response:

```python
Code Agent:

Here's a robust email validation function:

```python
import re
from typing import Optional

def validate_email(email: str) -> bool:
    """
    Validate an email address using regex.
    
    Args:
        email: Email address to validate
    
    Returns:
        True if valid, False otherwise
    
    Examples:
        >>> validate_email("user@example.com")
        True
        >>> validate_email("invalid.email")
        False
    """
    if not email or not isinstance(email, str):
        return False
    
    # RFC 5322 simplified regex pattern
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    return bool(re.match(pattern, email))


# Test cases
if __name__ == "__main__":
    test_emails = [
        "user@example.com",      # Valid
        "test.user@domain.co.uk", # Valid
        "invalid.email",          # Invalid
        "@example.com",           # Invalid
        "user@",                  # Invalid
    ]
    
    for email in test_emails:
        result = validate_email(email)
        print(f"{email:30} -> {'✓ Valid' if result else '✗ Invalid'}")
```

This function:
- Uses regex for validation
- Handles edge cases (None, empty string)
- Includes type hints and docstring
- Provides test cases

Would you like me to add more advanced validation or write unit tests?

Cost: $0.0000 | Provider: ollama | Model: codellama
```

## Step 4: Switch to Chat Agent

Try switching agents:

```
> /chat
```

Response:

```
Switched to Chat Agent (Standard Mode)

I'm now in conversational mode. Ask me anything!
>
```

Now ask a general question:

```
> Explain what an API is in simple terms
```

Response:

```
Chat Agent:

An API (Application Programming Interface) is like a waiter in a restaurant:

- **You** (the customer) want something from the kitchen
- **The waiter** (API) takes your order to the kitchen
- **The kitchen** (server) prepares what you asked for
- **The waiter** brings it back to you

In technical terms:
- APIs let different programs talk to each other
- You send a request for data or an action
- The API processes it and returns a response
- You get the data/result without knowing how it was made

Example: When you check the weather on your phone, your app uses a 
weather API to get the data from a weather service.

Cost: $0.0000 | Provider: ollama | Model: mistral
>
```

## Step 5: Check Your Costs

View spending:

```
> /cost
```

Response:

```
╔══════════════════════════════════════════════════════╗
║              Cost Summary                            ║
╚══════════════════════════════════════════════════════╝

Today:         $0.0000 / $10.00 (0%)
This Week:     $0.0000
This Month:    $0.0000

By Provider:
  Ollama:      $0.0000 (3 requests, 1,234 tokens)
  Anthropic:   $0.0000 (0 requests)
  OpenAI:      $0.0000 (0 requests)

Status: ✅ Within budget
>
```

Since we're using Ollama (local), all requests are free!

## Step 6: Try Different Modes

Switch chat modes:

```
> /mode hermes
```

Response:

```
Switched to Hermes Mode (Concise responses)
>
```

Ask the same question again:

```
> Explain what an API is
```

Response (much shorter):

```
Chat Agent (Hermes):

API = way for programs to communicate.
- Send request → get response
- Like menu at restaurant: shows what's available, how to order

Example: Weather app gets data via weather API.

Cost: $0.0000 | Provider: ollama
>
```

## Step 7: Check Status

View current status:

```
> /status
```

Response:

```
╔══════════════════════════════════════════════════════╗
║              System Status                           ║
╚══════════════════════════════════════════════════════╝

Active Agent:    Chat Agent (Hermes Mode)
Routing Mode:    auto
Active Provider: ollama (healthy)

Providers:
  ✅ Ollama      localhost:11434
  ⚠️  Anthropic  (not configured)
  ⚠️  OpenAI     (not configured)

Session:
  Started:       17:10:45
  Messages:      6
  Total Cost:    $0.00

Configuration:
  Daily Limit:   $10.00
  Used:          $0.00 (0%)
>
```

## Step 8: Exit

Exit the assistant:

```
> /exit
```

Or press `Ctrl+D`

Response:

```
╔══════════════════════════════════════════════════════╗
║              Session Summary                         ║
╚══════════════════════════════════════════════════════╝

Duration:        4m 32s
Messages:        6
Total Cost:      $0.00

Providers Used:
  Ollama:        6 requests, $0.00

Conversation saved.

Thank you for using AI Assistant!
```

## What You Learned

✅ Starting and stopping the assistant
✅ Sending messages and getting responses
✅ Switching between agents (Code, Chat)
✅ Changing chat modes (Standard, Hermes)
✅ Checking costs and status
✅ Exiting properly

## Next Steps

- **[Tutorial 2: Building a Feature](02_building_a_feature.md)** - Use Code Agent for real development
- **[Tutorial 3: Debugging Workflow](03_debugging_workflow.md)** - Find and fix bugs
- **[User Guide](../USER_GUIDE.md)** - Explore all features

## Troubleshooting

### Issue: Can't connect to Ollama

```bash
# Start Ollama
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

### Issue: No providers available

Configure a provider:

```bash
# Option 1: Install Ollama (free)
ollama pull codellama

# Option 2: Add API key (paid)
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Issue: Import errors

```bash
# Make sure you're in the project directory
cd ai-assistant

# Activate virtual environment
source venv/bin/activate

# Reinstall if needed
pip install -e .
```

---

**Congratulations!** You've completed your first session. Ready for more? Try [Tutorial 2](02_building_a_feature.md).
