# Feature Specification: Calendar Spread Advisor System

**Feature Branch**: `001-calendar-spread-advisor`

**Created**: 2026-11-25

**Status**: Draft

**Input**: Multi-agent system for automated calendar spread options trading analysis that monitors market conditions, analyzes positions, recommends strike rates, and sends email alerts for adjustments.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - New Position Entry Signals (Priority: P1)

When I have no active calendar spread positions, the system analyzes current market conditions and suggests specific entry opportunities with exact strike rates, expiry dates, and entry rationale.

**Why this priority**: Core value proposition - helps identify trading opportunities when starting fresh or after closing all positions. This is the primary use case for entry-level decision support.

**Independent Test**: Can be fully tested by running the system with zero active positions during market hours and verifying that it generates specific, actionable entry recommendations with all required details (symbol, strikes, expiries, rationale).

**Acceptance Scenarios**:

1. **Given** no active positions exist and NIFTY IV percentile is below 50%, **When** system runs during market hours, **Then** system suggests 1-3 specific calendar spread opportunities with strike rates, expiries (front: 15-30 days monthly, back: 31-65 days monthly), option type (CE/PE), entry rationale, and risk/reward profile. Both legs MUST use monthly expiries (last Thursday of month) for maximum liquidity.
2. **Given** no active positions and market is highly volatile (IV spike >20%), **When** system analyzes market conditions, **Then** system either suggests no entry (with explanation) or suggests protective strategies appropriate for high volatility environment
3. **Given** no active positions and low liquidity in options chain, **When** system evaluates entry opportunities, **Then** system filters out illiquid strikes and only suggests strikes meeting minimum open interest and volume thresholds

---

### User Story 2 - Position Monitoring and Adjustment Alerts (Priority: P1)

When I have active calendar spread positions, the system continuously monitors them, calculates real-time Greeks and P&L, and alerts me when adjustment opportunities arise based on predefined triggers (profit targets, stop losses, spot movement, IV changes).

**Why this priority**: Essential risk management - prevents large losses and captures profits. Without this, the system cannot fulfill its core advisory function for existing positions.

**Independent Test**: Can be fully tested by creating mock positions, simulating market movements (spot price changes, IV spikes), and verifying that alerts are generated when triggers are hit with accurate position analysis and specific recommendations.

**Acceptance Scenarios**:

1. **Given** an active calendar spread position with 20% profit, **When** profit reaches 30% target, **Then** system sends "Warning" priority alert recommending profit-taking or position adjustment with current P&L details
2. **Given** an active position with -40% loss, **When** loss reaches -50% stop loss, **Then** system sends "Critical" priority alert recommending immediate exit with specific rationale
3. **Given** an active position, **When** spot price moves >2.5% from entry, **Then** system analyzes new Greeks, recalculates risk profile, and sends adjustment recommendation (roll, adjust strikes, or close)
4. **Given** multiple concurrent positions, **When** monitoring runs, **Then** each position is analyzed independently with separate alerts for each requiring action

---

### User Story 3 - Market Regime Analysis (Priority: P2)

Before suggesting entries or adjustments, the system analyzes current market conditions (spot price trend, IV levels, volume, open interest) to determine market regime (trending/sideways/volatile) and adjusts recommendations accordingly.

**Why this priority**: Improves recommendation quality - calendar spreads perform differently in various market conditions. This context makes entry/adjustment suggestions more intelligent.

**Independent Test**: Can be tested independently by feeding historical market data for known regimes (trending bull, sideways consolidation, high volatility crash) and verifying that system correctly identifies regime and adjusts recommendations.

**Acceptance Scenarios**:

1. **Given** NIFTY showing strong directional trend (3+ days of consistent movement), **When** system analyzes market regime, **Then** recommendations favor directional bias (CE spreads in uptrend, PE spreads in downtrend)
2. **Given** low volatility sideways market (IV percentile <30%, narrow range), **When** generating entry signals, **Then** system prioritizes ATM calendar spreads to capture time decay
3. **Given** sudden IV spike during intraday session, **When** monitoring existing positions, **Then** system flags IV spike risk and suggests defensive adjustments or profit-taking

---

### User Story 4 - Alert Deduplication and Email Notifications (Priority: P2)

The system sends ONE consolidated email per analysis run containing all recommendations, avoiding spam by maintaining state of previously sent alerts and suppressing duplicates within configurable time windows.

