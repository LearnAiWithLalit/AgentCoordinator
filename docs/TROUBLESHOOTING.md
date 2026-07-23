# Troubleshooting Guide

Common issues and solutions for AI Assistant.

## Table of Contents

- [Installation Issues](#installation-issues)
- [Runtime Issues](#runtime-issues)
- [Provider Issues](#provider-issues)
- [Cost & Budget Issues](#cost--budget-issues)
- [Agent Issues](#agent-issues)
- [Storage Issues](#storage-issues)
- [Performance Issues](#performance-issues)
- [Network Issues](#network-issues)

## Installation Issues

### Python Version Conflicts

**Problem**: `python3.11: command not found` or wrong Python version

**Solution**:
```bash
# Check current version
python --version

# Install Python 3.11+ on Ubuntu/Debian
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev

# Install on macOS
brew install python@3.11

# Or use pyenv
curl https://pyenv.run | bash
pyenv install 3.11.0
pyenv global 3.11.0
```

### Dependency Installation Fails

**Problem**: `error: could not build wheels for chromadb` or similar

**Solution**:
```bash
# Update pip and build tools
pip install --upgrade pip setuptools wheel

# Install system dependencies (Ubuntu/Debian)
sudo apt install python3.11-dev build-essential

# Install system dependencies (macOS)
xcode-select --install

# Try installing with no cache
pip install --no-cache-dir -r requirements.txt

# If ChromaDB fails specifically
pip install chromadb --no-build-isolation
```

### Import Errors

**Problem**: `ModuleNotFoundError: No module named 'src'`

**Solution**:
```bash
# Make sure you're in project directory
cd ai-assistant

# Activate virtual environment
source venv/bin/activate

# Install in editable mode
pip install -e .

# Verify installation
python -c "import src; print('Success!')"
```

### Virtual Environment Issues

**Problem**: Can't activate virtual environment or packages not found

**Solution**:
```bash
# Delete old venv
rm -rf venv

# Create fresh virtual environment
python3.11 -m venv venv

# Activate it
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

## Runtime Issues

### Application Won't Start

**Problem**: Application crashes on startup

**Diagnostic steps**:
```bash
# 1. Check Python version
python --version

# 2. Verify dependencies
pip list | grep -E "anthropic|openai|chromadb|rich|typer"

# 3. Test config loading
python -c "from src.config import load_config; config = load_config(); print('Config OK')"

# 4. Test database
python -c "from src.storage import DatabaseManager; db = DatabaseManager(); print('DB OK')"

# 5. Enable debug logging
export AI_ASSISTANT_LOG_LEVEL=DEBUG
python -m src.cli.agent_commands
```

**Common fixes**:
```bash
# Reinitialize database
python -c "from src.storage import DatabaseManager; DatabaseManager().initialize()"

# Reset configuration to defaults
rm ~/.config/ai-assistant/config.yaml
cp config/default.yaml ~/.config/ai-assistant/config.yaml

# Clear caches
rm -rf ~/.cache/ai-assistant
```

### Configuration Loading Errors

**Problem**: `ConfigurationError: Invalid configuration`

**Solution**:
```bash
# Validate config file
python -m src.config.validator ~/.config/ai-assistant/config.yaml

# Check for syntax errors (YAML)
python -c "import yaml; yaml.safe_load(open('config/user.yaml'))"

# Test with default config
AI_ASSISTANT_CONFIG_PATH=config/default.yaml python -m src.cli.agent_commands
```

**Common YAML syntax issues**:
```yaml
# Wrong: missing quotes around special characters
api_key: sk-ant-api_key:with:colons

# Right: quote strings with special characters
api_key: "sk-ant-api_key:with:colons"

# Wrong: incorrect indentation
providers:
ollama:
  enabled: true

# Right: consistent indentation (2 spaces)
providers:
  ollama:
    enabled: true
```

### Database Locked

**Problem**: `sqlite3.OperationalError: database is locked`

**Solution**:
```bash
# Check for other processes
ps aux | grep ai-assistant

# Kill hung processes
pkill -f ai-assistant

# Check for lock file
ls -la ~/.local/share/ai-assistant/app.db-lock
rm ~/.local/share/ai-assistant/app.db-lock

# If database is corrupted
sqlite3 ~/.local/share/ai-assistant/app.db "PRAGMA integrity_check;"

# Rebuild database from backup
cp ~/.local/share/ai-assistant/backups/app.db.backup ~/.local/share/ai-assistant/app.db
```

### Out of Memory

**Problem**: `MemoryError` or system freezes

**Solutions**:

**1. Reduce model size**:
```yaml
providers:
  ollama:
    default_model: mistral  # Use smaller 7B model instead of 13B/34B
```

**2. Limit conversation history**:
```yaml
storage:
  max_conversation_history: 50  # Reduce from 100
```

**3. Use cloud providers instead**:
```yaml
routing:
  mode: cloud_only  # Don't run local models
```

**4. Increase system swap** (Linux):
```bash
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

## Provider Issues

### Ollama Connection Failed

**Problem**: `Cannot connect to Ollama at http://localhost:11434`

**Diagnostic steps**:
```bash
# 1. Check if Ollama is running
ps aux | grep ollama

# 2. Test connection
curl http://localhost:11434/api/tags

# 3. Check firewall
sudo ufw status
sudo ufw allow 11434/tcp

# 4. Check Ollama logs
journalctl -u ollama -f  # Linux with systemd
```

**Solutions**:
```bash
# Start Ollama
ollama serve

# Or as systemd service (Linux)
sudo systemctl start ollama
sudo systemctl enable ollama

# Restart Ollama
sudo systemctl restart ollama

# Check Ollama configuration
cat ~/.ollama/config.json
```

**Different endpoint**:
```yaml
providers:
  ollama:
    endpoint: http://192.168.1.100:11434  # Remote Ollama
```

### Ollama Models Not Found

**Problem**: `Model 'codellama' not found`

**Solution**:
```bash
# List installed models
ollama list

# Pull required model
ollama pull codellama

# Pull multiple models
ollama pull mistral
ollama pull llama3.1

# Verify model is available
ollama run codellama "test"
```

### Anthropic API Errors

**Problem**: `AuthenticationError: Invalid API key`

**Solutions**:
```bash
# 1. Verify API key is set
echo $ANTHROPIC_API_KEY

# 2. Test API key directly
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"claude-3-5-haiku-20241022","max_tokens":10,"messages":[{"role":"user","content":"Hi"}]}'

# 3. Check for whitespace
export ANTHROPIC_API_KEY=$(echo $ANTHROPIC_API_KEY | tr -d '[:space:]')

# 4. Regenerate key at console.anthropic.com
```

**Problem**: `RateLimitError: Rate limit exceeded`

**Solutions**:
```yaml
# 1. Reduce concurrent requests
routing:
  max_retries: 2

# 2. Add retry delay
failover:
  retry:
    base_delay_seconds: 2.0

# 3. Use auto mode to fallback
routing:
  mode: auto
  fallback_chain:
    - ollama      # Try free local first
    - anthropic
```

**Problem**: `QuotaExceededError: Monthly quota exceeded`

**Solution**: Upgrade your Anthropic plan or use different provider.

### OpenAI API Errors

**Problem**: `openai.error.AuthenticationError: Incorrect API key`

**Solutions**: Same as Anthropic above

**Problem**: `openai.error.RateLimitError`

**Solution**:
```yaml
# Configure rate limits
failover:
  quota_manager:
    rate_limits:
      openai:
        requests_per_minute: 30  # Reduce from 60
```

### Provider Failover Not Working

**Problem**: Failover doesn't switch to next provider

**Diagnostic**:
```python
# Check failover status
python -c "
from src.providers import ProviderRouter
router = ProviderRouter.from_config()
print(router.get_failover_status())
"
```

**Solutions**:
```yaml
# 1. Enable failover
failover:
  enabled: true

# 2. Check circuit breaker settings
failover:
  circuit_breaker:
    failure_threshold: 3  # Opens after 3 failures

# 3. Verify fallback chain
routing:
  fallback_chain:
    - ollama
    - anthropic
    - openai
```

## Cost & Budget Issues

### Unexpected High Costs

**Problem**: Costs higher than expected

**Diagnostic**:
```bash
# Check detailed cost breakdown
python -m src.tracking.reports --detailed

# Check which requests were expensive
python -c "
from src.tracking import CostTracker
tracker = CostTracker()
expensive = tracker.get_expensive_requests(min_cost=0.10)
for req in expensive:
    print(f'{req.timestamp}: ${req.cost:.4f} - {req.model}')
"
```

**Solutions**:
```yaml
# 1. Set stricter budget
cost:
  daily_limit: 5.0
  per_request_max: 0.50

# 2. Use cheaper models
agents:
  code:
    primary_model: codellama  # Free local
    fallback_model: claude-3-5-haiku-20241022  # Cheaper cloud
  
  chat:
    primary_model: mistral  # Free local
    fallback_model: gpt-4o-mini  # Cheapest cloud

# 3. Enable cost optimization
cost:
  optimization:
    enabled: true
    prefer_local_for_simple_tasks: true
```

### Budget Limit Not Working

**Problem**: Spending exceeds set budget

**Diagnostic**:
```bash
# Check budget status
python -c "
from src.tracking import CostTracker
tracker = CostTracker()
print(tracker.check_budget_status())
"
```

**Solutions**:
```yaml
# Make sure cost tracking is enabled
cost:
  enabled: true
  daily_limit: 10.0

# Enable strict enforcement
cost:
  strict_enforcement: true  # Reject requests over budget
```

### Cost Tracking Inaccurate

**Problem**: Reported costs don't match provider bills

**Causes**:
1. Token counting slightly different
2. Provider pricing changed
3. Batch API discounts not reflected
4. Cached completions counted incorrectly

**Solutions**:
```bash
# 1. Update pricing data
python -m src.tracking.pricing --update

# 2. Compare with provider dashboard
# Anthropic: https://console.anthropic.com/settings/billing
# OpenAI: https://platform.openai.com/usage

# 3. Export and reconcile
python -m src.tracking.reports --export costs.csv
```

## Agent Issues

### Agent Not Responding

**Problem**: Agent hangs or doesn't respond

**Diagnostic**:
```bash
# Check provider status
curl http://localhost:11434/api/tags  # Ollama

# Check logs
tail -f ~/.local/share/ai-assistant/logs/app.log

# Test simple request
python -c "
import asyncio
from src.agents import ChatAgent
from src.providers import ProviderRouter

async def test():
    router = ProviderRouter.from_config()
    agent = ChatAgent(router)
    response = await agent.chat('Hello')
    print(response.content)

asyncio.run(test())
"
```

**Solutions**:
```yaml
# Increase timeout
providers:
  ollama:
    timeout: 240  # 4 minutes
  anthropic:
    timeout: 120
```

### Context Lost Between Messages

**Problem**: Agent forgets previous conversation

**Solution**:
```yaml
# Increase conversation history
storage:
  max_conversation_history: 200  # More context

agents:
  code:
    context_window: 8000  # Larger context
```

### File Operations Failing

**Problem**: Code agent can't read/write files

**Diagnostic**:
```python
# Test file permissions
python -c "
import os
test_file = 'test.txt'
with open(test_file, 'w') as f:
    f.write('test')
os.remove(test_file)
print('File ops OK')
"
```

**Solutions**:
```bash
# Check working directory
pwd

# Check permissions
ls -la

# Fix permissions
chmod 755 .

# Configure allowed paths
```yaml
agents:
  code:
    allowed_paths:
      - ~/projects
      - ~/workspace
```

### Browser Agent Playwright Errors

**Problem**: `Playwright not installed`

**Solution**:
```bash
# Install Playwright
pip install playwright

# Install browsers
playwright install chromium

# Or install all browsers
playwright install
```

**Problem**: `Browser launch failed`

**Solutions**:
```bash
# Install system dependencies (Linux)
sudo apt install \
  libnss3 \
  libatk-bridge2.0-0 \
  libdrm2 \
  libgbm1 \
  libasound2

# Run in headless mode
```yaml
agents:
  browser:
    headless: true
```

### Memory Agent ChromaDB Errors

**Problem**: `Failed to initialize ChromaDB`

**Solution**:
```bash
# Reinstall ChromaDB
pip uninstall chromadb
pip install chromadb --no-cache-dir

# Clear ChromaDB data
rm -rf ~/.local/share/ai-assistant/memory

# Reinitialize
python -c "
from src.storage.memory import VectorStore
store = VectorStore()
store.initialize()
print('ChromaDB initialized')
"
```

## Storage Issues

### Database Corruption

**Problem**: `sqlite3.DatabaseError: database disk image is malformed`

**Solution**:
```bash
# 1. Backup current database
cp ~/.local/share/ai-assistant/app.db ~/.local/share/ai-assistant/app.db.corrupt

# 2. Try to recover
sqlite3 ~/.local/share/ai-assistant/app.db ".recover" | sqlite3 recovered.db
mv recovered.db ~/.local/share/ai-assistant/app.db

# 3. If recovery fails, restore from backup
cp ~/.local/share/ai-assistant/backups/app.db.* ~/.local/share/ai-assistant/app.db

# 4. If no backup, reinitialize (loses data)
rm ~/.local/share/ai-assistant/app.db
python -c "from src.storage import DatabaseManager; DatabaseManager().initialize()"
```

### Storage Full

**Problem**: `No space left on device`

**Solution**:
```bash
# Check disk usage
df -h ~/.local/share/ai-assistant

# Check database size
du -sh ~/.local/share/ai-assistant/*

# Clean up old data
python -m src.storage.cleanup --aggressive

# Or configure automatic cleanup
```yaml
storage:
  auto_cleanup: true
  cleanup_old_conversations_days: 30
```

### Backup Failed

**Problem**: Automatic backups not working

**Diagnostic**:
```bash
# Check backup directory
ls -la ~/.local/share/ai-assistant/backups/

# Check permissions
ls -ld ~/.local/share/ai-assistant/backups

# Test manual backup
python -c "
from src.storage.database import DatabaseManager
db = DatabaseManager()
db.backup()
print('Backup successful')
"
```

**Solution**:
```yaml
# Verify backup configuration
storage:
  auto_backup: true
  backup_path: ~/.local/share/ai-assistant/backups
  backup_interval_hours: 24

# Ensure directory exists
```bash
mkdir -p ~/.local/share/ai-assistant/backups
chmod 755 ~/.local/share/ai-assistant/backups
```

## Performance Issues

### Slow Responses (Local Models)

**Problem**: Ollama models are very slow

**Solutions**:

**1. Use smaller models**:
```bash
# Instead of 13B, use 7B
ollama pull mistral  # 7B model

# Configure
```yaml
providers:
  ollama:
    default_model: mistral  # Faster than codellama:13b
```

**2. Enable GPU acceleration**:
```bash
# Check if GPU is available
nvidia-smi

# Ollama automatically uses GPU if available
# Ensure CUDA drivers installed
```

**3. Optimize Ollama settings**:
```bash
# Set environment variables
export OLLAMA_NUM_PARALLEL=4
export OLLAMA_MAX_LOADED_MODELS=2
```

**4. Use cloud providers for complex tasks**:
```yaml
routing:
  mode: auto  # Falls back to cloud for complex requests
```

### Slow Responses (Cloud Providers)

**Problem**: Cloud API calls are slow

**Diagnostic**:
```python
# Test network latency
python -c "
import time
import httpx

start = time.time()
httpx.get('https://api.anthropic.com')
print(f'Latency: {(time.time() - start) * 1000:.0f}ms')
"
```

**Solutions**:

**1. Enable streaming**:
```yaml
streaming:
  enabled: true  # Get responses as they're generated
```

**2. Reduce context size**:
```yaml
storage:
  max_conversation_history: 50  # Less context = faster
```

**3. Use faster models**:
```yaml
agents:
  chat:
    primary_model: claude-3-5-haiku-20241022  # Faster than sonnet
```

### High CPU Usage

**Problem**: CPU at 100%

**Solutions**:
```yaml
# Limit Ollama parallelism
```bash
export OLLAMA_NUM_PARALLEL=2

# Or use cloud providers
```yaml
routing:
  mode: cloud_only
```

### High Memory Usage

**Problem**: High RAM consumption

**Solutions**:
```bash
# 1. Use smaller models
ollama pull mistral  # 7B instead of 13B/34B

# 2. Limit loaded models
export OLLAMA_MAX_LOADED_MODELS=1

# 3. Reduce conversation history
```yaml
storage:
  max_conversation_history: 30

# 4. Clear ChromaDB cache
rm -rf ~/.local/share/ai-assistant/memory/chroma_cache
```

## Network Issues

### Connection Timeouts

**Problem**: `TimeoutError: Request timeout`

**Solutions**:
```yaml
# Increase timeouts
providers:
  anthropic:
    timeout: 120  # 2 minutes
  openai:
    timeout: 120

routing:
  timeout: 180  # Global timeout
```

### Proxy Issues

**Problem**: Can't connect through corporate proxy

**Solution**:
```yaml
# Configure proxy in config
providers:
  anthropic:
    proxy: http://proxy.company.com:8080
  openai:
    proxy: http://proxy.company.com:8080

# Or use environment variables
```bash
export HTTP_PROXY=http://proxy.company.com:8080
export HTTPS_PROXY=http://proxy.company.com:8080
export NO_PROXY=localhost,127.0.0.1
```

### SSL Certificate Errors

**Problem**: `SSLError: certificate verify failed`

**Solutions**:
```bash
# Update certificates (Ubuntu/Debian)
sudo apt install ca-certificates
sudo update-ca-certificates

# Update certificates (macOS)
pip install --upgrade certifi

# Or temporarily disable verification (NOT RECOMMENDED for production)
```yaml
providers:
  anthropic:
    verify_ssl: false
```

## Getting More Help

If your issue isn't covered here:

1. **Check the logs**:
   ```bash
   tail -f ~/.local/share/ai-assistant/logs/app.log
   ```

2. **Enable debug mode**:
   ```bash
   export AI_ASSISTANT_LOG_LEVEL=DEBUG
   python -m src.cli.agent_commands
   ```

3. **Search existing issues**: [GitHub Issues](https://github.com/.../issues)

4. **Ask the community**: [GitHub Discussions](https://github.com/.../discussions)

5. **Open a bug report**: Include:
   - Error message
   - Steps to reproduce
   - Environment (OS, Python version)
   - Configuration (sanitized, no API keys)
   - Logs

---

**Still stuck?** Join our community chat or email support@example.com
