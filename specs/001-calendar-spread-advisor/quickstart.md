# Quickstart Validation Guide

**Feature**: Calendar Spread Advisor System  
**Purpose**: Runnable validation scenarios to prove the feature works end-to-end  
**Date**: 2026-11-27

---

## Prerequisites

### 1. Environment Setup

```bash
# Clone/navigate to project
cd OptionsAnalysis

# Install dependencies
pip install -r requirements.txt

# Set environment variables
# NOTE: KITE_* credentials NOT needed - using Kite MCP with OAuth
export ANTHROPIC_API_KEY="your_anthropic_key"
export SMTP_USER="your_email@gmail.com"
export SMTP_PASSWORD="your_app_password"
export ALERT_RECIPIENT="trader@example.com"
```

### 2. Configuration

```bash
# Create config files from templates
cp config/.env.example config/.env
cp config/settings.yaml.example config/settings.yaml
cp config/trading_rules.yaml.example config/trading_rules.yaml

# Edit config files with your preferences
vim config/settings.yaml
```

### 3. Validate Setup

```bash
# Run system validation
python3 main.py --validate

# Expected output:
# ✅ Python version: 3.8+
# ✅ All directories exist
# ✅ Environment variables set
# ✅ Dependencies installed
```

---

## Scenario 1: Entry Signal Generation (No Positions)

**Objective**: System generates calendar spread entry recommendations when no positions exist.

### Setup
```bash
# Ensure no active positions (or mock empty positions)
# Market should be open (9:15 AM - 3:30 PM IST)
```

### Run
```bash
python3 main.py

# Or for single test run:
python3 -m agents.orchestrator --mode test-entry-signals
```

### Expected Outcome

**Console Output**:
```
🚀 Starting Calendar Spread Advisor System...
📊 Fetching market data for NIFTY, BANKNIFTY...
✅ Market data fetched (2 symbols)

🔍 Analyzing market regime...
✅ Market regime identified: SIDEWAYS (confidence: 0.85)

📭 No active positions found
🎯 Generating entry signals...
✅ 2 entry recommendations generated

📧 Sending alerts...
✅ Email sent: [INFO] NIFTY Entry Opportunities

✅ System execution completed in 42 seconds
```

**Email Alert**:
```
Subject: [INFO] 📊 NIFTY & BANKNIFTY Entry Opportunities

Dear Trader,

ENTRY SIGNALS: 2 favorable calendar spread opportunities identified.

--- OPPORTUNITY 1: NIFTY ---
Strike: ₹22,000 CE
Front Leg: 2026-12-10 (15 days)
Back Leg: 2027-01-10 (45 days)
Position Size: 1 lot (50 qty)
Expected Risk/Reward: 1:2.5

Rationale: Market in SIDEWAYS regime with IV percentile at 35.
ATM strike offers optimal time decay capture. Low volatility
environment favors calendar spreads.

--- OPPORTUNITY 2: BANKNIFTY ---
Strike: ₹48,000 CE
Front Leg: 2026-12-12 (17 days)
Back Leg: 2027-01-09 (43 days)
Position Size: 1 lot (25 qty)
Expected Risk/Reward: 1:2.3

Rationale: Narrow price range over 5 days, low IV. Good entry
conditions for theta collection strategy.

Market Regime: SIDEWAYS (confidence: 0.85)
Alert Generated: 2026-11-27 10:15:32 IST
```

**Files Created**:
```
logs/run_2026-11-27_10-15-32.log
logs/llm_usage/2026-11-27.json (updated)
state/last_alerts.json (updated)
```

### Validation Checks
- [ ] System completed in <60 seconds (SC-005)
- [ ] At least 1 recommendation generated (SC-001)
- [ ] Email received with entry details
- [ ] All recommendations include: strike, expiries, rationale, risk/reward (SC-009)
- [ ] LLM usage logged correctly
- [ ] No errors in log file

---

## Scenario 2: Position Monitoring with Profit Target