**Why this priority**: User experience - prevents alert fatigue. A single consolidated email is more practical than receiving multiple separate emails for each recommendation.

**Independent Test**: Can be tested by simulating repeated system runs with identical market conditions and positions, verifying that one consolidated email is sent (not multiple per recommendation) and subsequent identical alerts within the same day are suppressed.

**Acceptance Scenarios**:

1. **Given** system generates 3 entry recommendations in one analysis run, **When** alert engine processes them, **Then** ONE consolidated email is sent containing all 3 recommendations (not 3 separate emails)
2. **Given** a stop loss alert was sent at 10:30 AM, **When** system runs again at 10:45 AM with same stop loss condition, **Then** duplicate alert is suppressed (not re-sent)
3. **Given** a profit target alert was previously sent, **When** profit increases further (+5% more), **Then** updated alert is sent with new profit figure
4. **Given** new recommendations generated (not in alert history), **When** alert engine evaluates them, **Then** one email is sent immediately with all recommendations, position context, and actionable steps
5. **Given** daily summary email is enabled in config, **When** system runs with positions but no triggers met, **Then** ONE summary email is sent with current status (P&L, Greeks, market regime), visual indicators (green strip for profit ≥30%, red strip for loss ≤-50%), and comprehensive position overview

---

### User Story 5 - Scheduled Operation During Market Hours (Priority: P3)

The system runs automatically every 15 minutes only during NSE market hours (9:15 AM - 3:30 PM IST), respects Kite Connect API rate limits, and handles API failures gracefully without crashing.

**Why this priority**: Operational reliability - ensures system runs when needed and respects API constraints. Lower priority as it's infrastructure support, not core advisory logic.

**Independent Test**: Can be tested by configuring scheduler, verifying execution only within market hours, simulating API rate limit responses, and confirming graceful degradation (logging errors without crashes).

**Acceptance Scenarios**:

1. **Given** scheduler configured for 15-minute intervals, **When** current time is 11:00 AM IST on a trading day, **Then** system executes full pipeline (market research → position monitor → advisor → alerts)
2. **Given** current time is 8:00 AM IST (before market open), **When** scheduler checks execution conditions, **Then** system remains idle and does not make API calls
3. **Given** Kite API returns rate limit error (429), **When** system receives error, **Then** system implements exponential backoff, logs the error, and retries after appropriate delay
4. **Given** Kite API is completely unavailable, **When** system attempts to fetch data, **Then** system logs critical error, sends admin alert (if configured), and exits cleanly without crashing

---

### User Story 6 - Greeks Calculation and Risk Metrics (Priority: P3)

For each position, the system calculates real-time option Greeks (delta, theta, vega, gamma) and displays risk metrics to help evaluate position health and sensitivity to market changes.

**Why this priority**: Enhanced decision support - provides deeper insights for experienced traders. P3 as basic recommendations can function without detailed Greeks.

**Independent Test**: Can be tested by providing known option parameters (spot, strike, expiry, IV, risk-free rate), calculating Greeks, and comparing against standard Black-Scholes results for accuracy.

**Acceptance Scenarios**:

1. **Given** an active calendar spread position, **When** system calculates Greeks, **Then** individual Greeks for front and back legs are displayed, plus net position Greeks
2. **Given** position approaching expiry (front leg <7 days), **When** theta is calculated, **Then** accelerated time decay is reflected in recommendations (consider rolling or closing)
3. **Given** high vega position in low IV environment, **When** IV spike occurs, **Then** system highlights vega-driven P&L impact in alert

---

### Edge Cases

