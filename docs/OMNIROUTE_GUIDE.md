# Omniroute Integration Guide

> Comprehensive guide to using Omniroute with AI Assistant

## Table of Contents
- [What is Omniroute?](#what-is-omniroute)
- [Omniroute vs OpenRouter](#omniroute-vs-openrouter)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Using Both Providers](#using-both-providers)
- [Model Selection](#model-selection)
- [Cost Optimization](#cost-optimization)
- [Troubleshooting](#troubleshooting)

---

## What is Omniroute?

**Omniroute** (https://omniroute.online/) is a unified API gateway that provides access to multiple AI models through a single API key. Similar to OpenRouter, it aggregates various AI providers into one convenient interface.

### Supported Models
- **Anthropic Claude** (Opus, Sonnet, Haiku)
- **OpenAI GPT** (GPT-4, GPT-4 Turbo, GPT-3.5)
- **Nvidia** models
- **Qwen** (Qwen 2.5 Coder, Qwen 2.5 Instruct)
- **Meta Llama** models
- And many more...

### Key Benefits
- ✅ **Single API Key** - Access 40+ models with one credential
- ✅ **Automatic Routing** - Best provider selected automatically
- ✅ **Cost Competitive** - Competitive pricing across providers
- ✅ **High Availability** - Built-in redundancy and failover
- ✅ **Unified Interface** - OpenAI-compatible API format

---

## Omniroute vs OpenRouter

Both Omniroute and OpenRouter are supported by AI Assistant. Here's how they compare:

| Feature | Omniroute | OpenRouter |
|---------|-----------|------------|
| **Models Available** | 40+ | 40+ |
| **API Format** | OpenAI-compatible | OpenAI-compatible |
| **Pricing** | Competitive | Competitive |
| **Speed** | Fast | Fast |
| **Reliability** | High | High |
| **Our Recommendation** | ✓ Primary choice | ✓ Excellent fallback |

### When to Use Both

You can configure **both** Omniroute and OpenRouter for maximum reliability:

```yaml
# Omniroute as primary (priority: 2)
omniroute:
  enabled: true
  priority: 2

# OpenRouter as fallback (priority: 3)  
openrouter:
  enabled: true
  priority: 3
```

**Failover Behavior:**
1. Try Omniroute first (higher priority)
2. If Omniroute fails → try OpenRouter
3. If both fail → try direct APIs (Anthropic, OpenAI)
4. If all cloud fails → try local Ollama

---

## Getting Started

### Step 1: Get API Key

1. Visit https://omniroute.online/
2. Sign up for an account
3. Navigate to API Keys section
4. Generate a new API key
5. Copy and save it securely

### Step 2: Configure AI Assistant

#### Option A: Using Setup Wizard (Recommended)

```bash
ai-assistant setup
```

The wizard will prompt you:
```
Do you have an Omniroute API key? (y/n) y
Omniroute API key: [enter your key]
✓ Omniroute configured
```

#### Option B: Manual Configuration

1. **Environment Variable**:
   ```bash
   export OMNIROUTE_API_KEY="your-api-key-here"
   ```

2. **Or edit `.env` file**:
   ```bash
   # .env
   OMNIROUTE_API_KEY=your-api-key-here
   ```

3. **Or edit config directly** (`~/.config/ai-assistant/config.yaml`):
   ```yaml
   providers:
     omniroute:
       enabled: true
       api_key: your-api-key-here
       default_model: anthropic/claude-3.5-sonnet
   ```

### Step 3: Test Connection

```bash
ai-assistant models list --provider omniroute
```

You should see a list of available models.

---

## Configuration

### Basic Configuration

Minimal setup in `config/default.yaml`:

```yaml
omniroute:
  enabled: true
  api_key: ${OMNIROUTE_API_KEY}
  default_model: anthropic/claude-3.5-sonnet
  max_tokens: 4096
  timeout: 120
```

### Advanced Configuration

Full configuration with all options:

```yaml
omniroute:
  enabled: true
  api_key: ${OMNIROUTE_API_KEY}
  
  # Default model for requests without explicit model
  default_model: anthropic/claude-3.5-sonnet
  
  # Site identification (for Omniroute analytics)
  site_url: https://github.com/your-repo
  site_name: My AI Assistant
  
  # Request settings
  max_tokens: 4096
  timeout: 120
  max_failures: 3
  
  # Priority in failover chain (lower = higher priority)
  # 1 = Ollama (local), 2 = Omniroute, 3 = OpenRouter, 4 = Direct APIs
  priority: 2
  
  # Quota limits
  quota:
    requests_per_day: 2000
    tokens_per_day: 2000000
  
  # Model preferences by task type
  models:
    code_generation:
      - anthropic/claude-opus-4          # Best quality
      - qwen/qwen-2.5-coder-32b          # Fast & cheap
      - anthropic/claude-3.5-sonnet      # Balanced
    
    chat:
      - openai/gpt-4-turbo
      - anthropic/claude-3.5-sonnet
    
    code_review:
      - anthropic/claude-3.5-sonnet
      - openai/gpt-4-turbo
    
    simple_tasks:
      - qwen/qwen-2.5-7b-instruct        # Cheapest
      - openai/gpt-3.5-turbo
  
  # Automatic model selection
  auto_select: true
  
  # Cost optimization
  prefer_cheaper: true
  max_cost_per_request: 0.10  # USD
```

### Configuration Locations

AI Assistant looks for configuration in this order:

1. **Project-specific**: `./config/local.yaml` (highest priority)
2. **User config**: `~/.config/ai-assistant/config.yaml`
3. **Default**: `config/default.yaml` (lowest priority)

---

## Using Both Providers

### Recommended Setup: Dual Gateway

Configure both Omniroute and OpenRouter for maximum reliability:

```yaml
# config/default.yaml

omniroute:
  enabled: true
  api_key: ${OMNIROUTE_API_KEY}
  default_model: anthropic/claude-3.5-sonnet
  priority: 2  # Try first

openrouter:
  enabled: true
  api_key: ${OPENROUTER_API_KEY}
  default_model: anthropic/claude-3.5-sonnet
  priority: 3  # Try second (fallback)

anthropic:
  enabled: true
  api_key: ${ANTHROPIC_API_KEY}
  priority: 4  # Try third

ollama:
  enabled: true
  endpoint: http://localhost:11434
  priority: 1  # Try first (if local mode)
```

### Failover Chain Example

**With auto mode:**
```
Request → Ollama (local) → Omniroute → OpenRouter → Anthropic → OpenAI
          └─ Free         └─ Gateway  └─ Gateway  └─ Direct   └─ Direct
```

**With cloud_only mode:**
```
Request → Omniroute → OpenRouter → Anthropic → OpenAI
          └─ Gateway  └─ Gateway  └─ Direct   └─ Direct
```

### Why Use Both?

1. **Maximum Uptime**: If one gateway is down, the other takes over
2. **Cost Optimization**: Can compare pricing in real-time
3. **Model Availability**: Different gateways may have different model access
4. **Load Balancing**: Distribute requests across providers

---

## Model Selection

### Available Models

List all models available through Omniroute:

```bash
ai-assistant models list --provider omniroute
```

### Task-Based Model Selection

AI Assistant automatically selects models based on task type:

| Task Type | Recommended Models | Priority |
|-----------|-------------------|----------|
| **Code Generation** | claude-opus-4, qwen-2.5-coder-32b | Quality > Cost |
| **Code Review** | claude-3.5-sonnet, gpt-4-turbo | Quality = Speed |
| **Chat** | gpt-4-turbo, claude-3.5-sonnet | Balanced |
| **Simple Tasks** | qwen-2.5-7b-instruct, gpt-3.5-turbo | Cost > Quality |

### Manual Model Selection

Override automatic selection:

```bash
# Use specific model
ai-assistant chat "Write hello world" --model anthropic/claude-opus-4 --provider omniroute

# List models and their pricing
ai-assistant models pricing --provider omniroute
```

### Model Naming Convention

Omniroute uses the format: `provider/model-name`

Examples:
- `anthropic/claude-3.5-sonnet`
- `anthropic/claude-opus-4`
- `openai/gpt-4-turbo`
- `qwen/qwen-2.5-coder-32b`
- `nvidia/llama-3.1-nemotron-70b`

---

## Cost Optimization

### Setting Budget Limits

```yaml
cost:
  enabled: true
  
  # Daily and monthly limits (USD)
  daily_limit: 10.0
  monthly_limit: 100.0
  
  # Warn at 80% of limit
  warning_threshold: 0.8
  
  # Per-provider limits
  per_provider_limits:
    omniroute: 5.0
    openrouter: 3.0
    anthropic: 2.0
```

### Cost Tracking

View current spending:

```bash
# Show cost breakdown
ai-assistant cost show

# Cost by provider
ai-assistant cost breakdown --group-by provider

# Cost by model
ai-assistant cost breakdown --group-by model
```

### Cost Optimization Strategies

1. **Prefer Cheaper Models**:
   ```yaml
   omniroute:
     prefer_cheaper: true
     max_cost_per_request: 0.05
   ```

2. **Use Task-Appropriate Models**:
   - Simple tasks → qwen-2.5-7b-instruct ($0.20/M tokens)
   - Complex tasks → claude-opus-4 ($15/M tokens)

3. **Local First Mode**:
   ```yaml
   failover:
     mode: auto  # Try local Ollama first
   ```

4. **Set Per-Request Limits**:
   ```yaml
   omniroute:
     max_cost_per_request: 0.10
   ```

### Pricing Comparison

Check prices before making requests:

```bash
# Compare pricing across providers
ai-assistant models pricing --compare omniroute,openrouter,anthropic

# Find cheapest model for task
ai-assistant models recommend --task code_generation --optimize-for cost
```

---

## Troubleshooting

### Common Issues

#### 1. Authentication Errors

**Problem**: `401 Unauthorized` error

**Solutions**:
```bash
# Check if API key is set
echo $OMNIROUTE_API_KEY

# Verify key in config
ai-assistant config show | grep omniroute

# Test API key
ai-assistant models list --provider omniroute
```

#### 2. Model Not Found

**Problem**: `404 Model not found`

**Solutions**:
```bash
# List available models
ai-assistant models list --provider omniroute

# Check model name format
# Correct: anthropic/claude-3.5-sonnet
# Wrong: claude-3.5-sonnet

# Update default model in config
ai-assistant config set omniroute.default_model "anthropic/claude-3.5-sonnet"
```

#### 3. Rate Limiting

**Problem**: `429 Too Many Requests`

**Solutions**:
```yaml
# Adjust retry settings
failover:
  max_retries: 3
  circuit_breaker_threshold: 3
  
# Lower quota limits
omniroute:
  quota:
    requests_per_day: 1000
```

#### 4. Timeout Errors

**Problem**: Requests timing out

**Solutions**:
```yaml
omniroute:
  timeout: 180  # Increase timeout to 3 minutes
  
failover:
  timeout_threshold: 60  # Switch to faster provider after 60s
```

#### 5. Circuit Breaker Open

**Problem**: `Circuit breaker open, skipping omniroute`

**Solutions**:
```bash
# Check provider health
ai-assistant providers health

# Reset circuit breaker
ai-assistant providers reset omniroute

# Wait for automatic recovery (60 seconds by default)
```

### Debug Mode

Enable verbose logging:

```bash
# Set debug mode
export DEBUG=true

# Run with verbose output
ai-assistant chat "test" --verbose

# Check logs
tail -f ~/.local/share/ai-assistant/logs/assistant.log
```

### Health Check

Test Omniroute connectivity:

```bash
# Check all providers
ai-assistant providers health

# Check specific provider
ai-assistant providers test omniroute

# View provider stats
ai-assistant providers stats
```

---

## Advanced Topics

### Custom Headers

Omniroute supports custom headers for tracking:

```python
# In custom code
from src.providers.omniroute import OmnirouteProvider

provider = OmnirouteProvider({
    "api_key": "your-key",
    "site_url": "https://myapp.com",
    "site_name": "My Application"
})
```

### Streaming Responses

Enable streaming for real-time output:

```bash
ai-assistant chat "Write a story" --stream --provider omniroute
```

In config:
```yaml
user:
  streaming: true
```

### Caching

Model information is cached for 1 hour to reduce API calls:

```python
# Force refresh model list
await provider.get_available_models(force_refresh=True)
```

---

## Migration Guide

### From OpenRouter to Omniroute

1. **Get Omniroute API key** from https://omniroute.online/

2. **Update environment**:
   ```bash
   export OMNIROUTE_API_KEY="your-omniroute-key"
   ```

3. **Update config**:
   ```yaml
   # Change from
   openrouter:
     enabled: true
   
   # To
   omniroute:
     enabled: true
   ```

4. **Test**: 
   ```bash
   ai-assistant models list --provider omniroute
   ```

### Using Both (Recommended)

Keep both configured for maximum reliability:

```yaml
omniroute:
  enabled: true
  priority: 2  # Try first

openrouter:
  enabled: true
  priority: 3  # Fallback
```

---

## Best Practices

### 1. Use Task-Appropriate Models
- Code generation → Claude Opus or Qwen Coder
- Simple chat → GPT-3.5 or Qwen 7B
- Code review → Claude Sonnet or GPT-4

### 2. Set Budget Limits
```yaml
cost:
  daily_limit: 10.0
  warning_threshold: 0.8
```

### 3. Enable Auto-Selection
```yaml
omniroute:
  auto_select: true
  prefer_cheaper: true
```

### 4. Monitor Usage
```bash
ai-assistant cost show --daily
ai-assistant providers stats
```

### 5. Configure Failover
```yaml
failover:
  mode: auto
  max_retries: 2
```

### 6. Use Both Gateways
Configure Omniroute + OpenRouter for redundancy

---

## Support

### Getting Help

- **Documentation**: `docs/` directory
- **Issues**: Report bugs via GitHub issues
- **Community**: Join our Discord/Slack
- **Omniroute Support**: https://omniroute.online/support

### Useful Commands

```bash
# View all config
ai-assistant config show

# Test provider
ai-assistant providers test omniroute

# Check costs
ai-assistant cost show

# View stats
ai-assistant providers stats

# List models
ai-assistant models list --provider omniroute
```

---

## Summary

Omniroute provides reliable, cost-effective access to 40+ AI models through a single API. When combined with OpenRouter as a fallback, you get maximum uptime and flexibility.

**Quick Setup:**
1. Get API key: https://omniroute.online/
2. `export OMNIROUTE_API_KEY="your-key"`
3. `ai-assistant setup`
4. Start coding!

**Need help?** Check the [troubleshooting section](#troubleshooting) or open an issue.

---

*Last updated: July 2026*
