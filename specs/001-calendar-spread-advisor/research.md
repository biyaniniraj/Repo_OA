# Research & Technology Decisions

**Feature**: Calendar Spread Advisor System  
**Date**: 2026-11-27  
**Status**: Phase 0 Complete

## Overview

This document consolidates technology decisions and research findings for implementing the Calendar Spread Advisor system. All decisions align with constitutional requirements and feature specifications.

---

## R1: LLM Provider Selection

### Decision
**Use Claude (Anthropic) Sonnet 4** for LLM-based reasoning tasks

### Rationale
- **Cost-effective**: $0.003/1K input, $0.015/1K output tokens
- **Large context window**: 200K tokens - sufficient for market data + position analysis
- **Strong reasoning**: Excellent at strategic analysis and natural language generation
- **Constitution compliance**: Pricing model fits $17/month projected budget

### Alternatives Considered
- **GPT-4 Turbo (OpenAI)**: More expensive ($0.01/$0.03 per 1K tokens), but similar quality
- **GPT-3.5 Turbo**: Cheaper but weaker reasoning for complex market analysis
- **Gemini Pro**: Good pricing, but less proven for financial reasoning tasks

### Implementation Notes
- Use `anthropic` Python SDK
- Configure API key via `ANTHROPIC_API_KEY` environment variable
- Implement token counting and cost tracking per constitution (Observability requirement)

---

## R2: Black-Scholes Greeks Calculation Library

### Decision
**Use py_vollib** (Python Volatility Library)

### Rationale
- **Industry standard**: Widely used for Black-Scholes calculations
- **Comprehensive**: Supports delta, theta, vega, gamma, rho
- **Well-tested**: Mature library with active maintenance
- **Pure Python**: No C dependencies, easy deployment

### Alternatives Considered
- **mibian**: Simpler but less feature-complete
- **Custom implementation**: Unnecessary reinvention, higher bug risk
- **QuantLib**: Too heavy for our needs (10MB+ dependency)

### Implementation Notes
```python
from py_vollib.black_scholes import black_scholes
from py_vollib.black_scholes.greeks.analytical import delta, theta, vega, gamma

# Example usage
iv = 0.20  # Implied volatility
greeks = {
    'delta': delta(flag, spot, strike, t, r, sigma),
    'theta': theta(flag, spot, strike, t, r, sigma),
    'vega': vega(flag, spot, strike, t, r, sigma),
    'gamma': gamma(flag, spot, strike, t, r, sigma)
}
```

---

## R3: Kite Connect API Integration

### Decision
**Use Kite MCP (Model Context Protocol) instead of kiteconnect Python SDK**

### Rationale
- **OAuth Authentication**: Automatic 7-day sessions, no manual token management
- **Zero Configuration**: No API keys or access tokens needed in code
- **Natural Language Interface**: Conversational access via Claude Code
- **Complete Coverage**: All endpoints available (positions, market data, quotes, orders)
- **Built-in Error Handling**: MCP handles rate limiting and retries automatically
- **Cross-Platform**: Works in Desktop, CLI, IDE, and Web environments

### Key MCP Tools to Use
- `mcp__kite__portfolio(mode='positions')` - Fetch current positions (FR-001)
- `mcp__kite__market(mode='ltp')` - Real-time quotes for NIFTY/BANKNIFTY (FR-002)
- `kite.ltp(instruments)` - Last traded price
- `kite.historical_data()` - Historical data for regime analysis

### Rate Limits
- **3 requests/second** per API key
- **Order API**: Unlimited (not used - advisory only)
- **Quote/LTP**: Rate limited
- **Implementation**: Exponential backoff wrapper (FR-017)

### Authentication Flow
```python
# Daily access token refresh required
# User must manually login via web and get access token
# Store in environment variable: KITE_ACCESS_TOKEN
kite = KiteConnect(api_key=os.getenv('KITE_API_KEY'))
kite.set_access_token(os.getenv('KITE_ACCESS_TOKEN'))
```

---

## R4: Task Scheduling Strategy

### Decision
**Use APScheduler** (Advanced Python Scheduler) for development, **cron** for production

### Rationale
- **APScheduler**: Excellent for local testing and development
  - In-process scheduler
  - Easy market hours logic
  - Built-in job management
- **Cron**: Better for production deployment
  - System-level scheduling
  - Automatic recovery on reboot
  - Lower resource usage

### Market Hours Implementation
```python
# APScheduler approach
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = BlockingScheduler()

# Run every 15 minutes between 9:15 AM - 3:30 PM IST, Monday-Friday
scheduler.add_job(
    run_advisor,
    CronTrigger(
        day_of_week='mon-fri',
        hour='9-15',
        minute='*/15',
        timezone='Asia/Kolkata'
    )
)
```

