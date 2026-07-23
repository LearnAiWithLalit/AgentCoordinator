# Token Tracking and Cost Management System

Comprehensive token tracking and cost management for the AI Assistant, providing real-time monitoring, budget enforcement, cost optimization, and detailed reporting.

## Features

### 1. Accurate Token Counting

- **Anthropic**: Native token counting API (with fallback estimation)
- **OpenAI**: tiktoken library with proper model encodings
- **Ollama**: Character-based estimation (free/local)
- Separate tracking for input and output tokens
- Per-provider and per-model accuracy

### 2. Real-time Cost Tracking

- Up-to-date pricing for all models (as of July 2026)
- Separate input/output token pricing
- Session-level tracking
- Provider-level tracking
- Agent-level tracking
- Historical tracking with SQLite storage

### 3. Budget Management

- Daily and monthly cost limits
- Per-provider limits
- Warning thresholds (default: 80%)
- Hard stop option
- Automatic fallback to local-only mode

### 4. Cost Alerts

- Warning alerts at configurable threshold (80% by default)
- Critical alerts at limit exceeded
- Spike detection (unusual cost increases)
- Multiple alert channels (console, log)
- Smart fallback mode switching

### 5. Real-time Dashboard

Beautiful Rich-based dashboard showing:
- Session summary (cost, tokens, requests)
- Provider breakdown (efficiency, success rate)
- Agent breakdown (usage patterns)
- Budget status with progress bars
- Cost comparison across providers

### 6. Cost Optimization

Intelligent recommendations:
- Cheapest provider/model for tasks
- Task-based recommendations (code, chat, analysis)
- Quality preference modes (speed, quality, cost, balanced)
- Usage pattern analysis
- Potential savings calculations
- Expensive pattern detection

### 7. Comprehensive Reports

Multiple formats:
- **Text**: Clean terminal output
- **JSON**: For analysis and automation
- **Markdown**: For documentation
- **CSV**: For spreadsheets

Report types:
- Daily reports
- Weekly reports
- Monthly reports
- Custom date ranges

### 8. Persistent Storage

SQLite-based storage:
- Usage logs with full metadata
- Daily aggregates
- Efficient indexing
- Automatic cleanup (90 days default)
- Session tracking
- Query interface

## Installation

### Required Dependencies

```bash
# Core dependencies (already in requirements.txt)
pip install rich pydantic pyyaml

# Optional for enhanced token counting
pip install tiktoken  # For OpenAI token counting
pip install anthropic  # For Anthropic native counting
```

## Configuration

Edit `config/tracking.yaml`:

```yaml
cost_alerts:
  daily_limit: 10.00      # USD
  monthly_limit: 200.00   # USD
  warn_at_percent: 80     # Alert at 80% usage
  hard_stop: false        # Stop requests at limit
  fallback_mode: local_only  # Switch mode when approaching limit

storage:
  db_path: "usage.db"     # Relative to ~/.aider/
  auto_cleanup:
    enabled: true
    days_to_keep: 90

optimizer:
  auto_suggest: true
  default_quality_preference: balanced
  warning_cost_threshold: 0.05  # Per request
```

## Usage

### Basic Usage Tracking

```python
from tracking import UsageTracker, PricingDatabase

# Initialize tracker
tracker = UsageTracker(session_id="my-session")

# Track a request
await tracker.track_request(
    provider="anthropic",
    agent="chat",
    model="claude-sonnet-4",
    input_tokens=1000,
    output_tokens=500,
    response_time=2.5,
    success=True,
)

# Get statistics
session_stats = tracker.get_session_stats()
provider_stats = tracker.get_provider_stats()
agent_stats = tracker.get_agent_stats()
```

### Cost Alerts

```python
from tracking import CostAlerts, AlertLevel

# Initialize alerts
alerts = CostAlerts(
    daily_limit=10.0,
    monthly_limit=100.0,
    warn_at_percent=80.0,
    hard_stop=True,
)

# Add callback
def on_alert(alert):
    print(f"ALERT: {alert.message}")

alerts.add_callback(on_alert)

# Check limits
alert = alerts.check_daily_limit(current_cost=8.5)
if alert:
    print(f"Alert level: {alert.level}")

# Check if should stop
if alerts.should_stop():
    print("Cost limit exceeded - stopping requests")
```

