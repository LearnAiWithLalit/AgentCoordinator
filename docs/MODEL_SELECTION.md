# Model Selection Guide

## Overview

The AI Assistant uses intelligent model selection to automatically choose the best model for each task based on complexity, cost constraints, and performance requirements.

## How Model Selection Works

### 1. Task Type Detection

The system analyzes your prompt to determine the task type:

| Task Type | Indicators | Best Models |
|-----------|-----------|-------------|
| **Code Generation** | "write code", "implement", "create function" | Claude Sonnet, Qwen Coder |
| **Code Review** | "review", "analyze", "optimize", "refactor" | Claude Sonnet, GPT-4 |
| **Chat** | General conversation | GPT-4, Claude Sonnet |
| **Simple Tasks** | "quick", "simple", "brief" | Haiku, Qwen 7B |
| **Reasoning** | "explain", "why", "how does" | Claude Opus, GPT-4 |
| **Data Analysis** | "analyze data", "statistics" | Claude Opus, GPT-4 |

### 2. Complexity Detection

Complexity is determined by:

- **Prompt length**: Longer prompts = higher complexity
- **Word count**: More words = more complex
- **Keywords**: "complex", "detailed", "comprehensive"
- **Conversation history**: Longer context = higher complexity

| Complexity | Characteristics | Recommended Models |
|------------|-----------------|-------------------|
| **Low** | < 100 chars, simple keywords | Haiku, Qwen 7B, GPT-3.5 |
| **Medium** | 100-500 chars, standard tasks | Sonnet, GPT-4 Turbo, Qwen 32B |
| **High** | > 500 chars, complex keywords | Opus, GPT-4, Sonnet |

### 3. Model Scoring

Each model is scored based on:

```python
# For high complexity
score = quality * 0.7 + speed * 0.1 + cost_efficiency * 0.2

# For medium complexity
score = quality * 0.5 + speed * 0.25 + cost_efficiency * 0.25

# For low complexity
score = quality * 0.3 + speed * 0.3 + cost_efficiency * 0.4
```

## Model Capabilities

### Quality Ratings

Models are rated on a 0-1 scale for different capabilities:

| Model | Code | Reasoning | Chat | Speed | Cost Efficiency |
|-------|------|-----------|------|-------|-----------------|
| Claude Opus 4 | 0.98 | 0.99 | 0.97 | 0.70 | 0.20 |
| Claude 3.5 Sonnet | 0.95 | 0.95 | 0.95 | 0.85 | 0.75 |
| Claude 3-5 Haiku | 0.80 | 0.80 | 0.85 | 0.95 | 0.95 |
| GPT-4 Turbo | 0.92 | 0.94 | 0.93 | 0.80 | 0.65 |
| GPT-3.5 Turbo | 0.75 | 0.75 | 0.80 | 0.95 | 0.98 |
| Qwen 2.5 Coder 32B | 0.92 | 0.82 | 0.75 | 0.90 | 0.95 |
| Qwen 2.5 7B | 0.65 | 0.65 | 0.70 | 0.98 | 0.99 |

### Model Characteristics

**Claude Opus 4**
- Best for: Critical production code, complex reasoning
- Strengths: Highest quality, best reasoning
- Weaknesses: Most expensive, slower
- Cost: $15/$75 per 1M tokens

**Claude 3.5 Sonnet**
- Best for: Balanced workloads, production code
- Strengths: Excellent quality/cost ratio, fast
- Weaknesses: None significant
- Cost: $3/$15 per 1M tokens
- **Recommended default**

**Claude 3-5 Haiku**
- Best for: Quick tasks, high-volume operations
- Strengths: Very fast, very cheap
- Weaknesses: Lower quality on complex tasks
- Cost: $0.25/$1.25 per 1M tokens

**Qwen 2.5 Coder 32B**
- Best for: Code generation, cost-sensitive projects
- Strengths: Excellent code quality, very cheap
- Weaknesses: Weaker at non-code tasks
- Cost: $0.3/$0.3 per 1M tokens

