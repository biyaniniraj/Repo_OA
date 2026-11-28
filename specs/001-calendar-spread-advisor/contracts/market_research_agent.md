# Market Research Agent Contract

**Agent**: Market Research Agent  
**Responsibility**: Analyze market conditions and determine market regime  
**Type**: LLM-based reasoning  
**Priority**: High (runs every session)

---

## Interface

### Method: `analyze_regime`

**Purpose**: Identify current market regime (trending/sideways/volatile) based on market data analysis.

**Inputs**:
```python
def analyze_regime(
    market_data: MarketDataSnapshot,
    historical_data: List[MarketDataSnapshot]  # Last 5-10 days
) -> MarketRegime
```

**Outputs**:
```python
MarketRegime(
    classification=RegimeType,  # TRENDING_BULL|TRENDING_BEAR|SIDEWAYS|HIGH_VOLATILITY
    confidence=float,           # 0.0 to 1.0
    analysis_date=datetime,
    indicators=dict,            # {trend_days, iv_spike, price_range, ...}
    llm_rationale=str          # LLM explanation
)
```

**Behavior**:
1. Accepts current market snapshot + 5-10 days historical data
2. Calls LLM with structured prompt containing:
   - Spot price trend over last 5 days
   - IV percentile current vs average
   - Volume patterns
   - Open interest changes
3. LLM analyzes patterns and classifies regime
4. Returns structured MarketRegime object
5. Result cached for 30 minutes to reduce costs

**Success Criteria**:
- Classification must be one of 4 valid types
- Confidence score 0-1
- Rationale min 100 characters
- Execution time <3 seconds
- LLM tokens <3,000 per call

**Error Handling**:
- If LLM API fails → retry with backoff (3 attempts)
- If still fails → return fallback rule-based classification
- Log error with full context

**Testing**:
- Mock LLM responses for each regime type
- Test with historical data for known market conditions
- Verify caching works (second call within 30 min returns cached)

---

## LLM Prompt Template

```python
PROMPT = f"""
You are analyzing Indian stock market conditions for options trading.

Current Market Data:
- Symbol: {symbol}
- Spot Price: ₹{spot_price}
- 5-Day Price Change: {price_change_pct}%
- IV Percentile: {iv_percentile} (0-100 scale)
- Volume: {volume:,} vs Avg: {avg_volume:,}
- Open Interest: {oi:,}

Historical Context (Last 5 Days):
{format_historical_data(historical)}

Classify the current market regime into ONE of these categories:

1. TRENDING_BULL: Consistent upward price movement (3+ days), rising volume, IV <60
2. TRENDING_BEAR: Consistent downward movement (3+ days), increasing put OI
3. SIDEWAYS: Price range <1.5% over 5 days, low IV (<40), stable volume
4. HIGH_VOLATILITY: IV spike >20%, large intraday moves (>2%), elevated volume

Respond ONLY with this JSON structure:
{{
  "classification": "TRENDING_BULL|TRENDING_BEAR|SIDEWAYS|HIGH_VOLATILITY",
  "confidence": 0.0 to 1.0,
  "indicators": {{
    "trend_days": int,
    "iv_spike_pct": float,
    "price_range_pct": float
  }},
  "rationale": "Brief explanation of why this classification was chosen"
}}
"""
```

---

## Dependencies

**Inputs**:
- `MarketDataSnapshot` (from data-model.md)
- Historical data from Kite Connect API (fetched by Position Monitor or separate utility)

**Outputs**:
- `MarketRegime` (from data-model.md)

**External APIs**:
- Anthropic Claude API for LLM reasoning
- LLM Usage Tracker for cost monitoring

---

## Configuration

```yaml
# config/settings.yaml
agents:
  market_research:
    cache_ttl_minutes: 30
    llm_model: "claude-sonnet-4"
    max_tokens: 2000
    temperature: 0.3
    historical_days_lookback: 5
    retry_attempts: 3
    retry_backoff_seconds: [1, 2, 4]
```

---

## Logging

```python
logger.info("Market regime analysis started", extra={
    "symbol": symbol,
    "spot_price": spot_price,
    "iv_percentile": iv_percentile
})

logger.info("Market regime identified", extra={
    "classification": regime.classification.value,
    "confidence": regime.confidence,
    "llm_tokens": llm_response.usage.total_tokens,
    "llm_cost_usd": calculated_cost,
    "cache_hit": is_cached
})
```

---

## Example Usage

```python
from agents.market_research import MarketResearchAgent
from utils.llm_tracker import LLMUsageTracker

tracker = LLMUsageTracker()
agent = MarketResearchAgent(llm_client=anthropic_client, tracker=tracker)

# Fetch current market data
current_data = kite_client.get_market_snapshot("NIFTY")
historical_data = kite_client.get_historical_data("NIFTY", days=5)

# Analyze regime
regime = agent.analyze_regime(current_data, historical_data)

print(f"Market Regime: {regime.classification.value}")
print(f"Confidence: {regime.confidence:.2f}")
print(f"Rationale: {regime.llm_rationale}")
```

---

## Performance Expectations

| Metric | Target | Actual (Estimated) |
|--------|--------|-------------------|
| Execution Time | <3 seconds | ~1.5 seconds |
| LLM Tokens | <3,000 | ~2,500 |
| Cost per Call | <$0.01 | ~$0.0075 |
| Cache Hit Rate | >50% | ~60% (30min cache) |
| Classification Accuracy | >80% | TBD (requires backtesting) |

---

## Contract Validation

This agent fulfills:
- **FR-004**: System MUST identify market regime based on spot price movement, IV levels, and volume patterns
- **Constitution III**: Multi-agent specialization with clear boundaries
- **Constitution V**: Operates during market hours only (enforced by orchestrator)