### Dashboard

```python
from tracking import Dashboard

# Initialize dashboard
dashboard = Dashboard(
    tracker=tracker,
    daily_limit=10.0,
    monthly_limit=100.0,
)

# Show full dashboard
dashboard.show_full_dashboard(
    daily_cost=5.50,
    monthly_cost=45.00,
)

# Or individual components
dashboard.show_session_summary()
dashboard.show_provider_breakdown()
dashboard.show_agent_breakdown()
dashboard.show_budget_status(daily_cost=5.50, monthly_cost=45.00)
```

### Cost Optimization

```python
from tracking import CostOptimizer

optimizer = CostOptimizer()

# Get cheapest option
provider, model, cost = optimizer.suggest_cheapest_provider(
    input_tokens=10000,
    output_tokens=5000,
)

# Get recommendation for task
provider, model = optimizer.recommend_provider_for_task(
    task_type="code",
    estimated_tokens=5000,
    quality_preference="balanced",
)

# Analyze usage patterns
suggestions = optimizer.analyze_usage_patterns(provider_stats)
for suggestion in suggestions:
    print(f"{suggestion.title}")
    print(f"Savings: ${suggestion.potential_savings:.2f}")
```

### Reports

```python
from tracking import ReportGenerator

reporter = ReportGenerator()

# Generate daily report
report = await reporter.generate_daily_report(format="text")
print(report)

# Weekly report
weekly = await reporter.generate_weekly_report(format="markdown")

# Monthly report
monthly = await reporter.generate_monthly_report(format="json")

# Export to CSV
await reporter.export_to_csv(
    start_date=date(2026, 7, 1),
    end_date=date(2026, 7, 23),
    output_path=Path("usage.csv"),
)
```

### Token Counting

```python
from utils.token_counter import get_token_counter

counter = get_token_counter()

messages = [
    {"role": "user", "content": "Hello!"},
    {"role": "assistant", "content": "Hi there!"},
]

# Count tokens for any provider
tokens = counter.count_tokens(
    messages=messages,
    provider="anthropic",
    model="claude-sonnet-4",
)

# Count tokens in plain text
text_tokens = counter.count_text_tokens(
    text="This is a test.",
    provider="openai",
    model="gpt-4o-mini",
)
```

## CLI Commands (Future Integration)

