# Frequently Asked Questions (FAQ)

## General Questions

### What is AI Assistant?

AI Assistant is a local-first, multi-provider AI coding assistant that gives you the flexibility to use Ollama (local), Anthropic Claude, and OpenAI GPT with automatic failover and cost management. It features specialized agents for coding, chat, browser automation, and memory management.

### How is it different from other AI assistants?

**Key Differences**:
- **Multi-Provider**: Not locked to one provider - use local or cloud
- **Local-First**: Works offline with Ollama, no cloud dependency
- **Cost Control**: Built-in tracking, budgets, and optimization
- **Automatic Failover**: Seamlessly switches providers on failure
- **Specialized Agents**: Different agents for different tasks
- **Privacy-Focused**: Local data storage, optional cloud usage

### Is it free?

**Yes and No**:
- **Free**: Using Ollama (local models) is completely free
- **Paid**: Using Anthropic or OpenAI requires API keys and costs money
- **Auto Mode**: Tries free local first, only uses paid if local fails

### Is my data private?

**Yes, with local providers**:
- Ollama models run 100% locally - no data leaves your machine
- Conversations stored locally in SQLite
- Memory stored locally in ChromaDB
- API keys stored securely in config files

**With cloud providers**:
- Data sent to Anthropic/OpenAI APIs (follows their privacy policies)
- You can use `local_only` mode for complete privacy
- No data collection by AI Assistant itself

### Can I use it offline?

**Yes**, with Ollama:
```yaml
routing:
  mode: local_only
```

You'll have full functionality with local models, no internet required.

### What operating systems are supported?

- **Linux**: Full support
- **macOS**: Full support
- **Windows**: Full support (with WSL recommended for best experience)

## Installation & Setup

### What are the system requirements?

**Minimum**:
- Python 3.11+
- 4GB RAM
- 500MB storage

**Recommended** (for local models):
- Python 3.12+
- 16GB RAM
- 10GB+ storage
- Multi-core CPU (GPU optional)

### Do I need an API key?

**Not required**, but recommended:
- **Without API keys**: Use Ollama (local, free)
- **With API keys**: Access to Claude and GPT models

### How do I get API keys?

**Anthropic Claude**:
1. Visit https://console.anthropic.com
2. Sign up or log in
3. Navigate to API Keys
4. Create new key
5. Set `export ANTHROPIC_API_KEY="sk-ant-..."`

**OpenAI**:
1. Visit https://platform.openai.com
2. Sign up or log in
3. Navigate to API Keys
4. Create new secret key
5. Set `export OPENAI_API_KEY="sk-..."`

### Why isn't Ollama connecting?

**Common fixes**:
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Verify a model is installed
ollama list

# Pull a model if needed
ollama pull codellama
```

## Usage Questions

### How do I switch between providers?

**Automatic** (recommended):
```yaml
routing:
  mode: auto  # Tries local first, falls back to cloud
```

**Manual**:
```yaml
routing:
  mode: local_only   # Only Ollama
  # or
  mode: cloud_only   # Only Anthropic/OpenAI
```

### Which agent should I use?

| Task | Agent | Command |
|------|-------|---------|
| Code generation, debugging | Code Agent | `/code` |
| General conversation | Chat Agent | `/chat` |
| Web automation, testing | Browser Agent | `/browser` |
| Knowledge management | Memory Agent | `/memory` |

### Can I use only local models?

**Yes**:
```yaml
routing:
  mode: local_only

providers:
  ollama:
    enabled: true
  anthropic:
    enabled: false
  openai:
    enabled: false
```

This gives you:
- ✅ Zero API costs
- ✅ Complete privacy
- ✅ Works offline
- ❌ Quality depends on hardware
- ❌ Limited to available models

### How do I reduce costs?

**10 Cost-Saving Tips**:

1. **Use Auto Mode**: Tries free local first
   ```yaml
   routing:
     mode: auto
   ```

2. **Set Budget Limits**:
   ```yaml
   cost:
     daily_limit: 5.0
   ```

3. **Choose Cheaper Models**:
   - Use `claude-3-5-haiku` instead of `opus`
   - Use `gpt-4o-mini` instead of `gpt-4o`

4. **Optimize Prompts**: Shorter prompts = lower cost

5. **Use Local for Simple Tasks**: Save cloud for complex work

6. **Enable Cost Alerts**:
   ```yaml
   cost:
     alerts:
       enabled: true
   ```

7. **Monitor Usage**: Check `/cost` regularly

8. **Use Caching**: Re-use responses when possible

9. **Batch Similar Requests**: Combine related queries

10. **Review Spending**: Export reports and analyze

### Can multiple users share one instance?

**Currently No** - designed for single user. Multi-user support planned for v1.2.

**Workaround**: Each user runs their own instance with shared config.

## Technical Questions

### Where is data stored?

**Default locations**:
- **Database**: `~/.local/share/ai-assistant/app.db` (SQLite)
- **Conversations**: `~/.local/share/ai-assistant/conversations/` (JSON)
- **Memory**: `~/.local/share/ai-assistant/memory/` (ChromaDB)
- **Backups**: `~/.local/share/ai-assistant/backups/`

**Customizable** in config:
```yaml
storage:
  database_path: /custom/path/app.db
  conversations_path: /custom/path/conversations
  memory_path: /custom/path/memory