- What happens when market is closed on a trading holiday? System should detect non-trading day and remain idle without attempting API calls.
- How does system handle partial fills or complex multi-leg positions? Initially, system assumes atomic calendar spreads (both legs entered together); partial fills require manual reconciliation.
- What if Kite API credentials expire mid-session? System should detect authentication failure, log critical error, and alert user to refresh access token.
- How does system handle multiple positions in same underlying (e.g., 2 NIFTY calendar spreads at different strikes)? Each position is tracked independently with separate P&L and alerts.
- What happens when both profit target and spot movement trigger occur simultaneously? System prioritizes by alert level (Critical > Warning > Info) and includes both triggers in single alert.
- What if no suitable entry opportunities exist for extended period? System sends daily summary email stating "No entry signals today" with brief market conditions summary (optional, configurable).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST fetch current positions from Kite Connect API at start of each run
- **FR-002**: System MUST fetch real-time market data (spot price, option prices, volume, open interest) for monitored symbols (NIFTY, BANKNIFTY) from Kite Connect. When Kite does not provide IV, derive it from fresh option prices and label it as model-calculated; abort on stale inputs, invalid prices, or solver failure.
- **FR-003**: System MUST calculate option Greeks (delta, theta, vega, gamma) for each position leg using Black-Scholes model
- **FR-004**: System MUST identify market regime (trending/sideways/volatile) based on spot price movement, IV levels, and volume patterns
- **FR-005**: When no active positions exist, system MUST analyze market conditions and generate 0-3 specific calendar spread entry recommendations
- **FR-006**: Each entry recommendation MUST include: symbol, front leg strike and expiry, back leg strike and expiry, option type (CE/PE), entry rationale, expected risk/reward ratio, and suggested position size
- **FR-007**: Entry recommendations MUST only be generated when: IV percentile is in acceptable range, liquidity thresholds are met (minimum OI and volume), and risk/reward ratio exceeds 1:2
- **FR-008**: When active positions exist, system MUST calculate current P&L for each position
- **FR-009**: System MUST evaluate each position against adjustment triggers: profit target (30%), stop loss (-50%), spot movement (>2.5% from entry), IV spike (>20% increase)
- **FR-010**: When a trigger is hit, system MUST generate specific adjustment recommendation (take profit, exit position, roll strikes, adjust delta)
- **FR-011**: System MUST track multiple concurrent positions independently with separate analysis and recommendations per position
- **FR-012**: System MUST maintain alert history in file-based state (last_alerts.json) to prevent duplicate notifications
- **FR-013**: System MUST send email alerts only for new or materially changed recommendations (suppress duplicates within same trading day)
- **FR-014**: System MUST send ONE consolidated email per analysis run containing ALL recommendations (not separate emails per recommendation)
- **FR-015**: Email alerts MUST include: alert priority (Critical/Warning/Info), position details (strikes, expiry, current P&L), specific recommendation with rationale, and timestamp
- **FR-016**: Email alerts MUST NOT contain API keys, access tokens, or other sensitive credentials
- **FR-017**: System MUST run only during NSE market hours (9:15 AM - 3:30 PM IST, Monday-Friday, excluding holidays)
- **FR-018**: System MUST respect Kite Connect API rate limits and implement exponential backoff on rate limit errors
- **FR-019**: System MUST log each run with: start time, end time, duration, outcome (success/failure), actions taken, and any errors
- **FR-020**: System MUST log all API calls with: endpoint, timestamp, response time, and error details (if failure)
- **FR-021**: System MUST handle API failures gracefully: log error, retry with backoff where appropriate, and exit cleanly without crashing entire pipeline
- **FR-022**: System MUST store configuration in YAML files (entry/exit rules, alert thresholds, symbols, email settings)
- **FR-023**: System MUST validate configuration at startup and fail fast with clear error messages if configuration is invalid
- **FR-024**: System MUST NOT execute trades automatically - all recommendations are advisory only
- **FR-025**: System MUST load Kite API credentials from environment variables or secure configuration files (never hardcoded)

### Key Entities

- **Market Data Snapshot**: Current market state including spot price, IV percentile, volume, open interest, timestamp. Represents real-time market conditions at time of analysis.

- **Calendar Spread Position**: A paired options position with front leg (nearer expiry) and back leg (farther expiry), both at same strike. Includes entry date, entry price, current P&L, Greeks for each leg, and position status (active/closed).

- **Entry Recommendation**: A suggested new calendar spread opportunity including symbol, recommended strikes, expiries (front: 15-30 days, back: 31-65 days), option type (CE/PE), entry rationale, expected risk/reward, and position sizing. Generated when no positions exist and market conditions are favorable.

- **Adjustment Recommendation**: A suggested action for existing position (take profit, exit, roll, adjust) with specific rationale, trigger that fired (profit target, stop loss, spot movement, IV spike), current position metrics, and priority level.

- **Alert Record**: Historical record of sent alerts for deduplication, including alert content hash, timestamp, position identifier, recommendation type, and expiry date (when to purge from history).

