# Strategy Advisor Agent Contract

**Agent**: Strategy Advisor Agent  
**Responsibility**: Generate entry signals or adjustment recommendations  
**Type**: LLM-based reasoning  
**Priority**: High (runs every session)

---

## Interface

### Method: `generate_entry_signals` (when no positions)

**Inputs**:
```python
def generate_entry_signals(
    market_data: MarketDataSnapshot,
    regime: MarketRegime,
    options_chain: Dict[float, OptionQuote]  # Strike -> quote data
) -> List[Recommendation]
```

**Outputs**:
```python
List[Recommendation]  # 0-3 entry recommendations
```

**Behavior**:
1. Filter options chain by liquidity (OI > 1000, volume > 500)
2. Filter by IV percentile (<50 as per constitution)
3. Identify ATM strike and nearby strikes
4. Call LLM with:
   - Current market regime
   - Filtered options with pricing
   - IV levels
   - Risk-free rate
5. LLM selects 0-3 best calendar spread opportunities
6. Returns structured entry recommendations

**Success Criteria**:
- Generate at least 1 recommendation when conditions favorable (SC-001)
- All recommendations include required fields (SC-009)
- Risk/reward ratio >1:2 for all suggestions (FR-007)
- Execution time <5 seconds
- LLM tokens <4,500

---

### Method: `generate_adjustments` (when positions exist)

**Inputs**:
```python
def generate_adjustments(
    positions: List[CalendarSpreadPosition],
    triggers: Dict[str, List[str]],  # position_id -> triggered conditions
    market_data: Dict[str, MarketDataSnapshot],
    regime: MarketRegime
) -> List[Recommendation]
```

**Outputs**:
```python
List[Recommendation]  # 1 recommendation per triggered position
```

**Behavior**:
1. For each position with triggers:
   - Collect position metrics (P&L, Greeks, days held)
   - Identify what triggered (profit target, stop loss, spot move, IV spike)
   - Call LLM with position context + trigger
2. LLM determines specific action:
   - take_profit (if 30% profit)
   - exit_position (if -50% stop loss)
   - roll_strikes (if spot moved significantly)
   - close_early (if IV spike in high risk position)
3. LLM generates rationale explaining why
4. Return adjustment recommendations with priority level

**Success Criteria**:
- Generate recommendation within 1 monitoring cycle of trigger (SC-002)
- Include specific action + rationale (FR-010, FR-014)
- Assign correct priority: Critical (stop loss), Warning (profit target)
- Execution time <3 seconds per position
- LLM tokens <5,500 per call

---

## LLM Prompts

### Entry Signal Prompt
```python
ENTRY_PROMPT = f"""
You are advising on calendar spread options entries for {symbol}.

Market Context:
- Regime: {regime.classification.value} (confidence: {regime.confidence})
- Spot Price: ₹{spot_price}
- IV Percentile: {iv_percentile}
- {regime.llm_rationale}

Filtered Options (liquid strikes only):
{format_options_chain(options)}

Constitutional Requirements:
- Front leg: 1-30 days to expiry
- Back leg: 31-65 days to expiry
- Same strike for both legs
- Risk/reward ratio >1:2
- Entry only in favorable conditions

Suggest 0-3 calendar spread opportunities. For each:
1. Strike price
2. Front leg expiry
3. Back leg expiry
4. Option type (CE or PE)
5. Position size (lots)
6. Expected risk/reward ratio
7. Entry rationale (why this setup is favorable now)

Respond with JSON array of recommendations.
"""
```

### Adjustment Prompt
```python
ADJUSTMENT_PROMPT = f"""
You are advising on a calendar spread position requiring adjustment.

Position Details:
- Symbol: {symbol}
- Strike: {strike} {option_type}
- Entry Date: {entry_date}
- Days Held: {days_held}
- Current P&L: {pnl_pct}%
- Net Greeks: Delta={delta}, Theta={theta}, Vega={vega}

Triggered Condition: {triggers}
- Spot at Entry: ₹{entry_spot}
- Current Spot: ₹{current_spot}
- Spot Move: {spot_move_pct}%

Market Context:
- Current Regime: {regime.classification.value}

Recommend ONE specific action:
- take_profit: Close position and lock in gains
- exit_position: Close due to stop loss or risk
- roll_strikes: Adjust strikes to new ATM
- close_early: Exit before expiry due to risk

Provide:
1. Recommended action
2. Priority (CRITICAL/WARNING/INFO)
3. Detailed rationale (why this action now)

Respond with JSON.
"""
```

---

## Configuration

```yaml
agents:
  strategy_advisor:
    llm_model: "claude-sonnet-4"
    max_tokens_entry: 3000
    max_tokens_adjustment: 2000
    temperature: 0.3
    
    entry_filters:
      min_open_interest: 1000
      min_volume: 500
      max_iv_percentile: 50
      min_risk_reward: 2.0
    
    max_recommendations_per_run: 3
```

---

## Logging

```python
logger.info("Generating entry signals", extra={
    "symbol": symbol,
    "regime": regime.classification.value,
    "filtered_strikes": len(filtered_options)
})

logger.info("Entry signals generated", extra={
    "recommendations_count": len(recommendations),
    "llm_tokens": usage.total_tokens,
    "llm_cost_usd": cost,
    "execution_time_ms": elapsed_ms
})

logger.info("Adjustment recommendation generated", extra={
    "position_id": position.position_id,
    "action": recommendation.action,
    "priority": recommendation.priority.value,
    "triggered_by": triggers
})
```

---

## Error Handling

```python
# If LLM returns malformed JSON
try:
    recommendations = json.loads(llm_response.content)
except JSONDecodeError:
    logger.error("LLM returned invalid JSON, using fallback")
    recommendations = generate_fallback_recommendation(position, triggers)

# If LLM suggests invalid strike/expiry
for rec in recommendations:
    if not validate_recommendation(rec):
        logger.warning(f"Invalid recommendation filtered out: {rec}")
        continue
```

---

## Contract Validation

Fulfills:
- **FR-004**: Market regime influences recommendations
- **FR-005**: Generate 0-3 entry recommendations when no positions
- **FR-006**: Entry recs include all required fields
- **FR-007**: Only generate when liquidity/IV/RR criteria met
- **FR-010**: Generate specific adjustment when trigger hit
- **User Story 1**: Entry signals with rationale
- **User Story 2**: Adjustment recommendations