**Objective**: System detects profit target hit and recommends profit-taking.

### Setup
```bash
# Create mock position or use real position with ~30% profit
# Or use test mode:
python3 -m tests.e2e.test_profit_target --run
```

### Expected Outcome

**Console Output**:
```
🚀 Starting Calendar Spread Advisor System...
📊 Fetching market data...
✅ Market data fetched

📈 Fetching current positions...
✅ 1 active position found

🔍 Analyzing positions...
✅ Position analyzed: NIFTY-22000CE (P&L: +32.5%)

⚠️  Trigger detected: profit_target (32.5% ≥ 30%)
🎯 Generating adjustment recommendation...
✅ Adjustment recommendation generated

📧 Sending alerts...
✅ Email sent: [WARNING] NIFTY Position - Profit Target Reached

✅ System execution completed in 38 seconds
```

**Email Alert**:
```
Subject: [WARNING] ⚠️ NIFTY Position - Profit Target Reached

Dear Trader,

POSITION ALERT: Profit target achieved on NIFTY 22000 CE calendar spread.

--- POSITION DETAILS ---
Entry Date: 2026-11-20
Current P&L: +32.5% (₹16,250 profit)
Days Held: 7
Net Delta: +0.08
Net Theta: -₹125/day
Current Spot: ₹21,950 (-0.2% from entry)

--- TRIGGERED CONDITION ---
Profit Target: Position has reached 30% profit threshold

--- RECOMMENDED ACTION ---
TAKE PROFIT - Close position and lock in gains.

Rationale: Target profit achieved in favorable timeframe (7 days).
Market regime remains SIDEWAYS but IV showing slight uptick which
could compress spread premium. Recommend booking profit now rather
than risk reversal.

--- NEXT STEPS ---
1. Close both legs at current market price
2. Realize ₹16,250 profit
3. Wait for next entry opportunity

Market Regime: SIDEWAYS (confidence: 0.78)
Alert Generated: 2026-11-27 11:30:45 IST
```

### Validation Checks
- [ ] Trigger detected correctly (profit ≥ 30%)
- [ ] Alert sent within one monitoring cycle (SC-002)
- [ ] Email has WARNING priority
- [ ] Recommendation includes specific action
- [ ] Alert logged to prevent duplicate

---

## Scenario 3: Stop Loss Alert (Critical)

**Objective**: System detects stop loss hit and sends critical alert.

### Setup
```bash
# Mock position with -51% loss or use test:
python3 -m tests.e2e.test_stop_loss --run
```

### Expected Outcome

**Email Alert**:
```
Subject: [CRITICAL] 🚨 NIFTY Position - STOP LOSS TRIGGERED

Dear Trader,

POSITION ALERT: Immediate action recommended for NIFTY 22000 CE calendar spread.

--- POSITION DETAILS ---
Entry Date: 2026-11-20
Current P&L: -51.2% (₹25,600 loss)
Days Held: 7
Current Spot: ₹22,580 (+2.6% from entry)

--- TRIGGERED CONDITION ---
Stop Loss: Position has exceeded -50% loss threshold

--- RECOMMENDED ACTION ---
EXIT POSITION immediately to prevent further losses.

Rationale: Position moved against us with spot breaking above resistance.
Market regime shifted to TRENDING_BULL, unfavorable for this calendar setup.
Cut losses now to preserve capital for better opportunities.

--- NEXT STEPS ---
1. Close both legs at market price immediately
2. Document exit for tax records
3. Review entry criteria

Market Regime: TRENDING_BULL (confidence: 0.82)
Alert Generated: 2026-11-27 10:30:15 IST
```

### Validation Checks
- [ ] CRITICAL priority assigned correctly
- [ ] Alert sent within 15 minutes of trigger
- [ ] Specific action (exit) recommended
- [ ] No credentials in email body (FR-015)

---

## Scenario 4: Alert Deduplication

**Objective**: Verify duplicate suppression within same trading day.