**Qwen 2.5 7B**
- Best for: Ultra-cheap operations, testing
- Strengths: Extremely cheap, fast
- Weaknesses: Lower quality
- Cost: $0.08/$0.08 per 1M tokens

## Configuration

### Automatic Selection

Enable automatic model selection:

```yaml
openrouter:
  auto_select: true
  prefer_cheaper: true
  max_cost_per_request: 0.10
```

### Task-Based Preferences

Configure preferred models per task:

```yaml
openrouter:
  models:
    code_generation:
      - anthropic/claude-3.5-sonnet      # Primary
      - qwen/qwen-2.5-coder-32b          # Fallback 1
      - anthropic/claude-opus-4          # Fallback 2
    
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

### Manual Override

Override automatic selection:

```python
# Force specific model
response = await provider.chat(
    messages,
    model="anthropic/claude-opus-4"
)

# Use selector with constraints
selector = ModelSelector(models)
model = selector.select_model(
    task_type=TaskType.CODE_GENERATION,
    complexity=ComplexityLevel.HIGH,
    max_cost=0.05,          # Max $0.05 per request
    max_latency=5.0,        # Max 5 seconds
    prefer_speed=True       # Prefer faster models
)
```

## Selection Strategies

### 1. Quality-First Strategy

**Use When**: Production code, critical decisions

```python
selector.select_model(
    task_type=TaskType.CODE_GENERATION,
    complexity=ComplexityLevel.HIGH,
)
# Returns: Claude Opus 4 or Claude Sonnet
```

### 2. Cost-Optimized Strategy

**Use When**: High-volume operations, non-critical tasks

```python
selector.select_model(
    task_type=TaskType.SIMPLE_TASKS,
    complexity=ComplexityLevel.LOW,
    prefer_speed=True
)
# Returns: Qwen 7B or Haiku
```

### 3. Balanced Strategy

**Use When**: Most general use cases

```python
selector.select_model(
    task_type=TaskType.CODE_GENERATION,
    complexity=ComplexityLevel.MEDIUM,
    max_cost=0.02
)
# Returns: Claude Sonnet or Qwen Coder 32B
```

### 4. Speed-First Strategy

**Use When**: Real-time applications, interactive use

```python
selector.select_model(
    task_type=TaskType.CHAT,
    complexity=ComplexityLevel.MEDIUM,
    max_latency=2.0,
    prefer_speed=True
)
# Returns: Haiku or GPT-3.5 Turbo
```

## Cost Optimization

### Finding Cheaper Alternatives

```python
recommendation = selector.recommend_cheaper_model(
    current_model="anthropic/claude-opus-4",
    task_type=TaskType.CODE_GENERATION,
    quality_threshold=0.9  # 90% of current quality
)

if recommendation:
    print(f"Switch to {recommendation['suggested_model']}")
    print(f"Save {recommendation['estimated_savings']}")
    print(f"Quality: {recommendation['quality_ratio']:.0%}")
```

Output:
```
Switch to anthropic/claude-3.5-sonnet
Save 80%
Quality: 97%
```

### Cost Per Request Estimation

```python
model_info = await provider.get_model_info(model_id)

# Typical request: 1000 input + 500 output tokens
input_cost = 1000 * model_info.price_input
output_cost = 500 * model_info.price_output
total_cost = input_cost + output_cost

print(f"Estimated cost: ${total_cost:.4f}")
```

## Examples

### Example 1: Simple Query

**Input**: "What is Python?"

**Analysis**:
- Task Type: CHAT
- Complexity: LOW (short, simple)
- Selected Model: `qwen/qwen-2.5-7b-instruct`
- Reason: Cheap, fast, sufficient quality

### Example 2: Code Generation

**Input**: "Implement a binary search tree in Python with insert, search, and delete methods"

**Analysis**:
- Task Type: CODE_GENERATION
- Complexity: MEDIUM (moderate length, clear task)
- Selected Model: `anthropic/claude-3.5-sonnet`
- Reason: Excellent code quality, good cost/benefit

### Example 3: Complex Reasoning

**Input**: "Explain the differences between various sorting algorithms, their time complexities, and when to use each one. Provide code examples and performance analysis."

**Analysis**:
- Task Type: REASONING
- Complexity: HIGH (long, detailed, multiple requirements)
- Selected Model: `anthropic/claude-opus-4`
- Reason: Highest quality needed for comprehensive analysis

### Example 4: Code Review

**Input**: "Review this code for bugs and suggest improvements: [large code block]"

**Analysis**:
- Task Type: CODE_REVIEW
- Complexity: MEDIUM to HIGH (depends on code size)
- Selected Model: `anthropic/claude-3.5-sonnet`
- Reason: Excellent analysis capability, cost-effective

## Best Practices

### 1. Use Auto-Selection for Most Tasks

Let the system choose:
```yaml
openrouter:
  auto_select: true