```

### Can I use my own models?

**Yes, with Ollama**:
```bash
# Use any Ollama-compatible model
ollama pull your-custom-model

# Configure in config.yaml
providers:
  ollama:
    default_model: your-custom-model
```

**Fine-tuned models**: Supported if compatible with Ollama, Anthropic, or OpenAI APIs.

### How accurate is token counting?

**Very accurate**:
- **Ollama**: Counted from actual responses
- **Anthropic**: Uses official API token counts
- **OpenAI**: Uses `tiktoken` library (same as OpenAI)

Accuracy: ~99% for cost estimation.

### What models are supported?

**Ollama** (local):
- codellama (7B, 13B, 34B)
- llama3.1 (8B, 70B)
- mistral (7B)
- deepseek-coder (6.7B, 33B)
- qwen2.5-coder (7B)
- Any Ollama-compatible model

**Anthropic**:
- claude-opus-4
- claude-3-5-sonnet-20241022
- claude-3-5-haiku-20241022

**OpenAI**:
- gpt-4o
- gpt-4o-mini
- gpt-4-turbo
- gpt-3.5-turbo

### Can I add more providers?

**Yes** - the architecture supports custom providers. See [Developer Guide](DEVELOPER_GUIDE.md) for instructions on adding providers.

**Planned for future versions**:
- Google Gemini
- Cohere
- Azure OpenAI
- Custom API endpoints

### How does failover work?

**Automatic failover process**:

1. Request sent to primary provider (e.g., Ollama)
2. If fails/timeout → circuit breaker triggers
3. Automatically tries next provider (e.g., Anthropic)
4. If all fail → error returned to user
5. Failed provider temporarily disabled (60s)
6. Health check after timeout → re-enable if healthy

**Circuit breaker states**:
- **Closed**: Normal operation
- **Open**: Provider temporarily disabled after failures
- **Half-Open**: Testing provider recovery

See [Architecture](ARCHITECTURE.md) for details.

## Cost & Billing

### How much does it cost?

**Free options**:
- Ollama (local models): $0.00

**Paid options** (per million tokens):

| Provider | Model | Input | Output |
|----------|-------|--------|--------|
| Anthropic | claude-3-5-haiku | $0.80 | $4.00 |
| Anthropic | claude-3-5-sonnet | $3.00 | $15.00 |
| Anthropic | claude-opus-4 | $15.00 | $75.00 |
| OpenAI | gpt-4o-mini | $0.15 | $0.60 |
| OpenAI | gpt-4o | $5.00 | $15.00 |

**Example costs** (500 input + 500 output tokens):
- Ollama: $0.00
- claude-3-5-haiku: $0.0024
- gpt-4o-mini: $0.0004
- gpt-4o: $0.0100

### How do I track spending?

```bash
# Check current spending
> /cost

# View detailed report
> /cost report

# Export to CSV
> /cost export spending_july.csv
```

Or check dashboard:
```python
from src.tracking import CostTracker

tracker = CostTracker()
print(tracker.get_daily_summary())
```

### Can I set spending limits?

**Yes**:
```yaml
cost:
  daily_limit: 10.0      # Stop at $10/day
  monthly_limit: 200.0   # Stop at $200/month
  per_request_max: 1.0   # Stop if single request > $1
```

Requests blocked when limit reached.

### Are there any hidden costs?

**No hidden costs**:
- ✅ Ollama is free
- ✅ Only pay for API calls to Anthropic/OpenAI
- ✅ No subscription fees
- ✅ No data egress charges
- ✅ Transparent cost tracking

**You only pay**:
- Your cloud provider API usage
- Your own infrastructure (if self-hosted)

## Troubleshooting

### It's not working. What should I check?

**Diagnostic checklist**:

```bash
# 1. Check Python version
python --version  # Should be 3.11+

# 2. Check dependencies
pip list | grep -E "anthropic|openai|chromadb"

# 3. Check Ollama
curl http://localhost:11434/api/tags

# 4. Check config
python -m src.config.validator config/user.yaml

# 5. Check providers
python -c "from src.providers import ProviderRouter; print('OK')"