### Run
```bash
# Run system twice with same position state
python3 main.py  # First run - alert sent
sleep 900  # Wait 15 minutes
python3 main.py  # Second run - should suppress duplicate
```

### Expected Outcome

**First Run**:
```
✅ Email sent: [WARNING] NIFTY Position - Profit Target Reached
```

**Second Run**:
```
⏭️  Alert suppressed: exact_duplicate_today (NIFTY-22000CE-profit_target)
📧 0 alerts sent, 1 suppressed
```

### Validation Checks
- [ ] First alert sent successfully
- [ ] Second identical alert suppressed
- [ ] Suppression reason logged
- [ ] >95% suppression rate over time (SC-004)

---

## Scenario 5: Scheduled Operation

**Objective**: Verify system runs only during market hours.

### Setup
```bash
# Configure scheduler
# Option 1: APScheduler (for testing)
python3 -m agents.orchestrator --schedule

# Option 2: Cron (for production)
# Add to crontab:
# */15 9-15 * * 1-5 cd /path/to/OptionsAnalysis && python3 main.py
```

### Expected Outcome

**During Market Hours (9:15 AM - 3:30 PM IST)**:
```
🚀 Starting Calendar Spread Advisor System...
✅ Market hours confirmed: 10:30 AM IST
[... normal execution ...]
```

**Outside Market Hours (e.g., 8:00 AM)**:
```
⏸️  Outside market hours (current: 08:00 IST)
⏸️  Next run scheduled for: 09:15 IST
💤 System idle
```

**On Holiday**:
```
📅 NSE holiday detected: Diwali (2026-11-04)
⏸️  Skipping run
💤 System idle
```

### Validation Checks
- [ ] Runs every 15 minutes during market hours
- [ ] No runs outside 9:15 AM - 3:30 PM
- [ ] Respects NSE holiday calendar
- [ ] 99% uptime during market hours (SC-003)

---

## Scenario 6: Greeks Calculation Accuracy

**Objective**: Verify Greeks calculations match industry standards.

### Run
```bash
python3 -m tests.unit.test_greeks --validate
```

### Test Cases
```python
# Known test case from Black-Scholes calculator
test_cases = [
    {
        "spot": 22000,
        "strike": 22000,
        "expiry_days": 30,
        "iv": 0.20,
        "risk_free_rate": 0.07,
        "option_type": "CE",
        "expected_greeks": {
            "delta": 0.5543,
            "theta": -18.52,
            "vega": 85.23,
            "gamma": 0.00012
        }
    }
]
```

### Expected Outcome
```
✅ Delta accuracy: 0.5541 vs 0.5543 (0.04% error)
✅ Theta accuracy: -18.49 vs -18.52 (0.16% error)
✅ Vega accuracy: 85.18 vs 85.23 (0.06% error)
✅ Gamma accuracy: 0.00012 vs 0.00012 (0.00% error)

✅ All Greeks within 2% tolerance (SC-006)
```

---

## Scenario 7: LLM Usage Tracking

**Objective**: Verify token usage tracking and reporting.

### Run
```bash
# Run system normally
python3 main.py

# Then check usage report
python3 main.py --usage-report
```

### Expected Output
```
================================================================================
📊 LLM TOKEN USAGE REPORT
================================================================================

📅 Period: 2026-11-21 to 2026-11-27 (7 days)

📈 OVERALL TOTALS
  Total Sessions:        24
  Total Tokens:          185,400
  Total Cost:            $0.5562

🎯 BREAKDOWN BY TASK TYPE
  📌 Market Regime Analysis
     Calls:              24
     Total Tokens:       68,000
     Total Cost:         $0.2040

  📌 Entry Signal Generation
     Calls:              18
     Total Tokens:       72,900
     Total Cost:         $0.2187
```

### Validation Checks
- [ ] Usage tracked for each LLM call
- [ ] Daily log file created
- [ ] 7-day summary updated
- [ ] Costs match expected (~$0.56/day)