### Holiday Handling
- Maintain NSE holiday calendar in `config/nse_holidays.yaml`
- Check holiday list before execution
- Alternative: Use NSE API to check trading day status

---

## R5: Email Notification Service

### Decision
**Use Python's `smtplib` (built-in) with Gmail/SendGrid support**

### Rationale
- **No external dependencies**: Built into Python standard library
- **Universal compatibility**: Works with any SMTP server
- **Gmail support**: Free tier sufficient for 24 emails/day
- **SendGrid option**: Scalable alternative if needed

### Configuration
```yaml
# config/settings.yaml
email:
  smtp_host: smtp.gmail.com
  smtp_port: 587
  use_tls: true
  from_address: ${SMTP_USER}
  to_addresses:
    - trader@example.com
  
  templates:
    critical_subject: "[CRITICAL] Calendar Spread Alert - {symbol}"
    warning_subject: "[WARNING] Position Update - {symbol}"
    info_subject: "[INFO] Market Summary"
```

### Gmail App Password
- Use App Password (not regular password) for security
- Store in `SMTP_PASSWORD` environment variable
- 2FA must be enabled on Gmail account

---

## R6: Configuration Management

### Decision
**Use PyYAML for configuration files**

### Rationale
- **Human-readable**: Easy to edit trading rules without code changes
- **Hierarchical**: Natural structure for nested config (trading rules, thresholds)
- **Environment variable support**: Can inject secrets via `${ENV_VAR}` syntax
- **Standard library**: Widely adopted in Python ecosystem

### Configuration Structure
```
config/
├── settings.yaml          # System config (email, logging, LLM)
├── trading_rules.yaml     # Entry/exit rules, thresholds
└── nse_holidays.yaml      # Trading holiday calendar
```

### Validation
- Use Pydantic for config validation at startup (FR-022)
- Fail fast with clear error messages on invalid config

---

## R7: LLM Cost Optimization Strategies

### Decision
**Implement prompt caching and regime result reuse**

### Rationale
- **Market regime doesn't change every 15 minutes**: Cache for 30 minutes
- **Entry signal prompts can be optimized**: Remove redundant context
- **Batch operations where possible**: Combine multiple analyses

### Optimization Techniques

#### 1. Regime Caching
```python
# Cache regime analysis for 30 minutes
@cache_with_ttl(minutes=30)
def analyze_market_regime(market_data):
    # LLM call here
    pass
```

#### 2. Conditional Strategy Calls
```python
# Only call LLM if position metrics changed significantly
if has_significant_change(current_metrics, cached_metrics):
    recommendations = strategy_advisor.generate_adjustments(...)
else:
    logger.info("No significant change, skipping LLM call")
```

#### 3. Prompt Compression
- Remove verbose market data formatting
- Use abbreviated field names
- Pre-calculate key metrics before sending to LLM

### Expected Savings
- **Without optimization**: ~$0.56/day
- **With caching**: ~$0.35/day (40% reduction)
- **Target**: Stay under $10/month ($0.33/day)

---

## R8: Testing Strategy

### Decision
**Pytest with mocking for external dependencies**

### Test Layers

#### Unit Tests
- **Greeks Calculator**: Compare against known Black-Scholes results
- **Kite Client Wrapper**: Mock API responses
- **Market Hours Checker**: Test edge cases (holidays, weekends)
- **Config Loader**: Validate YAML parsing and validation

#### Integration Tests
- **Market Research Agent**: Mock LLM responses, test regime classification
- **Position Monitor**: Mock Kite API, test Greeks calculation pipeline
- **Strategy Advisor**: Mock LLM, test recommendation generation logic
- **Alert Engine**: Test deduplication, email formatting (no actual sends)

#### End-to-End Tests
- **Full Pipeline**: Mock all external APIs (Kite, LLM, SMTP)
- **Scenario testing**: Happy path, error recovery, edge cases
- **Performance testing**: Verify <60 second execution time

### Mocking Strategy
```python
# Example: Mock LLM responses
@pytest.fixture
def mock_llm_client():
    client = Mock()
    client.messages.create.return_value = MockResponse(
        content="Market regime: TRENDING_BULL ..."
    )
    return client
```

---

## R9: Error Handling & Resilience

### Decision
**Implement circuit breaker pattern for external APIs**

### Rationale
- **Kite API can be unreliable**: Network issues, rate limits, downtime
- **LLM API can timeout**: Latency spikes, quota exhaustion
- **Email can fail**: SMTP issues, auth failures