```

### 2. Override Only When Necessary

```python
# Let system decide
response = await provider.chat(messages)

# Only override for specific needs
response = await provider.chat(messages, model="anthropic/claude-opus-4")
```

### 3. Set Appropriate Constraints

```yaml
openrouter:
  max_cost_per_request: 0.10    # Prevent expensive mistakes
  prefer_cheaper: true          # Default to cheaper options
```

### 4. Monitor and Adjust

Track which models work best for your use case:

```bash
ai-assistant stats --by-model
```

### 5. Use Task-Specific Models

Configure preferences per task type for optimal results.

## Troubleshooting

### Model Selection Not Working

**Issue**: Always uses the same model

**Solution**: Check configuration:
```yaml
openrouter:
  auto_select: true  # Must be true
```

### Costs Too High

**Issue**: Using expensive models for simple tasks

**Solution**: Enable cost optimization:
```yaml
openrouter:
  prefer_cheaper: true
  max_cost_per_request: 0.05
```

### Quality Too Low

**Issue**: Cheaper models not producing good results

**Solution**: Adjust complexity detection or use manual override:
```python
# Force higher quality
response = await provider.chat(
    messages,
    model="anthropic/claude-3.5-sonnet"
)
```

## Advanced Topics

### Custom Selection Logic

Implement custom selector:

```python
from providers.model_selector import ModelSelector, TaskType

class ProductionSelector(ModelSelector):
    def select_model(self, task_type, complexity, **kwargs):
        # Always use high-quality models in production
        if os.getenv("ENV") == "production":
            if task_type == TaskType.CODE_GENERATION:
                return "anthropic/claude-opus-4"
        
        return super().select_model(task_type, complexity, **kwargs)
```

### Multi-Stage Workflows

Use different models for different stages:

```python
async def generate_code_with_review(prompt):
    # Stage 1: Fast planning with cheap model
    plan = await provider.chat(
        [{"role": "user", "content": f"Plan: {prompt}"}],
        model="qwen/qwen-2.5-7b-instruct"
    )
    
    # Stage 2: Implementation with quality model
    code = await provider.chat(
        [{"role": "user", "content": f"Implement: {plan.content}"}],
        model="anthropic/claude-3.5-sonnet"
    )
    
    # Stage 3: Review with specialized model
    review = await provider.chat(
        [{"role": "user", "content": f"Review: {code.content}"}],
        model="anthropic/claude-3.5-sonnet"
    )
    
    return code, review
```

### A/B Testing Models

Compare model performance:

```python
async def compare_models(prompt, models):
    results = []
    
    for model in models:
        start = time.time()
        response = await provider.chat(
            [{"role": "user", "content": prompt}],
            model=model
        )
        elapsed = time.time() - start
        
        results.append({
            "model": model,
            "response": response.content,
            "cost": response.cost,
            "time": elapsed,
            "tokens": response.tokens_used
        })
    
    return results
```

## Summary

- **Auto-select** for most use cases
- **Claude Sonnet** is the best default
- **Qwen Coder** for cost-effective code generation
- **Opus/GPT-4** for critical/complex tasks
- **Haiku/Qwen 7B** for simple/high-volume tasks
- Always set **cost limits**
- Monitor usage and adjust preferences

## Related Documentation

- [OpenRouter Integration Guide](OPENROUTER_GUIDE.md)
- [Cost Management](COST_MANAGEMENT.md)
- [Provider Configuration](PROVIDER_CONFIG.md)
