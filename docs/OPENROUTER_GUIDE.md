# OpenRouter Integration Guide

## Overview

OpenRouter provides unified access to multiple AI models through a single API key. This integration allows you to seamlessly switch between Claude, GPT, Llama, Qwen, and many other models without managing multiple API keys.

## Features

- **Unified API Access**: Access 40+ models with one API key
- **Automatic Model Selection**: Intelligent model selection based on task type and complexity
- **Cost Optimization**: Automatically select cheaper models for simple tasks
- **Model Discovery**: Browse and explore available models with pricing
- **Model Caching**: Reduce API calls with intelligent caching
- **Streaming Support**: Real-time streaming responses
- **Comprehensive Pricing**: Transparent per-model pricing

## Getting Started

### 1. Get an OpenRouter API Key

1. Visit [OpenRouter.ai](https://openrouter.ai/)
2. Sign up for an account
3. Navigate to API Keys section
4. Create a new API key
5. Add credits to your account

### 2. Configure API Key

Set the API key as an environment variable:

```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```

Or add to your config file (`config/default.yaml`):

```yaml
openrouter:
  api_key: ${OPENROUTER_API_KEY}
  enabled: true
```

### 3. Verify Installation

```bash
ai-assistant models list --provider openrouter
```

## Available Models

### Anthropic Claude Models

- **claude-opus-4** - Highest quality ($15/$75 per 1M tokens)
- **claude-3.5-sonnet** - Best balance ($3/$15 per 1M tokens)
- **claude-3-5-haiku** - Fast & cheap ($0.25/$1.25 per 1M tokens)

### OpenAI Models

- **gpt-4-turbo** - Latest GPT-4 ($10/$30 per 1M tokens)
- **gpt-4** - Standard GPT-4 ($30/$60 per 1M tokens)
- **gpt-3.5-turbo** - Fast & affordable ($0.5/$1.5 per 1M tokens)

### Nvidia Models

- **llama-3.1-nemotron-70b** - High performance ($0.8/$0.8 per 1M tokens)

### Qwen Models

- **qwen-2.5-coder-32b** - Excellent for coding ($0.3/$0.3 per 1M tokens)
- **qwen-2.5-72b-instruct** - General purpose ($0.35/$0.35 per 1M tokens)
- **qwen-2.5-7b-instruct** - Ultra cheap ($0.08/$0.08 per 1M tokens)

## Usage

### CLI Commands

#### List All Models

```bash
# List all available models
ai-assistant models list

# Filter by provider
ai-assistant models list --filter-provider anthropic

# Sort by cost
ai-assistant models list --sort-by cost

# Filter by constraints
ai-assistant models list --max-cost 5.0 --min-context 32000
```

#### Get Model Information

```bash
ai-assistant models info anthropic/claude-3.5-sonnet
```

Output:
```
Model ID: anthropic/claude-3.5-sonnet
Name: Claude 3.5 Sonnet
Provider: anthropic

Pricing:
  Input:  $3.00 per 1M tokens
  Output: $15.00 per 1M tokens

Capabilities:
  Context Length: 200,000 tokens
```

#### Compare Pricing

```bash
ai-assistant models pricing --top 20
```

#### Test a Model

```bash
ai-assistant models test anthropic/claude-3.5-sonnet --prompt "Write hello world in Python"
```

#### Get Recommendations

```bash
# Get recommendation for code generation
ai-assistant models recommend --task code --complexity high

# Get recommendation for simple chat
ai-assistant models recommend --task chat --complexity low --max-cost 0.01
```

### Configuration-Based Usage

Configure model preferences in `config/default.yaml`:

```yaml
openrouter:
  enabled: true
  api_key: ${OPENROUTER_API_KEY}
  default_model: anthropic/claude-3.5-sonnet
  
  # Automatic model selection
  auto_select: true
  prefer_cheaper: true
  max_cost_per_request: 0.10
  
  # Model preferences by task
  models:
    code_generation:
      - anthropic/claude-3.5-sonnet
      - qwen/qwen-2.5-coder-32b
      - anthropic/claude-opus-4
    
    chat:
      - openai/gpt-4-turbo
      - anthropic/claude-3.5-sonnet
    
    code_review:
      - anthropic/claude-3.5-sonnet
      - openai/gpt-4-turbo
    
    simple_tasks:
      - qwen/qwen-2.5-7b-instruct
      - anthropic/claude-3-5-haiku
```

### Programmatic Usage

```python
from providers.openrouter import OpenRouterProvider

# Initialize provider
provider = OpenRouterProvider({
    "api_key": "your-api-key",
    "default_model": "anthropic/claude-3.5-sonnet"
})

# Chat completion
messages = [
    {"role": "user", "content": "Write hello world in Python"}
]

response = await provider.chat(messages)
print(response.content)
print(f"Cost: ${response.cost:.4f}")
```

## Automatic Model Selection

The system can automatically select the best model based on:

- **Task Type**: code generation, chat, code review, etc.
- **Complexity**: low, medium, high
- **Cost Constraints**: maximum cost per request
- **Performance**: speed vs. quality tradeoff

Example:

```python
from providers.model_selector import ModelSelector, TaskType, ComplexityLevel

selector = ModelSelector(available_models)

model = selector.select_model(
    task_type=TaskType.CODE_GENERATION,
    complexity=ComplexityLevel.HIGH,
    max_cost=0.05
)
# Returns: "anthropic/claude-3.5-sonnet"
```

## Cost Optimization

### Automatic Cost Suggestions

The system analyzes your usage and suggests cheaper alternatives:

```
💡 Cost Optimization Suggestion:
   Current: anthropic/claude-opus-4 ($15/$75 per 1M)
   Suggested: anthropic/claude-3.5-sonnet ($3/$15 per 1M)
   Savings: ~80% cost reduction
   Quality: 95% similar for this task type
```

### Cost Limits

Set spending limits:

```yaml
openrouter:
  max_cost_per_request: 0.10  # Max $0.10 per request
  
cost:
  daily_limit: 10.0   # Max $10 per day
  monthly_limit: 100.0  # Max $100 per month
```

## Model Caching

Model information is cached to reduce API calls:

```bash
# View cache statistics
ai-assistant models cache --stats

# Clear cache
ai-assistant models cache --clear

# Force refresh
ai-assistant models list --refresh
```

Cache settings:
- **Models list**: 1 hour TTL
- **Pricing**: 24 hours TTL
- **Storage**: SQLite database in `~/.aider/cache/`

## Best Practices

### 1. Choose the Right Model

- **High-stakes code**: Use Claude Opus or Claude Sonnet
- **Production code review**: Use Claude Sonnet or GPT-4
- **Quick queries**: Use Haiku or Qwen 7B
- **Cost-sensitive**: Use Qwen models

### 2. Use Auto-Selection

Enable automatic model selection for optimal cost/quality:

```yaml
openrouter:
  auto_select: true
  prefer_cheaper: true
```

### 3. Monitor Costs

Track your spending:

```bash
ai-assistant status  # Shows daily costs
ai-assistant stats   # Detailed usage statistics
```

### 4. Set Limits

Always set spending limits:

```yaml
cost:
  daily_limit: 10.0
  warning_threshold: 0.8  # Warn at 80%
```

## Troubleshooting

### API Key Not Configured

**Error**: `OpenRouter API key not configured`

**Solution**:
```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```

### Rate Limits

OpenRouter has rate limits per model. The system automatically handles rate limits with:
- Exponential backoff
- Circuit breaker pattern
- Automatic failover to alternative models

### Model Not Found

**Error**: `Model 'xxx' not found`

**Solution**: List available models:
```bash
ai-assistant models list
```

### High Costs

If costs are higher than expected:

1. Check current model: `ai-assistant status`
2. Get cheaper alternatives: `ai-assistant models recommend`
3. Enable cost optimization: Set `prefer_cheaper: true`
4. Set cost limits: Configure `max_cost_per_request`

## Advanced Features

### Custom Model Selection Logic

```python
from providers.model_selector import ModelSelector

class CustomSelector(ModelSelector):
    def select_model(self, task_type, complexity, **kwargs):
        # Custom logic here
        if is_production():
            return "anthropic/claude-opus-4"
        return super().select_model(task_type, complexity, **kwargs)
```

### Multi-Model Workflows

Use different models for different stages:

```python
# Use cheap model for planning
plan = await provider.chat(messages, model="qwen/qwen-2.5-7b-instruct")

# Use quality model for implementation
code = await provider.chat(messages, model="anthropic/claude-3.5-sonnet")

# Use fast model for testing
tests = await provider.chat(messages, model="anthropic/claude-3-5-haiku")
```

## FAQ

**Q: How is OpenRouter different from direct API access?**

A: OpenRouter provides:
- Single API key for all models
- Unified API format
- Automatic fallback between providers
- Better rate limits through routing
- Pay-as-you-go pricing

**Q: Are all models always available?**

A: Model availability can vary. Use `ai-assistant models list --refresh` for current availability.

**Q: How accurate is cost estimation?**

A: Cost estimates are based on OpenRouter's published pricing and are updated hourly from the API.

**Q: Can I use my existing Anthropic/OpenAI keys?**

A: Yes, you can still use direct provider access. OpenRouter is an additional option.

**Q: Which model should I use for production?**

A: For production code:
- Best quality: Claude Opus 4
- Best balance: Claude Sonnet 3.5
- Best value: Qwen 2.5 Coder 32B

## Support

For issues or questions:
- GitHub Issues: [github.com/your-repo/issues](https://github.com/your-repo/issues)
- OpenRouter Docs: [openrouter.ai/docs](https://openrouter.ai/docs)
- Discord Community: [Join our Discord](#)

## Resources

- [OpenRouter Website](https://openrouter.ai/)
- [OpenRouter API Docs](https://openrouter.ai/docs)
- [Model Pricing](https://openrouter.ai/models)
- [API Status](https://status.openrouter.ai/)
