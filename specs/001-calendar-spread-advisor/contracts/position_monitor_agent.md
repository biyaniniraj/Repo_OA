# Position Monitor Agent Contract

**Agent**: Position Monitor Agent  
**Responsibility**: Fetch positions, calculate Greeks and P&L, detect triggers  
**Type**: Deterministic (no LLM)  
**Priority**: High (runs every session)

---

## Interface

### Method: `fetch_and_analyze_positions`

**Inputs**:
```python
def fetch_and_analyze_positions(
    current_market_data: Dict[str, MarketDataSnapshot]  # Keyed by symbol
) -> List[CalendarSpreadPosition]
```

**Outputs**:
```python
List[CalendarSpreadPosition]  # With updated Greeks, P&L, current prices
```

**Behavior**:
1. Fetch current positions from Kite Connect API (`kite.positions()`)
2. Filter for calendar spreads (paired positions at same strike)
3. For each position:
   - Fetch current option prices (`kite.quote()`)
   - Calculate Greeks using py_vollib
   - Calculate P&L
   - Update position status
4. Return list of active positions with computed metrics

**Success Criteria**:
- Greeks accuracy within 2% of standard calculators (SC-006)
- Execution time <10 seconds
- Handles API failures gracefully (SC-007)
- Zero crashes on malformed data

---

### Method: `detect_triggers`

**Inputs**:
```python
def detect_triggers(
    position: CalendarSpreadPosition,
    current_spot: float
) -> List[str]  # List of triggered conditions
```

**Outputs**:
```python
["profit_target", "spot_movement", ...]  # Empty list if no triggers
```

**Behavior**:
- Check profit target: P&L% ≥ 30%
- Check stop loss: P&L% ≤ -50%
- Check spot movement: |current_spot - entry_spot| / entry_spot > 2.5%
- Check IV spike: current_iv / entry_iv > 1.20
- Return list of all triggered conditions

**Success Criteria**:
- 100% accurate trigger detection
- No false positives/negatives
- Execution time <100ms per position

---

## Greeks Calculation

```python
def calculate_greeks(
    option_type: OptionType,
    spot: float,
    strike: float,
    expiry_date: date,
    iv: float,
    risk_free_rate: float = 0.07  # 7% default for India
) -> Dict[str, float]:
    """Calculate Black-Scholes Greeks using py_vollib"""
    
    t = (expiry_date - date.today()).days / 365.0  # Time to expiry in years
    flag = 'c' if option_type == OptionType.CE else 'p'
    
    return {
        'delta': delta(flag, spot, strike, t, risk_free_rate, iv),
        'theta': theta(flag, spot, strike, t, risk_free_rate, iv),
        'vega': vega(flag, spot, strike, t, risk_free_rate, iv),
        'gamma': gamma(flag, spot, strike, t, risk_free_rate, iv)
    }
```

---

## Configuration

```yaml
agents:
  position_monitor:
    api_timeout_seconds: 10
    greeks_risk_free_rate: 0.07  # Indian govt bond yield
    max_retries: 3
    
triggers:
  profit_target_pct: 30.0
  stop_loss_pct: -50.0
  spot_move_threshold_pct: 2.5
  iv_spike_threshold_pct: 20.0
```

---

## Logging

```python
logger.info("Fetching positions from Kite", extra={"timestamp": now()})
logger.info("Positions analyzed", extra={
    "total_positions": len(positions),
    "active_positions": len([p for p in positions if p.status == PositionStatus.ACTIVE]),
    "execution_time_ms": elapsed_ms
})

for position in positions:
    logger.debug("Position details", extra={
        "position_id": position.position_id,
        "pnl_pct": position.current_pnl_pct,
        "net_delta": position.net_greeks['delta'],
        "triggered": triggers
    })
```

---

## Error Handling

```python
try:
    positions = kite.positions()
except KiteException as e:
    if e.code == 429:  # Rate limit
        logger.warning("Rate limited, retrying with backoff")
        time.sleep(exponential_backoff(attempt))
        retry()
    elif e.code in [401, 403]:  # Auth error
        logger.critical("Kite auth failed - access token expired")
        send_admin_alert("Refresh Kite access token immediately")
        return []
    else:
        logger.error("Kite API error", extra={"error": str(e)})
        return []
```

---

## Contract Validation

Fulfills:
- **FR-001**: Fetch positions from Kite Connect
- **FR-003**: Calculate Greeks using Black-Scholes
- **FR-008**: Calculate current P&L
- **FR-009**: Evaluate against adjustment triggers
- **FR-011**: Track multiple positions independently
- **FR-017**: Respect API rate limits
- **FR-020**: Handle API failures gracefully