---

## Scenario 8: API Failure Recovery

**Objective**: Verify graceful handling of Kite API failures.

### Run
```bash
# Check Kite MCP session status
"Check kite session status"
# If expired, re-authenticate via Claude Desktop OAuth
```

### Expected Outcome
```
🚀 Starting Calendar Spread Advisor System...
📊 Fetching market data via Kite MCP...
❌ MCP session expired
🔄 Attempting automatic refresh...
✅ Session refreshed via OAuth

📧 Note: Kite MCP handles authentication automatically
     No manual token management required

✅ System exited gracefully (no crash)
```

### Validation Checks
- [ ] No system crash (SC-007)
- [ ] Error logged with full context
- [ ] Exponential backoff attempted
- [ ] Admin alert sent (if configured)
- [ ] Clean exit

---

## Performance Benchmarks

| Metric | Target | Expected | Validation Command |
|--------|--------|----------|-------------------|
| Full pipeline execution | <60s | ~40s | Time the main.py run |
| Market regime analysis | <3s | ~1.5s | Check LLM latency in logs |
| Position monitoring | <10s | ~5s | Measure Kite API + Greeks calc |
| Entry signal generation | <5s | ~3s | Check LLM latency |
| Alert processing | <5s | ~2s | Measure dedup + email send |
| System uptime | 99% | TBD | Monitor over 1 week |

---

## Daily Operation Checklist

### Morning (Before Market Open)
- [ ] Verify Kite access token is valid
- [ ] Check NSE holiday calendar
- [ ] Review overnight news/events
- [ ] Ensure system scheduler is running

### During Market Hours
- [ ] Monitor email alerts
- [ ] Check logs for errors (`tail -f logs/run_*.log`)
- [ ] Verify LLM costs within budget (`python3 main.py --usage-report`)

### End of Day
- [ ] Review all recommendations
- [ ] Check alert history purge (3:30 PM)
- [ ] Verify daily usage report generated
- [ ] Backup state files if desired

---

## Troubleshooting

### No Email Received
```bash
# Check SMTP config
python3 -c "from utils.email_sender import test_connection; test_connection()"

# Check email logs
grep "Email sent" logs/run_*.log
```

### Kite API Errors
```bash
# Test Kite connection
python3 -c "from utils.kite_client import test_connection; test_connection()"

# Check access token expiry
# Tokens expire daily - refresh at: https://kite.zerodha.com
```

### LLM Errors
```bash
# Test Anthropic API
python3 -c "from anthropic import Anthropic; Anthropic().messages.create(...)"

# Check API key
echo $ANTHROPIC_API_KEY
```

### High Costs
```bash
# View detailed usage
python3 main.py --usage-report --type daily

# Identify expensive operations
python3 main.py --usage-report | grep "Total Cost"
```

---

## Success Criteria Checklist

After running all scenarios, verify:

- [ ] SC-001: Entry recommendations generated when conditions favorable
- [ ] SC-002: Alerts sent within monitoring cycle of trigger
- [ ] SC-003: 99% uptime during market hours
- [ ] SC-004: >95% duplicate alert prevention
- [ ] SC-005: Execution time <60 seconds
- [ ] SC-006: Greeks accuracy within 2%
- [ ] SC-007: 100% graceful API failure recovery
- [ ] SC-008: Zero credential leaks in emails/logs
- [ ] SC-009: 100% of recommendations include required fields
- [ ] SC-010: 100% accurate market hours detection

---

## Next Steps

After successful validation:
1. Deploy to production environment
2. Monitor for 1 week with real trading
3. Tune thresholds based on results
4. Document any edge cases encountered
5. Iterate on LLM prompts for better recommendations

For issues or questions, refer to:
- Constitution: `.specify/memory/constitution.md`
- Specification: `specs/001-calendar-spread-advisor/spec.md`
- CLI Usage: `docs/CLI_USAGE.md`