- **Market Regime**: Classification of current market state (trending bull/bear, sideways consolidation, high volatility) derived from technical analysis of spot movement, IV levels, and volume patterns. Influences recommendation generation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: When no positions exist and favorable market conditions are present (IV <50 percentile, adequate liquidity), system generates at least 1 specific entry recommendation within 5 minutes of market open
- **SC-002**: When an active position hits a defined trigger (profit target, stop loss, spot movement >2.5%, IV spike >20%), system generates and sends alert within one monitoring cycle (5-15 minutes)
- **SC-003**: System maintains 99% uptime during market hours (runs successfully on 99 out of 100 scheduled executions)
- **SC-004**: Alert deduplication prevents >95% of duplicate alerts (same recommendation not re-sent within same trading day unless materially changed)
- **SC-005**: Each system run completes within 60 seconds from start to alert delivery (acceptable latency for 5-15 minute monitoring intervals)
- **SC-006**: Greeks calculation accuracy within 2% of industry-standard Black-Scholes calculators when tested against known option parameters
- **SC-007**: System gracefully handles API failures with 100% recovery (logs error, implements backoff, never crashes)
- **SC-008**: Zero instances of sensitive credentials (API keys, tokens) appearing in email alerts or logs
- **SC-009**: 100% of entry recommendations include all required fields (symbol, strikes, expiries, rationale, risk/reward, position size)
- **SC-010**: System correctly identifies market hours and trading holidays with 100% accuracy (no false starts on holidays, no missed runs during market hours)

## Assumptions

- Users have Kite MCP server configured in Claude Code (OAuth authentication, automatic session refresh)
- Users are familiar with calendar spread options strategy and understand terms like front/back leg, IV percentile, Greeks
- Monitored symbols (NIFTY, BANKNIFTY) have sufficient liquidity during market hours for meaningful analysis
- Email SMTP server is configured and accessible for sending alerts (Gmail, SendGrid, or custom SMTP)
- System runs in Claude Code environment with stable internet connectivity and reliable access to Kite MCP
- Users will manually execute recommended trades - system provides advisory only, no auto-execution
- Kite API pricing and historical data are accurate and provided by Kite in real-time or near-real-time
- Python 3.8+ runtime environment is available with necessary libraries (py_vollib for Greeks, PyYAML, SMTP client) - NOTE: kiteconnect SDK is NOT used, Kite MCP is used instead
- Entry timing ranges (front: 15-30 days, back: 31-65 days) and exit triggers (30% profit, -50% stop loss, etc.) are suitable starting defaults and can be adjusted via configuration
- Market hours (9:15 AM - 3:30 PM IST) are NSE standard and system will not need to handle extended trading hours
- Alert history (last_alerts.json) is purged daily at market close to prevent unbounded file growth
- Multiple concurrent positions are tracked in separate JSON records or config files, not in a database
- Risk-free rate for Greeks calculation defaults to current Indian government bond yield (configurable in YAML)

---

## Data Freshness Requirements *(added 2026-12-01)*

### Calculated implied volatility *(amended 2026-12-04)*

For each analyzed leg, compute IV from its fresh last traded price and spot using European Black-Scholes, the configured risk-free rate, calendar days to expiry, and a zero dividend-yield assumption. The result is model-derived, not a Kite-provided IV. Reject stale quote or last-trade timestamps, invalid option prices, and non-convergent solutions; never substitute a fixed IV. Calculated IV is not an IV percentile: historical IV percentile remains unavailable unless independently supplied.

### Strike Selection Algorithm

**For option chain fetching:**
1. Get spot price (e.g., 25,946.55)
2. Round to nearest 50 to find ATM (25,950)
3. Calculate range: ATM ± 500 points (25,450 to 26,450)
4. Generate strikes in 100-point steps (25450, 25550, 25650, ..., 26450)
5. Total: 11 strikes per expiry

**Example calculation**:
```
Spot: 25,946.55
ATM: round(25946.55 / 50) * 50 = 25,950
Lower bound: 25,950 - 500 = 25,450
Upper bound: 25,950 + 500 = 26,450
Strikes: [25450, 25550, 25650, 25750, 25850, 25950, 26050, 26150, 26250, 26350, 26450]
```

**Rationale**: 
- ±500 point range captures ~2% move in either direction (sufficient for calendar spread analysis)
- 100-point steps balance data volume vs coverage (too granular wastes API calls, too coarse misses optimal strikes)
- Consistent algorithm ensures cache hits across runs (Claude Code and Python orchestrator calculate same strikes)

