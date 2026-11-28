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

1. **Given** no active positions exist and NIFTY IV percentile is below 50%, **When** system runs during market hours, **Then** system suggests 1-3 specific calendar spread opportunities with strike rates, expiries (front: 15-30 days, back: 31-65 days), option type (CE/PE), entry rationale, and risk/reward profile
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

The system sends email alerts only for new or changed recommendations, avoiding spam by maintaining state of previously sent alerts and suppressing duplicates within configurable time windows.

**Why this priority**: User experience - prevents alert fatigue. Without deduplication, users would receive repetitive emails every 5-15 minutes for the same recommendation.

**Independent Test**: Can be tested by simulating repeated system runs with identical market conditions and positions, verifying that the first alert is sent but subsequent identical alerts within the same day are suppressed.

**Acceptance Scenarios**:

1. **Given** a stop loss alert was sent at 10:30 AM, **When** system runs again at 10:45 AM with same stop loss condition, **Then** duplicate alert is suppressed (not re-sent)
2. **Given** a profit target alert was previously sent, **When** profit increases further (+5% more), **Then** updated alert is sent with new profit figure
3. **Given** a new recommendation generated (not in alert history), **When** alert engine evaluates it, **Then** email is sent immediately with position context, specific recommendation, and actionable steps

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
- **FR-002**: System MUST fetch real-time market data (spot price, IV, volume, open interest) for monitored symbols (NIFTY, BANKNIFTY) from Kite Connect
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
- **FR-014**: Email alerts MUST include: alert priority (Critical/Warning/Info), position details (strikes, expiry, current P&L), specific recommendation with rationale, and timestamp
- **FR-015**: Email alerts MUST NOT contain API keys, access tokens, or other sensitive credentials
- **FR-016**: System MUST run only during NSE market hours (9:15 AM - 3:30 PM IST, Monday-Friday, excluding holidays)
- **FR-017**: System MUST respect Kite Connect API rate limits and implement exponential backoff on rate limit errors
- **FR-018**: System MUST log each run with: start time, end time, duration, outcome (success/failure), actions taken, and any errors
- **FR-019**: System MUST log all API calls with: endpoint, timestamp, response time, and error details (if failure)
- **FR-020**: System MUST handle API failures gracefully: log error, retry with backoff where appropriate, and exit cleanly without crashing entire pipeline
- **FR-021**: System MUST store configuration in YAML files (entry/exit rules, alert thresholds, symbols, email settings)
- **FR-022**: System MUST validate configuration at startup and fail fast with clear error messages if configuration is invalid
- **FR-023**: System MUST NOT execute trades automatically - all recommendations are advisory only
- **FR-024**: System MUST load Kite API credentials from environment variables or secure configuration files (never hardcoded)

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
