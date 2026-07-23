# Configuration System - Task #3

## Overview

Enhanced configuration management system with mode switching, multi-key management, and runtime updates.

## Features

### 1. Operating Modes

Five operating modes for different use cases:

- **AUTO**: Smart routing with cost optimization (local→cloud)
- **LOCAL_ONLY**: Only use Ollama (offline mode)
- **CLOUD_ONLY**: Only use cloud APIs (Anthropic, OpenAI)
- **HYBRID_BALANCED**: Balance between local and cloud
- **HYBRID_COST_OPTIMIZED**: Minimize costs, prefer local

### 2. Multi-Key Management

- Support multiple API keys per provider
- Automatic key rotation strategies:
  - Round-robin
  - Least-used
  - Random
- Per-key quota tracking
- Automatic failover when quota exceeded

### 3. Runtime Configuration

- Switch modes without restart: `/mode auto`, `/mode local`, `/mode cloud`
- Update settings on-the-fly
- Enable/disable providers dynamically
- Set quotas and limits in real-time

### 4. Configuration Validation

- YAML syntax validation
- API key format checking
- Provider connectivity testing
- Comprehensive error reporting

### 5. CLI Commands

```bash
# Show configuration
config show [section]

# Set value
config set <key> <value>

# Switch mode
config mode <mode>

# Toggle provider
config provider <name> enable|disable

# Set quota
config quota <provider> <limit>

# Manage keys
config keys list [provider]
config keys add <provider> <key> [label] [quota]
config keys remove <provider> <key_or_label>

# Validate configuration
config validate [--connectivity]

# Status summary
config status

# Export/import
config export <path> [--include-secrets]
config import <path> [--merge]

# Reset to defaults
config reset
```

## File Structure

```
src/config/
├── __init__.py          # Module exports
├── settings.py          # Enhanced settings models
├── modes.py             # Operating mode management
├── keys.py              # API key management and rotation
├── validator.py         # Configuration validation
└── manager.py           # CLI and runtime management

config/
├── default.yaml         # Enhanced default configuration
└── examples/
    ├── local-only.yaml
    ├── cloud-only.yaml
    ├── hybrid.yaml
    ├── cost-optimized.yaml
    └── enterprise.yaml

examples/
└── test_config.py       # Comprehensive test suite
```

## Configuration Models

### Enhanced Settings

```python
class ProviderConfig:
    name: str
    enabled: bool
    endpoint: Optional[str]
    api_key: Optional[str]
    default_model: Optional[str]
    timeout: int
    max_failures: int
    priority: int              # NEW: Provider priority
    quota: Dict[str, int]      # NEW: Usage quotas

class FailoverConfig:
    mode: str                  # ENHANCED: Support all 5 modes
    max_retries: int
    circuit_breaker_threshold: int
    circuit_breaker_timeout: int
    timeout_threshold: int     # NEW: Performance-based switching
    retry_backoff: bool        # NEW: Exponential backoff

class CostConfig:
    enabled: bool
    daily_limit: Optional[float]
    monthly_limit: Optional[float]  # NEW
    warning_threshold: float
    currency: str
    per_provider_limits: Dict   # NEW: Per-provider limits

class AgentConfig:              # NEW
    enabled: bool
    allowed_providers: List[str]
    default_provider: str
    max_context: int

class UserPreferences:          # NEW
    default_agent: str
    verbosity: str
    streaming: bool
    auto_save: bool
    color_scheme: str
```

## Usage Examples

### Basic Usage

```python
from config import ConfigManager, OperatingMode

# Initialize manager
manager = ConfigManager()
settings = manager.load()

# Switch mode
manager.switch_mode(OperatingMode.LOCAL_ONLY.value)

# Get provider priority for current mode
providers = manager.mode_manager.get_provider_priority()
print(f"Provider order: {providers}")
```

### Multi-Key Management

```python
from config import KeyManager

key_manager = KeyManager()

# Add keys
key_manager.add_key("anthropic", "sk-ant-...", label="key1", quota_limit=1000)
key_manager.add_key("anthropic", "sk-ant-...", label="key2", quota_limit=1000)

# Get key (automatically rotates)
key = key_manager.get_key("anthropic")
print(f"Using key: {key.label}")

# Check status
status = key_manager.get_key_status("anthropic")
print(f"Active keys: {status['active_keys']}/{status['total_keys']}")
```