**Cache Validation Impact**: 
- If Claude Code fetches different strikes than orchestrator expects → cache miss → system aborts
- Strike list MUST be deterministic from spot price alone (no random sampling, no "close enough")
- Orchestrator and Claude Code must use IDENTICAL strike calculation logic

**Month Code Mapping** (for instrument symbol format `NFO:NIFTY{YY}{MONTH}{DD}{STRIKE}{CE/PE}`):
- December → `D`
- January → `N`
- February → `F`
- March → `M`
- April → `A`
- May → `Y`
- June → `U`
- July → `L`
- August → `G`
- September → `S`
- October → `O`
- November → `Z`

**Example instrument symbols**:
- `NFO:NIFTY26D2225950CE` = NIFTY, 2026, December (D), 22nd, 25950 strike, Call
- `NFO:NIFTY27N2526000PE` = NIFTY, 2027, January (N), 25th, 26000 strike, Put

### Expiry Selection Algorithm *(added 2026-12-02)*

**Data Source**: Kite MCP `option_chain` API provides list of all available expiries for the underlying.

**Monthly vs Weekly Identification**:
- Call `mcp__kite__market` with `mode=option_chain` and `underlying=NIFTY` (without specifying expiry)
- Response includes array of all expiry dates: `["2026-12-08", "2026-12-15", "2026-12-22", "2026-12-29", "2027-01-05", "2027-01-25", ...]`
- **Monthly expiries** are the LAST expiry date of each calendar month
- **Weekly expiries** are all other expiry dates within the month

**Last-of-Month Logic** (simple and robust):
```python
from collections import defaultdict

by_month = defaultdict(list)
for exp in expiries:
    month_key = (exp.year, exp.month)
    by_month[month_key].append(exp)

monthly_expiries = []
for month_key in sorted(by_month.keys()):
    last_expiry = max(by_month[month_key])  # Last expiry of the month
    monthly_expiries.append(last_expiry)
```

**Why this approach is correct**: NSE's monthly expiries are the last Thursday of each month (or adjusted for holidays). When NSE runs both weekly AND monthly expiries simultaneously, gap-based analysis fails because weekly expiries can continue past month boundaries. Example:
- Expiries: Dec 8, 15, 22, **29**, Jan 5, **25**
- Dec 29 is last expiry of December → monthly
- Jan 5 is NOT last expiry of January → weekly
- Jan 25 is last expiry of January → monthly
- Gap-based would fail: Dec 29 → Jan 5 is only 7 days, not 20+

**Selection Criteria** (per Constitution v1.7.0):
- **Front leg**: Select first monthly expiry in 15-30 day range from today
- **Back leg**: Select first monthly expiry in 31-65 day range from today
- **Both legs MUST be monthly expiries** - weekly expiries are not permitted

**Example for Dec 2, 2026**:
```
Available: Dec 8, Dec 15, Dec 22, Dec 29, Jan 25, Feb 23...
Monthly: Dec 29 (27 days), Jan 25 (54 days), Feb 23 (83 days)...
Front leg selected: Dec 29 (within 15-30 range) ✓
Back leg selected: Jan 25 (within 31-65 range) ✓
```

**Symbol Format** (monthly expiries use month name, not week code):
- Weekly: `NFO:NIFTY26D2226000CE` (YY + MonthCode + DD + Strike + Type)
- Monthly: `NFO:NIFTY27JAN26000CE` (YY + MONTHNAME + Strike + Type)

**Month names for monthly symbols**: JAN, FEB, MAR, APR, MAY, JUN, JUL, AUG, SEP, OCT, NOV, DEC

**Edge Cases**:
- If no monthly expiry exists in 15-30 day range, system MUST abort entry signal generation with clear error message
- If no monthly expiry exists in 31-65 day range, system MUST abort entry signal generation
- Both conditions must be met for ANY entry recommendations to be generated

---

### Cache Invalidation for Fresh Executions

**Constitutional Requirement**: Each fresh execution MUST fetch live data from Kite MCP, not read stale cache.

**Implementation Details**:

1. **Cache Directory**: `data/mcp_cache/`
   - `market_data.json` - Spot prices, OHLC
   - `quotes.json` - Option quotes with OI, Volume, LTP, and source timestamps; IV is calculated from those prices
   - `positions.json` - Current positions
   - `historical_*.json` - Historical OHLC data

