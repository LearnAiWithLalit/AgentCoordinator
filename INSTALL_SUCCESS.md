# Installation Complete! 🎉

Congratulations! AI Assistant is now installed.

## What's Next?

### 1. Activate Your Environment

```bash
source venv/bin/activate
```

On Windows:
```bash
venv\Scripts\activate
```

### 2. Start Your First Session

```bash
ai-assistant start
```

### 3. Try These Commands

**Inside the interactive session:**

```
# Ask a question
You: Explain Python decorators

# Generate code
You: Write a function to calculate factorial

# Check cost
/cost

# List available models
/models list

# Switch agents
/code      # Code agent
/chat      # Chat agent
/browse    # Browser agent
/memory    # Memory agent

# Get help
/help
```

### 4. One-Shot Commands

**From your terminal:**

```bash
# Quick question
ai-assistant chat "What is asyncio?"

# Generate code
ai-assistant code "Create a REST API endpoint"

# Check status
ai-assistant status

# View models
ai-assistant models list
```

## Configuration

Your configuration is stored at:
```
~/.config/ai-assistant/config.yaml
```

Edit it manually or use:
```bash
ai-assistant config edit
```

## Add API Keys (Optional)

### OpenRouter (Recommended - 40+ models with one key)
```bash
export OPENROUTER_API_KEY="sk-or-..."
```

### Anthropic Claude
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### OpenAI
```bash
export OPENAI_API_KEY="sk-..."
```

Make them permanent by adding to `~/.bashrc` or `~/.zshrc`:
```bash
echo 'export OPENROUTER_API_KEY="your-key"' >> ~/.bashrc
source ~/.bashrc
```

## Documentation

- **[Quick Start Guide](QUICKSTART.md)** - 5-minute tutorial
- **[User Guide](docs/USER_GUIDE.md)** - Complete documentation
- **[Configuration Reference](docs/CONFIGURATION.md)** - All settings
- **[FAQ](docs/FAQ.md)** - Common questions
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Problem solving

## Tutorials

Check out `docs/tutorials/` for step-by-step guides:
- Getting Started
- Code Agent Workflows
- Cost Optimization
- Browser Automation
- Memory Agent Usage

## Need Help?

- **GitHub Issues**: https://github.com/YOUR_USERNAME/ai-assistant/issues
- **Discussions**: https://github.com/YOUR_USERNAME/ai-assistant/discussions
- **Documentation**: https://github.com/YOUR_USERNAME/ai-assistant/tree/main/docs

## Tips for Getting Started

### 1. Use Auto Mode
Let the assistant automatically choose between local and cloud models:
```bash
ai-assistant start --mode auto
```

### 2. Set a Budget
Prevent surprise costs:
```bash
ai-assistant config set cost.daily_limit 10.0
```

### 3. Try Different Agents
Each agent is specialized for different tasks:
- `/code` for development
- `/chat` for conversations
- `/browse` for web automation
- `/memory` for knowledge storage

### 4. Use Local Models First
Save money by using free Ollama models:
```bash
# Download a model
ollama pull hermes-3-llama-3.1-8b

# Use local-only mode
ai-assistant start --mode local_only
```

### 5. Check Your Spending
Monitor costs in real-time:
```
/cost           # Inside session
ai-assistant cost --today  # From terminal
```

## Common First-Time Questions

**Q: Which model should I use?**
A: Start with `auto` mode. It tries free local models first, then falls back to cloud if needed.

**Q: Do I need API keys?**
A: No! You can use 100% free local models with Ollama. API keys are optional for cloud providers.

**Q: How much does it cost?**
A: Local models (Ollama) are completely free. Cloud models vary:
- OpenRouter: From $0.10/million tokens
- Claude: ~$3/million tokens
- GPT-4: ~$10/million tokens

**Q: Is my code private?**
A: Yes! In `local_only` mode, everything runs on your machine. Cloud modes send requests to provider APIs.

**Q: Can I use multiple providers?**
A: Absolutely! That's the main feature. The assistant automatically switches between providers based on your mode and availability.

**Q: What if an API fails?**
A: Automatic failover! If one provider fails, the assistant tries the next one in your fallback chain.

## Examples to Try

### Example 1: Simple Code Generation
```
You: Create a Python function to merge two sorted lists
AI: [generates efficient merge function with tests]
```

### Example 2: Debugging Help
```
You: I'm getting a "list index out of range" error
[paste your code]
AI: [analyzes code, identifies issue, provides fix]
```

### Example 3: Learning
```
You: /chat
You: mode teacher
You: Explain how decorators work in Python
AI: [detailed educational explanation]
```

### Example 4: Web Testing
```
You: /browse
You: Test the contact form on example.com
AI: [opens browser, tests form, reports results]
```

## Keyboard Shortcuts

Inside interactive session:
- `Ctrl+C` - Cancel current request
- `Ctrl+D` - Exit session
- `Ctrl+R` - Search command history
- `Tab` - Auto-complete commands
- `Up/Down` - Navigate history

## Updating

To update to the latest version:
```bash
cd ai-assistant
git pull origin main
pip install -r requirements.txt --upgrade
```

## Uninstalling

If you need to remove AI Assistant:
```bash
# Remove virtual environment
rm -rf venv/

# Remove configuration (optional)
rm -rf ~/.config/ai-assistant/

# Remove data (optional - includes conversations)
rm -rf ~/.local/share/ai-assistant/
```

---

## Ready to Start?

```bash
source venv/bin/activate
ai-assistant start
```

**Happy coding! 🚀**

For help, type `/help` inside the session or visit our documentation.
