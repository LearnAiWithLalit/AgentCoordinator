# Quick Start Guide

Get up and running with AI Assistant in 5 minutes!

## Option 1: Fastest Way (With Unified API Gateway)

Access 40+ AI models with a single API key using Omniroute or OpenRouter!

### Choose Your Gateway

#### Option 1A: Omniroute (Recommended)

Visit [Omniroute](https://omniroute.online/) for unified access to Claude, GPT, Qwen, Nvidia, and more.

- Sign up at https://omniroute.online/
- Navigate to **API Keys** section
- Create a new API key
- Copy the key

#### Option 1B: OpenRouter (Alternative)

Visit [OpenRouter](https://openrouter.ai) and sign up for free credits.

- Sign up at https://openrouter.ai
- Navigate to **Keys** section
- Create a new API key
- Copy the key (starts with `sk-or-...`)

#### Option 1C: Both (Maximum Reliability)

Get both API keys for automatic failover!
- Omniroute tried first (primary)
- OpenRouter as fallback
- Maximum uptime guaranteed

### 2. Install

```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

The installer will:
- Check Python version
- Create virtual environment
- Install dependencies
- Optionally install Ollama
- Run setup wizard

### 3. Configure

**With Omniroute:**
```bash
export OMNIROUTE_API_KEY="your-omniroute-key"
```

**With OpenRouter:**
```bash
export OPENROUTER_API_KEY="sk-or-..."
```

**With Both (Recommended):**
```bash
export OMNIROUTE_API_KEY="your-omniroute-key"
export OPENROUTER_API_KEY="sk-or-..."
```

Or add to your shell profile:
```bash
# ~/.bashrc or ~/.zshrc
export OMNIROUTE_API_KEY="your-omniroute-key"
export OPENROUTER_API_KEY="sk-or-..."
```

### 4. Start

```bash
source venv/bin/activate
ai-assistant start
```

### 5. Try It!

```
You: Write hello world in Python
AI: Here's a simple hello world program:

    print("Hello, World!")

You: /models list
AI: Available models:
    • anthropic/claude-3.5-sonnet (Best for coding)
    • openai/gpt-4o (Powerful reasoning)
    • meta-llama/llama-3.1-8b-instruct (Fast & cheap)
    ... 40+ more models

You: /cost
AI: Session: $0.002 | Today: $0.05 | Budget: $10.00
```

---

## Option 2: With Local Models (100% Free!)

No API keys needed! Run everything locally.

### 1. Install Ollama

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**macOS:**
```bash
# Download from https://ollama.ai/download
# Or use Homebrew:
brew install ollama
```

**Windows:**
Download installer from https://ollama.ai/download

### 2. Download Model

```bash
# Recommended for coding
ollama pull hermes-3-llama-3.1-8b

# Or for general chat
ollama pull llama3.1

# Verify it works
ollama run hermes-3-llama-3.1-8b "Say hello"
```

### 3. Install AI Assistant

```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

### 4. Start (No API Key Needed!)

```bash
source venv/bin/activate
ai-assistant start --mode local_only
```

**Benefits:**
- 🆓 Zero cost
- 🔒 Complete privacy
- 📡 Works offline
- ⚡ Fast responses

---

## Option 3: Manual Installation

For more control over the installation process.

### Prerequisites

```bash
# Check Python version (need 3.10+)
python3 --version

# Install Python 3.11+ if needed
# Ubuntu/Debian:
sudo apt install python3.11 python3.11-venv

# macOS:
brew install python@3.11
```

### Step-by-Step

```bash
# 1. Clone repository
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant

# 2. Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Upgrade pip
pip install --upgrade pip setuptools wheel

# 4. Install dependencies
pip install -r requirements.txt

# 5. Install package
pip install -e .

# 6. Verify installation
python -c "import src; print('✓ Installation successful!')"

# 7. Run setup wizard
python -m src.cli.setup
```

---

## Common Commands

### Interactive Session

```bash
ai-assistant start
```

Once inside:
```
/code       # Switch to code agent
/chat       # Switch to chat agent
/browse     # Switch to browser agent
/memory     # Switch to memory agent

/cost       # Show spending
/models     # List models
/mode auto  # Change mode
/help       # Full help
```

### One-Shot Commands

```bash
# Ask a question
ai-assistant chat "Explain async/await in Python"

# Generate code
ai-assistant code "Create a FastAPI hello world app"

# List models
ai-assistant models list

# Check status
ai-assistant status

# View cost
ai-assistant cost --today
```

### Configuration

```bash
# Edit config file
ai-assistant config edit

# Show current config
ai-assistant config show

# Set budget
ai-assistant config set cost.daily_limit 15.0

# Change default model
ai-assistant config set providers.ollama.default_model llama3.1
```

---

## Popular Use Cases

### 1. Code Generation

```bash
ai-assistant start
```
```
You: Create a Python function to fetch data from an API with retry logic

AI: Here's a robust implementation:

[generates code with exponential backoff, error handling, etc.]

You: Add type hints and docstrings

AI: [updates code with type hints and documentation]

You: /cost
AI: This conversation: $0.004
```

### 2. Code Review

```bash
ai-assistant code review app.py
```

### 3. Debugging

```
You: /code
You: I'm getting a KeyError in my Flask app

AI: Let me help debug that. Can you share the error traceback?

You: [pastes error]

AI: The error occurs because... Here's the fix:
[provides solution with explanation]
```

### 4. Learning

```
You: /chat
You: mode teacher
AI: Teacher mode activated. I'll provide detailed explanations.

You: Explain how async/await works in Python

AI: [provides detailed explanation with examples and diagrams]
```

### 5. Web Testing

```
You: /browse
You: Go to example.com and check if login works

AI: [launches browser, tests login, reports results]
```

---

## Operating Modes

Switch modes on-the-fly:

```bash
# Try local first, fallback to cloud
ai-assistant start --mode auto

# Only local (free, private)
ai-assistant start --mode local_only

# Only cloud (best quality)
ai-assistant start --mode cloud_only

# Always cheapest option
ai-assistant start --mode cost_optimized
```

Inside interactive session:
```
/mode local_only    # Switch to local only
/mode auto          # Switch to auto
```

---

## Cost Management

### Set Budget

```bash
ai-assistant config set cost.daily_limit 10.0
```

### Check Spending

```bash
# Today's cost
ai-assistant cost --today

# This week
ai-assistant cost --week

# By provider
ai-assistant cost --by-provider
```

### Inside Session

```
/cost              # Session cost
/cost today        # Today's total
/cost breakdown    # Detailed breakdown
/budget            # Budget status
/optimize          # Get cost-saving suggestions
```

---

## Troubleshooting

### "Python version too old"

```bash
# Install Python 3.11+
# Ubuntu/Debian:
sudo apt install python3.11

# macOS:
brew install python@3.11

# Verify:
python3.11 --version
```

### "Cannot connect to Ollama"

```bash
# Check if running:
curl http://localhost:11434/api/tags

# Start Ollama:
ollama serve

# Or (Linux with systemd):
systemctl start ollama
```

### "API key not working"

```bash
# Verify it's set:
echo $OMNIROUTE_API_KEY
echo $OPENROUTER_API_KEY

# Set it:
export OMNIROUTE_API_KEY="your-key"
export OPENROUTER_API_KEY="your-key"

# Make it permanent (add to ~/.bashrc):
echo 'export OMNIROUTE_API_KEY="your-key"' >> ~/.bashrc
echo 'export OPENROUTER_API_KEY="your-key"' >> ~/.bashrc
source ~/.bashrc
```

### "ModuleNotFoundError"

```bash
# Make sure virtual environment is activated:
source venv/bin/activate

# Reinstall:
pip install -e .
```

---

## Next Steps

### 📖 Read Documentation

- **[User Guide](docs/USER_GUIDE.md)** - Complete feature documentation
- **[Configuration](docs/CONFIGURATION.md)** - All configuration options
- **[Omniroute Guide](docs/OMNIROUTE_GUIDE.md)** - Unified gateway setup
- **[OpenRouter Guide](docs/OPENROUTER_GUIDE.md)** - Alternative gateway setup
- **[FAQ](docs/FAQ.md)** - Common questions

### 🎓 Try Tutorials

- **[Getting Started](docs/tutorials/01-getting-started.md)** - Basics
- **[Code Agent](docs/tutorials/02-code-agent.md)** - Coding workflows
- **[Cost Optimization](docs/tutorials/03-cost-optimization.md)** - Save money
- **[Browser Automation](docs/tutorials/04-browser-automation.md)** - Web testing

### 💡 Examples

Check the `examples/` directory:
```bash
# Test providers
python examples/test_providers.py

# Test failover
python examples/test_failover.py

# Cost tracking
python examples/test_tracking.py
```

### 🚀 Advanced Usage

```bash
# Use specific model
ai-assistant chat "Hello" --model anthropic/claude-3.5-sonnet

# Export conversation
ai-assistant export --format markdown > conversation.md

# View history
ai-assistant history --last 10

# Interactive with custom config
ai-assistant start --config custom-config.yaml
```

---

## Getting Help

### Documentation
- **Installation**: [INSTALLATION.md](docs/INSTALLATION.md)
- **Troubleshooting**: [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
- **API Reference**: [API_REFERENCE.md](docs/API_REFERENCE.md)

### Community
- **GitHub Issues**: Report bugs or request features
- **Discussions**: Ask questions and share tips
- **Discord**: Join our community (coming soon)

### In-App Help

```bash
ai-assistant --help
ai-assistant start --help
ai-assistant models --help
```

Inside interactive session:
```
/help           # Full help
/help commands  # Command reference
/help agents    # Agent guide
```

---

## Tips & Tricks

### 1. Shell Alias

Add to `~/.bashrc` or `~/.zshrc`:
```bash
alias aia='ai-assistant'
alias aias='ai-assistant start'
alias aiac='ai-assistant chat'
```

### 2. Default Mode

Set in config:
```bash
ai-assistant config set routing.mode local_only
```

### 3. Quick Model Switch

```
You: @claude Write a function
AI: [uses Claude model]

You: @gpt Explain the above
AI: [uses GPT model]
```

### 4. Save API Costs

- Use `auto` mode - tries free local models first
- Set daily budgets
- Use cheaper models for simple tasks
- Check `/optimize` for suggestions

### 5. Keyboard Shortcuts

- `Ctrl+C` - Cancel current request
- `Ctrl+D` - Exit session
- `Ctrl+R` - Search history
- `Tab` - Auto-complete commands

---

**Ready to code? Start your first session:**

```bash
source venv/bin/activate
ai-assistant start
```

**Happy coding! 🚀**