2. **Cache Validity**:
   - **Maximum age**: 5 minutes (300 seconds)
   - **Timestamp format**: ISO 8601 without timezone (`2026-12-01T12:24:12`)
   - **Validation**: `kite_mcp_client._read_cache()` MUST check age and log warning if >300s

3. **Fresh Execution Workflow**:
   ```
   User invokes: "Run calendar spread analysis"
   
   Step 1: Claude Code fetches LIVE data
     - Call mcp__kite__market(mode=quote) for NSE:NIFTY 50
     - Call mcp__kite__market(mode=quote) for option strikes
     - Write to data/mcp_cache/*.json with current timestamp
   
   Step 2: Python main.py runs
     - Reads from cache (now fresh, <5 seconds old)
     - Validates data has real OI/Volume (not zeros)
     - Generates recommendations
   
   Step 3: Next execution (minutes/hours later)
     - Repeats from Step 1 (no cache reuse across executions)
   ```

4. **Cache Rejection Criteria** (orchestrator must check):
   - Age > 300 seconds → Reject, fetch fresh
   - Missing `timestamp` field → Reject
   - OI/Volume all zeros → Reject (fake data)
   - Empty quotes for requested instruments → Reject

5. **Implementation in orchestrator.py**:
   ```python
   # Before generating recommendations:
   if not self._validate_cache_freshness():
       self.logger.error("❌ Cache too old, fetch fresh data first")
       self.logger.error("❌ Run: Claude Code should fetch via MCP tools")
       return {}
   
   def _validate_cache_freshness(self) -> bool:
       """Check if cache is fresh enough (<5 min)."""
       cache_file = self.cache_dir / "market_data.json"
       if not cache_file.exists():
           return False
       
       with open(cache_file) as f:
           data = json.load(f)
           timestamp_str = data.get('timestamp')
           if not timestamp_str:
               return False
           
           cache_time = datetime.fromisoformat(timestamp_str)
           age_seconds = (datetime.now() - cache_time).total_seconds()
           
           if age_seconds > 300:
               self.logger.warning(f"Cache is {age_seconds:.0f}s old (max: 300s)")
               return False
       
       return True
   ```

6. **RUNME.md Workflow**:
   - Document correct invocation pattern
   - User must ask Claude Code to run analysis
   - Claude Code fetches data → caches → runs main.py
   - Direct `python main.py` is incorrect (uses stale cache)

**Testing**:
- Run system twice, 10 minutes apart
- Second run MUST fetch fresh data, not use 10-minute-old cache
- Logs should show "Fetched fresh data" not "Using cache from 600s ago"

**Rationale**: Market conditions change rapidly. OI/Volume/prices from 30 minutes ago can be drastically different. Recommendations based on stale data could suggest illiquid strikes or outdated prices, leading to poor execution and financial loss.


### Position Monitoring with Fresh Data

**Requirement**: Position monitoring MUST fetch live prices, not use stale cache.

**Why**: 
- P&L calculation requires CURRENT option prices (LTP)
- Greeks (delta, theta, vega, gamma) depend on current spot price and IV
- Exit triggers (30% profit, -50% stop loss) must use LIVE prices
- Outdated prices → false P&L → missed adjustment opportunities or false alarms

**Operations requiring fresh data**:
1. **P&L Calculation**: Current option LTP vs entry price
2. **Greeks Analysis**: Current spot, IV, time to expiry
3. **Exit Trigger Evaluation**: Current P&L vs thresholds (30%, -50%)
4. **Adjustment Recommendations**: Current strike prices, IV for roll opportunities
5. **Position Valuation**: Mark-to-market with current prices

