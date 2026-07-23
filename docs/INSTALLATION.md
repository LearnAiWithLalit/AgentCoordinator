# Installation Guide

Complete guide to installing and setting up the AI Assistant.

## Table of Contents

- [System Requirements](#system-requirements)
- [Installation Methods](#installation-methods)
- [Ollama Setup](#ollama-setup)
- [API Key Configuration](#api-key-configuration)
- [First-Time Setup](#first-time-setup)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## System Requirements

### Minimum Requirements

- **Python**: 3.11 or higher
- **RAM**: 4GB (8GB recommended for local models)
- **Storage**: 500MB for application + model storage
- **OS**: Linux, macOS, or Windows

### Recommended Requirements

- **Python**: 3.12+
- **RAM**: 16GB (for running larger local models)
- **Storage**: 10GB+ (for multiple local models)
- **CPU**: 4+ cores
- **GPU**: Optional, improves local model performance

### Network Requirements

- Internet connection for cloud providers (Anthropic, OpenAI)
- Can work offline with local providers (Ollama)

## Installation Methods

### Method 1: Standard Installation (Recommended)

1. **Clone the repository**:
```bash
git clone <repository-url>
cd ai-assistant
```

2. **Create virtual environment**:
```bash
# Create virtual environment
python3.11 -m venv venv

# Activate it
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

3. **Install dependencies**:
```bash
# Install main dependencies
pip install -r requirements.txt

# Or install in editable mode (for development)
pip install -e .
```

4. **Verify installation**:
```bash
python -c "import src; print('Installation successful!')"
```

### Method 2: From Source with Development Tools

For contributors and developers:

```bash
# Clone and enter directory
git clone <repository-url>
cd ai-assistant

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install with development dependencies
pip install -e ".[dev]"

# Verify installation
pytest tests/ -v
```

### Method 3: Using pip (Future)

Once published to PyPI:

```bash
pip install ai-assistant
```

### Method 4: Docker (Optional)

Coming soon - containerized deployment.

## Ollama Setup

Ollama provides free local AI models. Recommended for cost-free usage.

### Install Ollama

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

### Pull Models

Download AI models you want to use:

```bash
# For coding (recommended)
ollama pull codellama

# For general chat
ollama pull mistral

# For fast responses
ollama pull llama3.1

# List all available models
ollama list
```

### Verify Ollama

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Or test with a prompt
ollama run codellama "Write a hello world in Python"
```

### Common Ollama Models

| Model | Size | Best For | Speed |
|-------|------|----------|-------|
| codellama | 7B/13B/34B | Code generation | Medium |
| llama3.1 | 8B/70B | General purpose | Fast |
| mistral | 7B | Fast responses | Very Fast |
| deepseek-coder | 6.7B/33B | Code understanding | Medium |
| qwen2.5-coder | 7B | Multilingual code | Fast |

### Ollama Configuration

Default configuration works for most users. Customize in `~/.config/ai-assistant/config.yaml`:

```yaml
providers:
  ollama:
    enabled: true
    endpoint: http://localhost:11434
    default_model: codellama
    timeout: 120
    max_tokens: 4096
```

## API Key Configuration

Configure cloud providers for higher quality responses.

### Anthropic Claude

1. **Get API Key**:
   - Visit https://console.anthropic.com
   - Sign up or log in
   - Navigate to API Keys
   - Create new key

2. **Set API Key**:

**Option A: Environment Variable (Recommended)**
```bash
# Linux/macOS (add to ~/.bashrc or ~/.zshrc)
export ANTHROPIC_API_KEY="sk-ant-..."

# Windows PowerShell
$env:ANTHROPIC_API_KEY="sk-ant-..."
```

**Option B: Configuration File**
```yaml
# ~/.config/ai-assistant/config.yaml
providers:
  anthropic:
    enabled: true
    api_key: "sk-ant-..."
```

**Option C: .env File**
```bash
# Create .env file in project root
ANTHROPIC_API_KEY=sk-ant-...
```

### OpenAI

1. **Get API Key**:
   - Visit https://platform.openai.com
   - Sign up or log in
   - Navigate to API Keys
   - Create new secret key

2. **Set API Key**:

```bash
# Environment variable
export OPENAI_API_KEY="sk-..."

# Or in config.yaml
providers:
  openai:
    enabled: true
    api_key: "sk-..."
```

### Security Best Practices

- **Never commit API keys to version control**
- **Use environment variables in production**
- **Restrict file permissions**: `chmod 600 ~/.config/ai-assistant/config.yaml`
- **Rotate keys regularly**
- **Monitor usage in provider dashboards**

## First-Time Setup

### 1. Run Setup Wizard

```bash
# Interactive setup (coming soon)
python -m src.setup
```

### 2. Manual Configuration

Create user configuration:

```bash
# Create config directory
mkdir -p ~/.config/ai-assistant

# Create config file
cat > ~/.config/ai-assistant/config.yaml << 'EOF'
version: "1.0"

providers:
  ollama:
    enabled: true
    default_model: codellama
  
  anthropic:
    enabled: false  # Enable after adding API key
  
  openai:
    enabled: false  # Enable after adding API key

routing:
  mode: auto
  fallback_chain:
    - ollama
    - anthropic
    - openai

cost:
  daily_limit: 10.0
  warning_threshold: 8.0

storage:
  database_path: ~/.local/share/ai-assistant/app.db
  conversations_path: ~/.local/share/ai-assistant/conversations
  memory_path: ~/.local/share/ai-assistant/memory
EOF
```

### 3. Create Storage Directories

```bash
mkdir -p ~/.local/share/ai-assistant/{conversations,memory,backups}
```

### 4. Initialize Database

```bash
python -c "from src.storage import DatabaseManager; DatabaseManager().initialize()"
```

## Verification

### Test Installation

```python
# test_install.py
import asyncio
from src.providers import ProviderRouter
from src.config import load_config

async def test():
    config = load_config()
    router = ProviderRouter.from_config(config)
    
    print("Testing providers...")
    
    # Test health check
    health = await router.health_check_all()
    
    for provider, status in health.items():
        emoji = "✅" if status else "❌"
        print(f"{emoji} {provider}: {'Available' if status else 'Unavailable'}")
    
    # Test simple request
    if any(health.values()):
        print("\nTesting chat...")
        response = await router.chat([
            {"role": "user", "content": "Say 'Installation successful!'"}
        ])
        print(f"Response: {response.content}")
        print(f"Provider: {response.provider}")
        print(f"Cost: ${response.cost:.4f}")

if __name__ == "__main__":
    asyncio.run(test())
```

Run the test:
```bash
python test_install.py
```

Expected output:
```
Testing providers...
✅ ollama: Available
✅ anthropic: Available
❌ openai: Unavailable

Testing chat...
Response: Installation successful!
Provider: ollama
Cost: $0.0000
```

### Verify Components

```bash
# Check Python version
python --version  # Should be 3.11+

# Check dependencies
pip list | grep -E "anthropic|openai|chromadb|rich|typer"

# Check Ollama
curl http://localhost:11434/api/tags

# Check database
ls -lh ~/.local/share/ai-assistant/app.db
```

## Troubleshooting

### Python Version Issues

**Problem**: `python3.11: command not found`

**Solution**:
```bash
# Install Python 3.11+
# Ubuntu/Debian:
sudo apt update
sudo apt install python3.11 python3.11-venv

# macOS:
brew install python@3.11

# Or use pyenv:
pyenv install 3.11.0
pyenv global 3.11.0
```

### Dependency Installation Fails

**Problem**: `error: could not build wheels for ...`

**Solution**:
```bash
# Upgrade pip and setuptools
pip install --upgrade pip setuptools wheel

# Install build dependencies (Linux)
sudo apt install python3.11-dev build-essential

# Try again
pip install -r requirements.txt
```

### Ollama Connection Failed

**Problem**: `Cannot connect to Ollama at http://localhost:11434`

**Solutions**:
```bash
# Check if Ollama is running
ps aux | grep ollama

# Start Ollama
ollama serve

# Or restart it
systemctl restart ollama  # Linux with systemd

# Check firewall
sudo ufw allow 11434/tcp
```

### API Key Not Working

**Problem**: `Authentication failed: Invalid API key`

**Solutions**:
1. Verify key is correct (no extra spaces)
2. Check key hasn't been revoked in provider dashboard
3. Verify environment variable is set:
   ```bash
   echo $ANTHROPIC_API_KEY
   ```
4. Try setting key directly in config file temporarily

### Storage Permission Denied

**Problem**: `Permission denied: ~/.local/share/ai-assistant/app.db`

**Solution**:
```bash
# Fix permissions
chmod 755 ~/.local/share/ai-assistant
chmod 644 ~/.local/share/ai-assistant/app.db

# Or recreate directory
rm -rf ~/.local/share/ai-assistant
mkdir -p ~/.local/share/ai-assistant
```

### Import Errors

**Problem**: `ModuleNotFoundError: No module named 'src'`

**Solution**:
```bash
# Make sure you're in the project directory
cd ai-assistant

# And virtual environment is activated
source venv/bin/activate

# Install in editable mode
pip install -e .
```

### ChromaDB Issues

**Problem**: `Failed to initialize ChromaDB`

**Solution**:
```bash
# Reinstall ChromaDB
pip uninstall chromadb
pip install chromadb --no-cache-dir

# Clear ChromaDB data
rm -rf ~/.local/share/ai-assistant/memory
```

## Next Steps

After successful installation:

1. **Read the [User Guide](USER_GUIDE.md)** - Learn how to use all features
2. **Try the [Tutorials](tutorials/)** - Step-by-step walkthroughs
3. **Explore [Examples](../examples/)** - Sample code
4. **Configure [Settings](CONFIGURATION.md)** - Customize to your needs

## Getting Help

If you encounter issues not covered here:

1. Check [Troubleshooting Guide](TROUBLESHOOTING.md)
2. Search [GitHub Issues](https://github.com/...)
3. Ask in [GitHub Discussions](https://github.com/...)
4. Join our community chat

## Updating

To update to the latest version:

```bash
cd ai-assistant
git pull origin main
pip install -r requirements.txt --upgrade
```

---

**Installation complete!** 🎉 Start using the assistant with the [User Guide](USER_GUIDE.md).
