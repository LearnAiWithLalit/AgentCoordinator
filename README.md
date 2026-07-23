# AI Assistant - Multi-Provider AI Coding Tool

> Your intelligent coding companion with multi-provider support, cost optimization, and specialized agents

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![GitHub Stars](https://img.shields.io/github/stars/YOUR_USERNAME/ai-assistant?style=social)](https://github.com/YOUR_USERNAME/ai-assistant)

A powerful, local-first AI coding assistant with multi-provider support, intelligent failover, and specialized agents. Built for developers who want control, flexibility, and cost optimization without sacrificing quality.

## Desktop App

You do not need to use the terminal for normal use. On Linux, open `AI Assistant.desktop`; on Windows, double-click `launch-gui.bat`. Both launch the native desktop app with a chat workspace, project-folder picker, and agent selector. The app uses the same local providers and configuration as the CLI. On first use, configure a provider in `config/default.yaml` or install and enable Ollama.

---

## ✨ Features at a Glance

<table>
<tr>
<td width="50%">

### 🤖 **4 Specialized Agents**
- **Code Agent** - Development & debugging
- **Chat Agent** - Multiple conversation modes
- **Browser Agent** - Web automation & testing
- **Memory Agent** - Semantic knowledge base

</td>
<td width="50%">

### 🔌 **Multi-Provider Support**
- **Omniroute** - 40+ models, unified gateway
- **OpenRouter** - 40+ models, alternative gateway
- **Ollama** - Free local models
- **Claude** - Advanced reasoning
- **OpenAI** - GPT models

</td>
</tr>
<tr>
<td>

### 💰 **Cost Management**
- Real-time cost tracking
- Daily/monthly budgets
- Automatic optimization
- Per-provider breakdown

</td>
<td>

### 🔄 **Smart Features**
- Automatic failover
- Circuit breaker pattern
- Streaming responses
- Local-first storage

</td>
</tr>
</table>

---

## 🚀 Quick Start

### One-Line Install

```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git && cd ai-assistant && ./install.sh
```

The installer handles everything:
- ✓ Python version check
- ✓ Virtual environment setup
- ✓ Dependency installation
- ✓ Optional Ollama setup
- ✓ Configuration wizard

### First Command

```bash
source venv/bin/activate
ai-assistant start
```

**That's it!** You're ready to code with AI assistance.

---

## 📦 Installation Options

### Option 1: Automated Installer (Recommended)

Perfect for quick setup with guided configuration:

```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

### Option 2: Manual Installation

For more control over the installation process:

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -e .

# Run setup wizard
python -m src.cli.setup
```

### Option 3: Docker

Run in an isolated container:

```bash
docker-compose up -d
docker exec -it ai-assistant ai-assistant start
```

### Option 4: PyPI (Coming Soon)

```bash
pip install ai-assistant
ai-assistant setup
ai-assistant start
```

**📖 Detailed instructions:** [Installation Guide](docs/INSTALLATION.md)  
**⚡ Quick reference:** [Quick Start Guide](QUICKSTART.md)

---

## 💡 Why AI Assistant?

| Problem | Solution |
|---------|----------|
| **Vendor Lock-in** | Use multiple providers interchangeably |
| **High API Costs** | Start free with local models, scale to cloud |
| **Privacy Concerns** | Local-first with optional cloud |
| **Complex Setup** | One-line install with guided wizard |
| **Unreliable APIs** | Automatic failover between providers |
| **Cost Surprises** | Real-time tracking with budget limits |

---

## 🎯 Use Cases

### For Individual Developers
- **Learn & Experiment** - Free local models, no API costs
- **Code Generation** - Write functions, classes, tests
- **Debugging** - Get help finding and fixing bugs
- **Code Review** - Automated reviews with suggestions
- **Documentation** - Generate docstrings and comments

### For Teams
- **Cost Control** - Shared budgets and tracking
- **Flexibility** - Each developer chooses their provider
- **Privacy** - Sensitive code stays local
- **Reliability** - Automatic failover ensures uptime

### For Projects
- **Web Testing** - Browser automation with Playwright
- **Knowledge Base** - Project memory with semantic search
- **Multi-Model** - Use best model for each task
- **Integration** - Easy to embed in scripts and workflows

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    CLI Interface                            │
│               (Typer + Rich Terminal UI)                    │
└──────────────────┬──────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                Agent Coordinator                            │
│          (Intelligent Request Routing)                      │
├─────────────┬──────────────┬──────────────┬─────────────────┤
│ Code Agent  │ Chat Agent   │ Browser      │ Memory Agent    │
│ Development │ 4 Modes      │ Playwright   │ RAG + ChromaDB  │
└─────────────┴──────────────┴──────────────┴─────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│          Provider Router (Smart Failover)                   │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐             │
│  │ OpenRouter │ │  Ollama    │ │ Anthropic  │  ┌────────┐ │
│  │ 40+ Models │ │  (Local)   │ │  (Cloud)   │  │OpenAI  │ │
│  └────────────┘ └────────────┘ └────────────┘  └────────┘ │
│  Circuit Breaker • Retry Logic • Cost Optimization          │
└─────────────────────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│        Storage Layer (SQLite + ChromaDB)                    │
│  • Conversations • Cost Tracking • Memory Vectors • History │
└─────────────────────────────────────────────────────────────┘
```

## 🤖 Specialized Agents

### 🔧 Code Agent
*Your AI pair programmer*

- Code generation and refactoring
- File operations and git integration
- Code search and analysis
- Debugging and testing
- Automated code reviews

**Example:**
```
You: Create a FastAPI app with user authentication
AI: [generates complete app with JWT auth, database models, tests]

You: Add rate limiting
AI: [adds rate limiting middleware with Redis backend]
```

### 💬 Chat Agent
*Flexible conversation partner*

**4 Conversation Modes:**
- **Standard** - General conversation
- **Hermes** - Focused, concise responses
- **Assistant** - Helpful, detailed guidance
- **Teacher** - Educational explanations

**Example:**
```
You: mode teacher
AI: Teacher mode activated

You: Explain asyncio
AI: [detailed educational explanation with examples and diagrams]
```

### 🌐 Browser Agent
*Automated web testing*

- Browser automation with Playwright
- Screenshot capture and visual testing
- Web scraping and data extraction
- Form filling and interaction
- E2E testing workflows

**Example:**
```
You: Test login flow on staging.example.com
AI: [opens browser, tests login, reports results with screenshots]
```

### 🧠 Memory Agent
*Project knowledge base*

- Store and retrieve project knowledge
- RAG (Retrieval Augmented Generation)
- Semantic search with ChromaDB
- Context-aware responses
- Team knowledge sharing

**Example:**
```
You: Remember: our API uses OAuth2 with PKCE flow
AI: Stored in memory

[Later in different session]
You: How does our authentication work?
AI: Your API uses OAuth2 with PKCE flow [retrieves from memory]
```

## ⚙️ Operating Modes

| Mode | Behavior | Cost | Best For |
|------|----------|------|----------|
| **Auto** | Local first, cloud fallback | Low | Development, optimization |
| **Local Only** | Ollama only | $0 | Privacy, offline work |
| **Cloud Only** | Anthropic/OpenAI only | Variable | Production, best quality |
| **Cost Optimized** | Always cheapest option | Minimal | Budget-conscious use |

**Switch modes anytime:**
```bash
ai-assistant start --mode local_only
# Or inside session: /mode auto
```

## Cost Management

Track and control your AI spending:

```python
# Set daily budget
router.set_cost_limit(10.0)  # $10 per day

# Check spending
stats = router.get_stats()
print(f"Today: ${stats['daily_cost']:.2f}")

# Get cost breakdown
for provider in stats['providers']:
    print(f"{provider['name']}: ${provider['cost']:.2f}")
```

Features:
- Real-time cost tracking
- Daily/monthly budgets
- Per-provider breakdown
- Cost alerts and warnings
- Automatic optimization recommendations

## ⚙️ Configuration

**Quick Config:**
```bash
ai-assistant config edit              # Edit in default editor
ai-assistant config show              # Show current config
ai-assistant config set key value     # Set specific value
```

**Configuration Precedence:**
1. Environment variables (highest)
2. User config (`~/.config/ai-assistant/config.yaml`)
3. Project config (`./.ai-assistant/config.yaml`)
4. Default config

**Example Config:**
```yaml
version: "1.0"

providers:
  openrouter:
    enabled: true
    api_key: ${OPENROUTER_API_KEY}
    default_model: anthropic/claude-3.5-sonnet
  
  ollama:
    enabled: true
    endpoint: http://localhost:11434
    default_model: hermes-3-llama-3.1-8b
  
  anthropic:
    enabled: true
    api_key: ${ANTHROPIC_API_KEY}
    default_model: claude-3-5-sonnet-20241022

routing:
  mode: auto
  fallback_chain:
    - ollama
    - openrouter
    - anthropic

cost:
  daily_limit: 10.0
  warning_threshold: 8.0
  monthly_limit: 300.0
```

**📖 Full reference:** [Configuration Guide](docs/CONFIGURATION.md)

## 📚 Documentation

### Getting Started
- **[Quick Start Guide](QUICKSTART.md)** - Get running in 5 minutes
- **[Installation Guide](docs/INSTALLATION.md)** - Detailed setup instructions
- **[User Guide](docs/USER_GUIDE.md)** - Complete feature documentation

### Configuration & Usage
- **[Configuration Reference](docs/CONFIGURATION.md)** - All configuration options
- **[OpenRouter Guide](docs/OPENROUTER_GUIDE.md)** - Multi-model setup
- **[Model Selection](docs/MODEL_SELECTION.md)** - Choose the right model
- **[FAQ](docs/FAQ.md)** - Frequently asked questions

### Advanced Topics
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Common issues and solutions
- **[Cost Optimization](docs/tutorials/03-cost-optimization.md)** - Save money
- **[Browser Automation](docs/tutorials/04-browser-automation.md)** - Web testing

### Development
- **[Contributing Guide](CONTRIBUTING.md)** - How to contribute
- **[Changelog](CHANGELOG.md)** - Version history

## 📊 Example Usage

### Interactive Session

```bash
$ ai-assistant start

╔══════════════════════════════════════╗
║   🤖 AI Assistant                    ║
║   Multi-Provider AI Coding Tool      ║
╚══════════════════════════════════════╝

Mode: auto | Provider: ollama | Model: hermes-3-llama-3.1-8b

You: Write a function to validate email addresses

AI: Here's a robust email validation function:

[Generated code with regex, tests, and documentation]

Cost: $0.00 (local model)

You: /cost
Session: $0.00 | Today: $0.00 | Budget: $10.00 ✓

You: /models list
Available Models:
  • hermes-3-llama-3.1-8b (ollama) - FREE
  • claude-3-5-sonnet (anthropic) - $3.00/M tokens
  • gpt-4o-mini (openai) - $0.15/M tokens
```

### Programmatic API

```python
import asyncio
from src.providers import ProviderRouter
from src.agents import CodeAgent

async def main():
    # Initialize with auto failover
    router = ProviderRouter.from_config()
    agent = CodeAgent(router)
    
    # Generate code
    response = await agent.generate_code(
        "Create a FastAPI endpoint for user registration"
    )
    
    print(response.code)
    print(f"Provider: {response.provider}")
    print(f"Cost: ${response.cost:.4f}")

asyncio.run(main())
```

### One-Shot Commands

```bash
# Quick question
$ ai-assistant chat "Explain Python decorators"

# Generate code
$ ai-assistant code "Create a binary search function"

# With specific model
$ ai-assistant chat "Hello" --model claude-3-5-sonnet

# Check status
$ ai-assistant status
╭─────────────── System Status ───────────────╮
│ Providers: 3 available (ollama, claude, gpt)│
│ Today's Cost: $0.23 / $10.00                │
│ Requests: 45 (38 local, 7 cloud)            │
│ Avg Response: 1.2s                          │
╰──────────────────────────────────────────────╯
```

## 📋 Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **Python** | 3.10+ | 3.11+ |
| **RAM** | 4GB | 16GB (for local models) |
| **Storage** | 500MB | 10GB+ (with models) |
| **OS** | Linux, macOS, Windows | Any |

**Optional:**
- Ollama (for free local models)
- API keys for cloud providers
- Playwright (for browser automation)

## ⚡ Performance

| Metric | Local (Ollama) | Cloud (API) |
|--------|----------------|-------------|
| **Speed** | 20-50 tokens/sec | 50-100 tokens/sec |
| **Cost** | $0.00 | $0.10-$10 per million tokens |
| **Latency** | <100ms | 200-500ms |
| **Privacy** | 100% local | Sent to provider |
| **Offline** | ✓ Works offline | ✗ Requires internet |

## Project Structure

```
ai-assistant/
├── src/
│   ├── providers/      # Provider abstraction layer
│   ├── agents/         # Specialized agents
│   ├── config/         # Configuration management
│   ├── storage/        # SQLite + ChromaDB storage
│   ├── tracking/       # Cost and usage tracking
│   ├── cli/            # Command-line interface
│   └── utils/          # Utilities
├── config/             # Configuration files
├── docs/               # Documentation
├── examples/           # Example code
├── tests/              # Test suite
└── storage/            # Local data (gitignored)
```

## 🤝 Contributing

We welcome contributions! Here's how to get involved:

- **🐛 Report bugs** - [Open an issue](https://github.com/YOUR_USERNAME/ai-assistant/issues/new?template=bug_report.md)
- **💡 Request features** - [Share your ideas](https://github.com/YOUR_USERNAME/ai-assistant/issues/new?template=feature_request.md)
- **📝 Improve docs** - Help make documentation better
- **🔧 Submit PRs** - See [Contributing Guide](CONTRIBUTING.md)

**Development Setup:**
```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
pip install -e ".[dev]"
pytest tests/ -v
```

## 🗺️ Roadmap

### Version 1.1 (Next Release)
- [ ] Google Gemini provider
- [ ] Cohere integration
- [ ] Web UI for monitoring
- [ ] VS Code extension
- [ ] Plugin system

### Version 1.2 (Future)
- [ ] Multi-user support
- [ ] Cloud sync (optional)
- [ ] Advanced caching
- [ ] Custom model fine-tuning
- [ ] Team collaboration features

**See [Projects](https://github.com/YOUR_USERNAME/ai-assistant/projects) for detailed roadmap.**

## 💬 Community & Support

- **📖 Documentation**: [Full docs](docs/)
- **🐛 Issues**: [GitHub Issues](https://github.com/YOUR_USERNAME/ai-assistant/issues)
- **💬 Discussions**: [GitHub Discussions](https://github.com/YOUR_USERNAME/ai-assistant/discussions)
- **⭐ Star us**: If you find this useful!

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

Free to use for personal and commercial projects.

## 🙏 Acknowledgments

Built with excellent open-source tools:

- **[Anthropic Claude](https://anthropic.com)** - Advanced AI reasoning
- **[OpenAI](https://openai.com)** - GPT models
- **[Ollama](https://ollama.ai)** - Local AI runtime
- **[OpenRouter](https://openrouter.ai)** - Multi-model access
- **[ChromaDB](https://www.trychroma.com)** - Vector database
- **[Rich](https://rich.readthedocs.io)** - Beautiful terminal UI
- **[Typer](https://typer.tiangolo.com)** - CLI framework
- **[Playwright](https://playwright.dev)** - Browser automation

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=YOUR_USERNAME/ai-assistant&type=Date)](https://star-history.com/#YOUR_USERNAME/ai-assistant&Date)

---

<div align="center">

**Made with ❤️ for developers who want control over their AI tools**

[⬆ Back to Top](#ai-assistant---multi-provider-ai-coding-tool)

</div>