# 6. Run test
python examples/test_providers.py
```

### Why is it slow?

**Possible causes**:

1. **Local models on weak hardware**: Upgrade CPU/RAM or use cloud
2. **Network latency**: Check internet connection
3. **Rate limiting**: Wait a moment and retry
4. **Large context**: Reduce conversation history

**Speed comparison**:
- Ollama (7B model, 8-core CPU): 20-50 tokens/sec
- Cloud providers: 50-100 tokens/sec

### Why am I getting rate limited?

**Rate limits by provider**:
- **Anthropic**: 50 requests/min (varies by tier)
- **OpenAI**: 60 requests/min (varies by tier)
- **Ollama**: No rate limits (local)

**Solutions**:
1. Slow down requests
2. Upgrade API tier
3. Use auto mode with local fallback
4. Configure retry delays

### Can I use it behind a corporate proxy?

**Yes**:
```yaml
providers:
  anthropic:
    proxy: http://proxy.company.com:8080
  
  openai:
    proxy: http://proxy.company.com:8080
```

Or set environment variables:
```bash
export HTTP_PROXY=http://proxy.company.com:8080
export HTTPS_PROXY=http://proxy.company.com:8080
```

## Advanced Usage

### Can I use it programmatically?

**Yes**, full Python API:

```python
from src.providers import ProviderRouter
from src.agents import CodeAgent

# Create router
router = ProviderRouter.from_config()

# Create agent
agent = CodeAgent(router)

# Use it
response = await agent.chat("Generate a Python function")
print(response.content)
```

See [API Reference](API_REFERENCE.md) for details.

### Can I customize agent behavior?

**Yes**:
```yaml
agents:
  code:
    primary_model: codellama
    tools_enabled: true
    system_prompt: "You are an expert Python developer..."
  
  chat:
    personality:
      tone: professional
      verbosity: concise
```

Or programmatically:
```python
agent = ChatAgent(
    router,
    personality={"tone": "casual", "verbosity": "detailed"}
)
```

### Can I export/import conversations?

**Export**:
```bash
# Export to JSON
> /export conversation.json

# Export to Markdown
> /export conversation.md --format markdown

# Export all
python -m src.storage.export --all --output exports/
```

**Import**:
```bash
python -m src.storage.import_manager conversation.json
```

### How do I backup my data?

**Automatic** (recommended):
```yaml
storage:
  auto_backup: true
  backup_interval_hours: 24
  backup_retention_days: 30
```

**Manual**:
```bash
# Backup everything
cp -r ~/.local/share/ai-assistant ~/backups/ai-assistant-$(date +%Y%m%d)

# Or use built-in backup
python -m src.storage.cleanup --backup
```

## Security & Privacy

### Is it safe to use?

**Yes, with proper setup**:
- ✅ API keys stored securely
- ✅ No telemetry or data collection
- ✅ Local data storage
- ✅ Open source (auditable)

**Best practices**:
- Use environment variables for API keys
- Restrict config file permissions: `chmod 600 config.yaml`
- Don't commit API keys to git
- Use local-only mode for sensitive work
- Regular backups

### Where are API keys stored?

**Recommended**: Environment variables
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

**Alternative**: Config file with restricted permissions
```yaml
# ~/.config/ai-assistant/config.yaml (chmod 600)
providers:
  anthropic:
    api_key: "sk-ant-..."
```

**Never**: In version control or public locations.

### Can I use it for commercial projects?

**Yes** - MIT License allows commercial use. See [LICENSE](../LICENSE).

### Is conversation data encrypted?

**Not by default**, but you can:
1. Use encrypted filesystem
2. Encrypt backups
3. Use disk encryption (LUKS, FileVault, BitLocker)

Enterprise-grade encryption planned for v1.2.

## Getting Help

### Where can I find more documentation?

- **[User Guide](USER_GUIDE.md)**: Complete usage guide
- **[Installation Guide](INSTALLATION.md)**: Setup instructions
- **[Configuration Reference](CONFIGURATION.md)**: All settings
- **[API Reference](API_REFERENCE.md)**: Programmatic usage
- **[Troubleshooting](TROUBLESHOOTING.md)**: Common issues
- **[Developer Guide](DEVELOPER_GUIDE.md)**: Contributing
- **[Architecture](ARCHITECTURE.md)**: System design

### How do I report a bug?

1. Check [Troubleshooting Guide](TROUBLESHOOTING.md)
2. Search [existing issues](https://github.com/.../issues)
3. Open new issue with:
   - Description of problem
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment (OS, Python version)
   - Logs (if applicable)

### How do I request a feature?

1. Check [roadmap](../README.md#roadmap)
2. Search [existing feature requests](https://github.com/.../issues?q=is%3Aissue+label%3Aenhancement)
3. Open new issue with:
   - Description of feature
   - Use case
   - Why it would be useful
   - Proposed implementation (optional)

### Where can I get support?

- **Documentation**: Start here
- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: Questions and discussions
- **Community**: Join our chat (link in README)
- **Email**: support@example.com

---

**Still have questions?** Open a [GitHub Discussion](https://github.com/.../discussions) or join our community chat!