### Configuration Validation

```python
from config import ConfigValidator
from pathlib import Path

validator = ConfigValidator()
result = validator.validate_yaml_file(Path("config/default.yaml"))

if not result.passed:
    print(result.format_report())
```

### Runtime Updates

```python
# Update setting
manager.set_value("ollama.enabled", True)
manager.set_value("cost.daily_limit", 15.0)

# Toggle provider
manager.toggle_provider("openai", enable=False)

# Set quota
manager.set_quota("anthropic", limit=500)

# Reload configuration from disk
manager.reload()
```

## Example Configurations

### Local-Only (Offline Development)

```yaml
ollama:
  enabled: true
anthropic:
  enabled: false
openai:
  enabled: false
failover:
  mode: local_only
cost:
  enabled: false
```

### Cost-Optimized (Minimize Expenses)

```yaml
ollama:
  enabled: true
  priority: 1
failover:
  mode: hybrid_cost_optimized
  max_retries: 3
cost:
  daily_limit: 2.0
  per_provider_limits:
    anthropic: 1.0
    openai: 1.0
```

### Enterprise (Multiple Keys, High Limits)

```yaml
anthropic:
  enabled: true
  priority: 2
  quota:
    requests_per_day: 5000
cost:
  daily_limit: 200.0
  monthly_limit: 5000.0
enterprise:
  auto_rotate_keys: true
  audit_log: true
  metrics_enabled: true
```

## Testing

Run the comprehensive test suite:

```bash
cd examples
python test_config.py
```

Tests cover:
1. Configuration loading
2. Mode switching
3. Multi-key management
4. Validation
5. Quota enforcement
6. Provider toggling
7. Status summary
8. Example configs
9. Export/import
10. Mode configurations

## Integration with Task #2

The configuration system integrates seamlessly with the provider abstraction layer:

```python
from config import ConfigManager, OperatingMode
from providers import ProviderRouter

# Load configuration
manager = ConfigManager()
settings = manager.load()

# Initialize router with config
router = ProviderRouter(settings)

# Mode-based provider selection
manager.switch_mode(OperatingMode.LOCAL_ONLY.value)
providers = manager.mode_manager.get_provider_priority()

# Router uses configured providers
response = router.route_request(
    messages=[{"role": "user", "content": "Hello"}],
    preferred_providers=providers
)
```

## Environment Variables

Support both direct and prefixed patterns:

```bash
# Direct API keys
export ANTHROPIC_API_KEY="sk-ant-..."
export OPENAI_API_KEY="sk-..."

# Multiple keys for rotation
export ANTHROPIC_API_KEY_1="sk-ant-..."
export ANTHROPIC_API_KEY_2="sk-ant-..."

# Prefixed configuration
export AIDER_OLLAMA_ENDPOINT="http://localhost:11434"
export AIDER_FAILOVER_MODE="auto"
export AIDER_COST_DAILY_LIMIT="10.0"
export AIDER_USER_VERBOSITY="verbose"
```

## Security Features

1. **API Key Masking**: Keys masked in logs and display
2. **Environment Variables**: Primary key storage method
3. **Keyring Integration**: Optional secure storage
4. **Secret Validation**: Format checking without storage
5. **Encrypted Config**: Optional encrypted file storage

## Production Considerations

1. **Configuration Precedence**:
   - Environment variables (highest)
   - User config (~/.aider/config.yaml)
   - Project config (./config/config.yaml)
   - Default config (./config/default.yaml)

2. **Hot Reloading**: Changes take effect immediately with `manager.reload()`

3. **Backward Compatibility**: Fully compatible with Task #2 configuration

4. **Thread Safety**: All managers use thread-safe operations

5. **Error Handling**: Comprehensive validation with user-friendly messages

## Next Steps

Task #4 will integrate this configuration system with the router for:
- Automatic mode-based provider selection
- Cost-aware routing decisions
- Quota enforcement during routing
- Circuit breaker integration
- Real-time failover based on configuration

## Summary

Task #3 delivers:
- ✅ 5 operating modes with smart switching
- ✅ Multi-key management and rotation
- ✅ Runtime configuration updates
- ✅ Comprehensive validation
- ✅ CLI commands for management
- ✅ 5 example configuration files
- ✅ Complete test suite
- ✅ Production-ready code
- ✅ Backward compatible with Task #2
- ✅ Thread-safe and robust