**Implementation**:
```python
# In position_monitor.py - before analyzing positions:
def analyze_positions(self, positions: List[Dict]) -> List[Dict]:
    # Fetch fresh quotes for ALL position instruments
    instruments = []
    for pos in positions:
        instruments.append(pos['front_instrument'])  # e.g., NFO:NIFTY26D2226000CE
        instruments.append(pos['back_instrument'])   # e.g., NFO:NIFTY27N2526000CE
    
    # Claude Code must have fetched these already
    quotes = self.kite_client.get_quote(instruments)
    
    # Validate quotes are fresh and real
    if not quotes or len(quotes) == 0:
        self.logger.error("❌ No fresh quotes for position monitoring")
        return []
    
    # Calculate P&L with CURRENT prices
    for pos in positions:
        front_ltp = quotes[pos['front_instrument']]['last_price']
        back_ltp = quotes[pos['back_instrument']]['last_price']
        
        current_value = (back_ltp - front_ltp) * pos['lot_size'] * pos['lots']
        entry_value = pos['entry_net_debit']
        pnl = current_value - entry_value
        pnl_pct = (pnl / entry_value) * 100
        
        # Check triggers with CURRENT P&L
        if pnl_pct >= 30:
            # Profit target hit
        elif pnl_pct <= -50:
            # Stop loss hit
```

**Testing**:
- Create mock position with known entry prices
- Fetch LIVE quotes (prices will differ from entry)
- Calculate P&L - should reflect CURRENT market value
- Run again 5 minutes later - P&L should change (prices moved)
- If P&L doesn't change → using stale cache (BUG)

---

## Implementation Lessons Learned

### Strike Rounding for NIFTY Options
**Issue**: NIFTY options trade at 100-point intervals (25200, 25300, 25400), not 50-point intervals. Rounding to nearest 50 generated non-existent strikes (25150, 25250) that had no market data.

**Fix**: `orchestrator.py:314` changed from:
```python
strike = round((spot + offset) / 50) * 50  # WRONG for NIFTY
```
to:
```python
strike = round((spot + offset) / 100) * 100  # Correct for NIFTY
```

**Note**: BANKNIFTY also uses 100-point intervals. Weekly options follow same spacing.

### Position Identification Implementation
**Pattern**: NIFTY option symbols follow format: `NIFTY{YY}{MONTH}{STRIKE}{CE|PE}`
- Monthly expiry: `NIFTY26DEC25600CE` (year=26, month=DEC, strike=25600, type=CE)
- Weekly expiry: `NIFTY26D2225600CE` (year=26, month code=D for Dec, day=22, strike=25600)

**Calendar Spread Detection Logic**:
1. Parse all position symbols to extract: underlying, strike, option_type, expiry_date
2. Group by `(underlying, strike, option_type)` 
3. Within each group, sort by expiry date
4. Look for pattern: `short quantity (negative)` on front expiry + `long quantity (positive)` on back expiry
5. Quantities must match in absolute value (e.g., -260 front, +260 back)

**Implementation**: `position_monitor.py:119-250` - Full regex parsing and calendar spread matching

### Data Model Field Reference
When constructing position objects, use correct field names:

**PositionLeg** signature:
```python
PositionLeg(
    option_type: OptionType,      # OptionType.CE or OptionType.PE
    strike: float,
    expiry_date: date,
    quantity: int,
    entry_price: float,
    current_price: float,
    greeks: Dict[str, float],     # Empty dict initially, updated later
    leg_type: LegType             # LegType.FRONT or LegType.BACK (NOT SHORT/LONG)
)
```

**CalendarSpreadPosition** signature:
```python
CalendarSpreadPosition(
    position_id: str,
    symbol: str,
    front_leg: PositionLeg,
    back_leg: PositionLeg,
    entry_date: date,
    entry_spot: float
)
# Note: total_pnl, pnl_percentage, net_greeks are @property fields (calculated, not set)
```

### Cache Format Requirements
Kite MCP client expects structured cache format:
```json
{
  "data": {
    "expiries": ["2026-12-29", "2027-01-25"],
    "strikes": [...],
    "spot": 25670
  },
  "timestamp": "2026-12-02T16:44:00+05:30"
}
```

NOT just raw data arrays. The `_read_cache()` method looks for `cache['data']` key.

### Integration Testing Pattern
**Anti-pattern**: Stub methods can hide integration failures. Example from this session:
1. `PositionMonitorAgent._identify_calendar_spreads()` was implemented and tested standalone ✅
2. But `orchestrator.py` never called it - had its own stub returning `[]` ❌
3. System showed "0 positions" even though user had active position
4. Logs looked correct: "✅ Found 0 calendar spread positions"

**Prevention**:
- After implementing any agent method, grep for where it's called in orchestrator
- If orchestrator has duplicate stub method, remove it and use agent's implementation
- End-to-end test with real user data, not just unit tests
- Trust but verify: "0 positions" should trigger question "Is that actually true?"