Once integrated with the CLI (Task #10):

```bash
# Show current session cost
/cost

# Show detailed usage breakdown
/usage

# Show budget status
/budget

# Generate report
/report daily
/report weekly
/report monthly

# Set cost limit
/limit 15.00

# Get optimization suggestions
/optimize

# Reset session stats (not historical)
/reset-usage
```

## Integration with Provider Router

The tracking system integrates seamlessly with the provider router:

```python
from providers import ProviderRouter
from tracking import UsageTracker, CostAlerts

# Initialize components
tracker = UsageTracker(session_id="session-123")
alerts = CostAlerts(daily_limit=10.0, hard_stop=True)

# Track requests automatically in router
class TrackedRouter(ProviderRouter):
    async def chat(self, messages, model=None, **kwargs):
        # Check if should stop
        if alerts.should_stop():
            raise Exception("Cost limit exceeded")
        
        # Make request
        start_time = time.time()
        response = await super().chat(messages, model, **kwargs)
        response_time = time.time() - start_time
        
        # Track usage
        await tracker.track_request(
            provider=response.provider,
            agent=kwargs.get("agent", "default"),
            model=response.model,
            input_tokens=response.metadata.get("input_tokens", 0),
            output_tokens=response.metadata.get("output_tokens", 0),
            response_time=response_time,
            success=True,
        )
        
        # Check alerts
        session_stats = tracker.get_session_stats()
        alert = alerts.check_daily_limit(session_stats["total_cost"])
        
        return response
```

## Pricing Database

Current pricing (as of July 2026):

### Anthropic
- Claude Opus-4: $0.015/1M input, $0.075/1M output
- Claude Sonnet-4: $0.003/1M input, $0.015/1M output
- Claude Haiku-4: $0.00025/1M input, $0.00125/1M output

### OpenAI
- GPT-4: $30/1M input, $60/1M output
- GPT-4 Turbo: $10/1M input, $30/1M output
- GPT-4o: $5/1M input, $15/1M output
- GPT-4o-mini: $0.15/1M input, $0.60/1M output
- GPT-3.5-turbo: $0.50/1M input, $1.50/1M output

### Ollama
- All models: **FREE** (local)

### Custom Pricing

Add custom pricing in `config/tracking.yaml`:

```yaml
custom_pricing:
  my_provider:
    my_model:
      input_price: 0.000001
      output_price: 0.000002
```

## Storage Schema

### Usage Logs Table
```sql
CREATE TABLE usage_logs (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME,
    provider TEXT,
    agent TEXT,
    model TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost REAL,
    session_id TEXT,
    metadata TEXT
);
```

### Daily Aggregates Table
```sql
CREATE TABLE daily_aggregates (
    id INTEGER PRIMARY KEY,
    date DATE,
    provider TEXT,
    total_tokens INTEGER,
    total_cost REAL,
    request_count INTEGER,
    avg_tokens_per_request REAL
);
```

## Performance

- **Tracking overhead**: <1ms per request
- **Database writes**: Async, non-blocking
- **Token counting**: Cached where possible
- **Memory usage**: Minimal (SQLite-based)

## Testing

Run the comprehensive test suite:

```bash
cd ai-assistant
python3 examples/test_tracking.py
```

Tests cover:
- ✓ Pricing database
- ✓ Token counting (all providers)
- ✓ Cost alerts
- ✓ Usage tracking
- ✓ Storage (SQLite)
- ✓ Dashboard display
- ✓ Cost optimization
- ✓ Report generation

## Example Output

### Daily Report (Text Format)

```
============================================================
Daily Usage Report - 2026-07-23
============================================================

Total Cost: $2.45
Total Tokens: 125,430
Total Requests: 87

By Provider:
  Anthropic    $1.20      (60,000 tokens,   45 requests)
  OpenAI       $0.95      (45,000 tokens,   32 requests)
  Ollama       $0.00      (20,430 tokens,   10 requests)

By Agent:
  Code         $1.80      (90,000 tokens,   50 requests)
  Chat         $0.40      (20,000 tokens,   25 requests)
  Browser      $0.15      (10,000 tokens,    8 requests)
  Memory       $0.10       (5,430 tokens,    4 requests)

============================================================
```

### Optimization Suggestions

```
Cost Optimization Suggestions:

1. Switch to local Ollama for some tasks
   You've spent $15.00 on Anthropic. Consider using Ollama
   (local, free) for simple tasks.
   Potential savings: $15.00 (100%)

2. Consider using cheaper Anthropic models
   Average cost per request is $0.30. Try using claude-haiku-4
   for simpler tasks.
   Potential savings: $7.50 (50%)

3. Consolidate to OpenAI for better rates
   OpenAI has the lowest average cost per request.
   Potential savings: $3.25 (15%)
```

## Architecture

```
tracking/
├── __init__.py           # Package exports
├── pricing.py            # Pricing database
├── storage.py            # SQLite storage
├── usage_tracker.py      # Main tracking logic
├── cost_alerts.py        # Alert system
├── dashboard.py          # Rich dashboard
├── optimizer.py          # Cost optimization
└── reports.py            # Report generation

utils/
└── token_counter.py      # Enhanced token counter

config/
└── tracking.yaml         # Configuration
```

## Future Enhancements

- [ ] Real-time streaming cost tracking
- [ ] Budget forecasting (predict when limit will hit)
- [ ] Cost trends visualization
- [ ] Email/webhook alerts
- [ ] Multi-currency support
- [ ] Cost allocation tags
- [ ] Team usage tracking
- [ ] API for external monitoring tools

## License

Part of the AI Assistant project.
