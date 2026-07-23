# Configuration Reference

Complete reference for all configuration options in AI Assistant.

## Table of Contents

- [Configuration Files](#configuration-files)
- [Provider Configuration](#provider-configuration)
- [Routing Configuration](#routing-configuration)
- [Agent Configuration](#agent-configuration)
- [Storage Configuration](#storage-configuration)
- [Cost Configuration](#cost-configuration)
- [Failover Configuration](#failover-configuration)
- [Environment Variables](#environment-variables)

## Configuration Files

### Precedence Order

Configuration is loaded in this order (highest to lowest priority):

1. **Environment Variables**: `AI_ASSISTANT_*`
2. **User Config**: `~/.config/ai-assistant/config.yaml`
3. **Project Config**: `./config/user.yaml`
4. **Default Config**: `./config/default.yaml`

### File Locations

| Config Type | Location | Purpose | Version Control |
|-------------|----------|---------|-----------------|
| Default | `config/default.yaml` | System defaults | ✅ Committed |
| User | `~/.config/ai-assistant/config.yaml` | User preferences | ❌ Local only |
| Project | `./config/user.yaml` | Project-specific | ❌ Gitignored |
| Examples | `config/examples/` | Example configs | ✅ Committed |

## Provider Configuration

### Ollama Provider

```yaml
providers:
  ollama:
    # Enable/disable provider
    enabled: true
    
    # Ollama API endpoint
    endpoint: http://localhost:11434
    
    # Default model to use
    default_model: codellama
    
    # Request timeout in seconds
    timeout: 120
    
    # Maximum tokens per request
    max_tokens: 4096
    
    # Health check interval in seconds
    health_check_interval: 30
    
    # Available models (auto-detected, or specify manually)
    models:
      - name: codellama
        size: 13b
        context_length: 4096
      - name: mistral
        size: 7b
        context_length: 8192
      - name: llama3.1
        size: 8b
        context_length: 8192
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `enabled` | boolean | `true` | Enable Ollama provider |
| `endpoint` | string | `http://localhost:11434` | Ollama API URL |
| `default_model` | string | `codellama` | Default model name |
| `timeout` | integer | `120` | Request timeout (seconds) |
| `max_tokens` | integer | `4096` | Max tokens per request |
| `health_check_interval` | integer | `30` | Health check frequency |

### Anthropic Provider

```yaml
providers:
  anthropic:
    # Enable/disable provider
    enabled: true
    
    # API key (use environment variable recommended)
    api_key: ${ANTHROPIC_API_KEY}
    
    # Default model
    default_model: claude-3-5-sonnet-20241022
    
    # Maximum tokens per request
    max_tokens: 8192
    
    # Request timeout in seconds
    timeout: 60
    
    # Available models with pricing
    models:
      - name: claude-opus-4
        max_tokens: 200000
        cost_per_million_input: 15.0
        cost_per_million_output: 75.0
      
      - name: claude-3-5-sonnet-20241022
        max_tokens: 200000
        cost_per_million_input: 3.0
        cost_per_million_output: 15.0
      
      - name: claude-3-5-haiku-20241022
        max_tokens: 200000
        cost_per_million_input: 0.8
        cost_per_million_output: 4.0
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable Anthropic provider |
| `api_key` | string | - | API key (required) |
| `default_model` | string | `claude-3-5-sonnet-20241022` | Default model |
| `max_tokens` | integer | `8192` | Max tokens per request |
| `timeout` | integer | `60` | Request timeout (seconds) |

### OpenAI Provider

```yaml
providers:
  openai:
    # Enable/disable provider
    enabled: true
    
    # API key (use environment variable recommended)
    api_key: ${OPENAI_API_KEY}
    
    # Base URL (optional, for proxies or Azure)
    base_url: https://api.openai.com/v1
    
    # Default model
    default_model: gpt-4o-mini
    
    # Maximum tokens per request
    max_tokens: 4096
    
    # Request timeout in seconds
    timeout: 60
    
    # Available models with pricing
    models:
      - name: gpt-4o
        max_tokens: 128000
        cost_per_million_input: 5.0
        cost_per_million_output: 15.0
      
      - name: gpt-4o-mini
        max_tokens: 128000
        cost_per_million_input: 0.15
        cost_per_million_output: 0.60
      
      - name: gpt-4-turbo
        max_tokens: 128000
        cost_per_million_input: 10.0
        cost_per_million_output: 30.0
      
      - name: gpt-3.5-turbo
        max_tokens: 16385
        cost_per_million_input: 0.50
        cost_per_million_output: 1.50
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable OpenAI provider |
| `api_key` | string | - | API key (required) |
| `base_url` | string | `https://api.openai.com/v1` | API base URL |
| `default_model` | string | `gpt-4o-mini` | Default model |
| `max_tokens` | integer | `4096` | Max tokens per request |
| `timeout` | integer | `60` | Request timeout (seconds) |

## Routing Configuration

```yaml
routing:
  # Routing mode: auto, local_only, cloud_only
  mode: auto
  
  # Fallback chain (order matters)
  fallback_chain:
    - ollama
    - anthropic
    - openai
  
  # Maximum retry attempts per provider
  max_retries: 3
  
  # Global timeout for requests (seconds)
  timeout: 60
  
  # Circuit breaker configuration
  circuit_breaker:
    # Failures before opening circuit
    failure_threshold: 3
    
    # How long circuit stays open (seconds)
    timeout: 60
    
    # Timeout for half-open state (seconds)
    half_open_timeout: 30
  
  # Retry configuration
  retry:
    # Base delay for exponential backoff (seconds)
    base_delay: 1.0
    
    # Maximum delay between retries (seconds)
    max_delay: 60.0
    
    # Exponential backoff multiplier
    multiplier: 2.0
```

**Modes**:

| Mode | Description | Use Case |
|------|-------------|----------|
| `auto` | Try local first, fallback to cloud | Development, cost optimization |
| `local_only` | Only use Ollama | Privacy, offline, zero cost |
| `cloud_only` | Only use cloud providers | Production, highest quality |

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `mode` | string | `auto` | Routing mode |
| `fallback_chain` | array | `[ollama, anthropic, openai]` | Provider fallback order |
| `max_retries` | integer | `3` | Max retry attempts |
| `timeout` | integer | `60` | Global timeout (seconds) |

## Agent Configuration

```yaml
agents:
  # Default agent to use
  default: code
  
  # Enable automatic agent switching
  auto_switch: true
  
  # Code Agent configuration
  code:
    # Primary model to use
    primary_model: codellama
    
    # Fallback model if primary fails
    fallback_model: claude-3-5-sonnet-20241022
    
    # Enable code tools
    tools_enabled: true
    
    # File operation limits
    max_file_size_mb: 10
    max_files_per_request: 20
    
    # Git integration
    git_enabled: true
    auto_commit: false
  
  # Chat Agent configuration
  chat:
    # Primary model
    primary_model: mistral
    
    # Fallback model
    fallback_model: claude-3-5-haiku-20241022
    
    # Default mode: standard, hermes, assistant, teacher
    default_mode: standard
    
    # Personality settings
    personality:
      tone: friendly        # professional, friendly, casual
      verbosity: medium     # concise, medium, detailed
      formality: balanced   # formal, balanced, casual
  
  # Browser Agent configuration
  browser:
    # Primary model
    primary_model: mistral
    
    # Browser automation settings
    headless: true
    timeout: 30000  # milliseconds
    screenshot_quality: 80  # 0-100
    
    # Playwright browser type
    browser_type: chromium  # chromium, firefox, webkit
  
  # Memory Agent configuration
  memory:
    # Embedding model for ChromaDB
    embedding_model: all-MiniLM-L6-v2
    
    # Number of memories to retrieve
    retrieval_k: 5
    
    # Automatic summarization
    auto_summarize: true
    
    # Memory retention (days)
    retention_days: 365
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `default` | string | `code` | Default agent |
| `auto_switch` | boolean | `true` | Enable auto agent switching |

## Storage Configuration

```yaml
storage:
  # Database file path
  database_path: ~/.local/share/ai-assistant/app.db
  
  # Conversations directory
  conversations_path: ~/.local/share/ai-assistant/conversations
  
  # Memory/vector store directory
  memory_path: ~/.local/share/ai-assistant/memory
  
  # Maximum conversation history to keep
  max_conversation_history: 100
  
  # Automatic backup configuration
  auto_backup: true
  backup_interval_hours: 24
  backup_retention_days: 30
  backup_path: ~/.local/share/ai-assistant/backups
  
  # Cleanup configuration
  auto_cleanup: true
  cleanup_interval_hours: 168  # 1 week
  cleanup_old_conversations_days: 90
  
  # Export settings
  export_format: json  # json, markdown, txt
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `database_path` | string | `~/.local/share/ai-assistant/app.db` | SQLite database location |
| `conversations_path` | string | `~/.local/share/ai-assistant/conversations` | Conversation storage |
| `memory_path` | string | `~/.local/share/ai-assistant/memory` | ChromaDB storage |
| `max_conversation_history` | integer | `100` | Max messages to keep |
| `auto_backup` | boolean | `true` | Enable automatic backups |
| `backup_interval_hours` | integer | `24` | Backup frequency |

## Cost Configuration

```yaml
cost:
  # Enable cost tracking
  enabled: true
  
  # Budget limits (USD)
  daily_limit: 10.0
  monthly_limit: 200.0
  per_request_max: 1.0
  
  # Warning threshold (percentage of limit)
  warning_threshold: 0.8  # 80%
  
  # Alert configuration
  alerts:
    enabled: true
    email: your@email.com  # Optional
    webhook_url: null      # Optional
    
    # Alert thresholds (percentage of limit)
    thresholds:
      - 0.5   # 50%
      - 0.8   # 80%
      - 0.95  # 95%
  
  # Cost optimization
  optimization:
    enabled: true
    auto_suggest_cheaper_models: true
    prefer_local_for_simple_tasks: true
```

**Settings**:

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `enabled` | boolean | `true` | Enable cost tracking |
| `daily_limit` | float | `10.0` | Daily budget (USD) |
| `monthly_limit` | float | `200.0` | Monthly budget (USD) |
| `per_request_max` | float | `1.0` | Max cost per request (USD) |
| `warning_threshold` | float | `0.8` | Warning at 80% of limit |

## Failover Configuration

Complete failover system configuration:

```yaml
failover:
  # Enable failover system
  enabled: true
  
  # Circuit breaker settings
  circuit_breaker:
    failure_threshold: 3
    success_threshold: 2
    timeout_seconds: 60
    half_open_timeout: 30
    failure_rate_threshold: 0.5
    min_requests_for_circuit: 5
  
  # Health monitoring
  health_monitor:
    enabled: true
    check_interval_seconds: 30
    timeout_seconds: 10
    failure_threshold: 3
    recovery_threshold: 2
  
  # Quota management
  quota_manager:
    enabled: true
    check_before_request: true
    daily_limits:
      anthropic: 100.0
      openai: 50.0
    rate_limits:
      anthropic:
        requests_per_minute: 50
        tokens_per_minute: 100000
      openai:
        requests_per_minute: 60
        tokens_per_minute: 150000
  
  # Retry handler
  retry:
    max_attempts: 3
    base_delay_seconds: 1.0
    max_delay_seconds: 60.0
    exponential_base: 2.0
    jitter: true
    
    # Which errors to retry
    retryable_errors:
      - network_error
      - timeout
      - rate_limit
      - service_unavailable
  
  # Analytics
  analytics:
    enabled: true
    track_latency: true
    track_token_usage: true
    track_costs: true
    aggregate_interval_minutes: 5
  
  # Notifications
  notifications:
    enabled: true
    channels:
      - console
      # - email
      # - webhook
    events:
      - circuit_opened
      - circuit_closed
      - provider_unhealthy
      - quota_exceeded
      - cost_threshold_reached
```

## Environment Variables

All configuration can be overridden with environment variables.

### Format

```
AI_ASSISTANT_<SECTION>_<SUBSECTION>_<KEY>
```

### Provider API Keys

```bash
# Anthropic
export ANTHROPIC_API_KEY="sk-ant-..."

# OpenAI
export OPENAI_API_KEY="sk-..."
```

### Provider Configuration

```bash
# Ollama
export AI_ASSISTANT_PROVIDERS_OLLAMA_ENABLED=true
export AI_ASSISTANT_PROVIDERS_OLLAMA_ENDPOINT="http://localhost:11434"
export AI_ASSISTANT_PROVIDERS_OLLAMA_DEFAULT_MODEL="codellama"

# Anthropic
export AI_ASSISTANT_PROVIDERS_ANTHROPIC_ENABLED=true
export AI_ASSISTANT_PROVIDERS_ANTHROPIC_DEFAULT_MODEL="claude-3-5-sonnet-20241022"

# OpenAI
export AI_ASSISTANT_PROVIDERS_OPENAI_ENABLED=true
export AI_ASSISTANT_PROVIDERS_OPENAI_DEFAULT_MODEL="gpt-4o-mini"
```

### Routing Configuration

```bash
export AI_ASSISTANT_ROUTING_MODE="auto"
export AI_ASSISTANT_ROUTING_MAX_RETRIES=3
export AI_ASSISTANT_ROUTING_TIMEOUT=60
```

### Cost Configuration

```bash
export AI_ASSISTANT_COST_ENABLED=true
export AI_ASSISTANT_COST_DAILY_LIMIT=10.0
export AI_ASSISTANT_COST_MONTHLY_LIMIT=200.0
export AI_ASSISTANT_COST_WARNING_THRESHOLD=0.8
```

### Storage Configuration

```bash
export AI_ASSISTANT_STORAGE_DATABASE_PATH="~/.local/share/ai-assistant/app.db"
export AI_ASSISTANT_STORAGE_CONVERSATIONS_PATH="~/.local/share/ai-assistant/conversations"
export AI_ASSISTANT_STORAGE_MEMORY_PATH="~/.local/share/ai-assistant/memory"
```

## Example Configurations

### Development Configuration

```yaml
# config/user.yaml
routing:
  mode: auto
  fallback_chain:
    - ollama

cost:
  daily_limit: 5.0
  
agents:
  default: code
  auto_switch: true

storage:
  auto_backup: false
```

### Production Configuration

```yaml
# config/user.yaml
routing:
  mode: cloud_only
  fallback_chain:
    - anthropic
    - openai

cost:
  daily_limit: 50.0
  alerts:
    enabled: true
    email: team@example.com

storage:
  auto_backup: true
  backup_interval_hours: 6

failover:
  circuit_breaker:
    failure_threshold: 5
    timeout_seconds: 120
```

### Privacy-First Configuration

```yaml
# config/user.yaml
routing:
  mode: local_only

providers:
  ollama:
    enabled: true
  anthropic:
    enabled: false
  openai:
    enabled: false

storage:
  auto_backup: true
  backup_path: /encrypted/backups
```

## Configuration Validation

Validate your configuration:

```bash
python -m src.config.validator config/user.yaml
```

## Next Steps

- [User Guide](USER_GUIDE.md) - Learn how to use the features
- [Installation Guide](INSTALLATION.md) - Setup instructions
- [API Reference](API_REFERENCE.md) - Programmatic usage

---

For questions about configuration, see [FAQ](FAQ.md) or open an issue.