### Implementation Approach

#### Exponential Backoff
```python
def call_with_backoff(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return func()
        except RateLimitError:
            wait_time = 2 ** attempt  # 1s, 2s, 4s
            logger.warning(f"Rate limited, retry in {wait_time}s")
            time.sleep(wait_time)
    raise MaxRetriesExceeded()
```

#### Circuit Breaker
```python
class CircuitBreaker:
    """Open circuit after 3 consecutive failures"""
    def __init__(self, threshold=3, timeout=60):
        self.failures = 0
        self.threshold = threshold
        self.timeout = timeout
        self.last_failure = None
        self.state = 'CLOSED'
```

#### Graceful Degradation
- If Kite API fails: Log error, send admin alert, skip run
- If LLM API fails: Fall back to rule-based logic (simple thresholds)
- If SMTP fails: Log to file, retry on next run

---

## R10: Logging Infrastructure

### Decision
**Use Python's `logging` module with JSON formatter**

### Log Structure
```python
{
  "timestamp": "2026-11-27T10:15:32.123Z",
  "level": "INFO",
  "logger": "agents.market_research",
  "session_id": "run_2026-11-27_10-15-32",
  "message": "Market regime identified",
  "regime": "TRENDING_BULL",
  "confidence": 0.85,
  "llm_tokens": 2500,
  "llm_cost_usd": 0.0075
}
```

### Log Levels
- **DEBUG**: Detailed flow, API requests/responses
- **INFO**: Normal operations, recommendations generated
- **WARNING**: Triggers fired, non-critical issues
- **ERROR**: API failures, recoverable errors
- **CRITICAL**: System cannot continue, manual intervention required

### Log Rotation
- **Daily rotation**: New log file each day
- **Retention**: 7 days detailed logs, 30 days summaries (per constitution)
- **Max size**: 100MB per file (rollover)

---

## R11: State Management Design

### Decision
**Use simple JSON files with atomic writes**

### State Files

#### `state/last_alerts.json`
```json
{
  "alerts": [
    {
      "alert_id": "hash_abc123",
      "position_id": "NIFTY-22000CE-20261210-22000CE-20270110",
      "alert_type": "stop_loss",
      "trigger_value": -50.5,
      "timestamp": "2026-11-27T10:30:15",
      "sent": true,
      "content_hash": "sha256_..."
    }
  ],
  "last_purge": "2026-11-27T15:30:00"
}
```

#### Atomic Write Pattern
```python
import json
import tempfile
import os

def atomic_write_json(filepath, data):
    """Write JSON file atomically to prevent corruption"""
    temp_fd, temp_path = tempfile.mkstemp(dir=os.path.dirname(filepath))
    try:
        with os.fdopen(temp_fd, 'w') as f:
            json.dump(data, f, indent=2)
        os.replace(temp_path, filepath)  # Atomic on POSIX
    except:
        os.unlink(temp_path)
        raise
```

---

## R12: Development Workflow

### Decision
**Spec-driven development with Specify framework**

### Workflow Phases
1. ✅ **Constitution** (Complete - v1.3.0)
2. ✅ **Specification** (Complete - spec.md validated)
3. ✅ **Planning** (In Progress - this document)
4. **Tasks** - Generate task breakdown (`/speckit-tasks`)
5. **Implementation** - Execute tasks (`/speckit-implement`)
6. **Convergence** - Final validation (`/speckit-converge`)

### Git Workflow
- Feature branch: `001-calendar-spread-advisor`
- Small, focused commits
- Tests before implementation
- Constitution compliance checks in CI

---

## Summary of Decisions

| Area | Technology/Approach | Key Reason |
|------|---------------------|------------|
| LLM Provider | Claude Sonnet 4 | Cost-effective, strong reasoning |
| Greeks Library | py_vollib | Industry standard, well-tested |
| Kite Integration | Kite MCP (NOT SDK) | OAuth auth, zero config, natural language |
| Scheduling | APScheduler (dev), cron (prod) | Flexible, reliable |
| Email | smtplib + Gmail/SendGrid | No dependencies, universal |
| Config | PyYAML + Pydantic | Readable, validated |
| Testing | Pytest + mocking | Standard, flexible |
| Logging | Python logging + JSON | Structured, queryable |
| State | JSON files + atomic writes | Simple, reliable |
| Error Handling | Circuit breaker + backoff | Resilient, recovers gracefully |

---

## Next Steps

Proceed to **Phase 1: Design & Contracts**
- Generate data-model.md (entity definitions)
- Generate contracts/ (agent interfaces)
- Generate quickstart.md (validation scenarios)
