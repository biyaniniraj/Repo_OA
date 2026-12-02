# How to Run Calendar Spread Analysis

## ⚠️ CRITICAL: Never run `python main.py` directly!

The system requires FRESH market data from Kite MCP for EVERY execution. Running `main.py` directly will use stale cache data from the previous run, violating Constitutional requirement v1.6.0.

## Correct Workflow (MANDATORY)

**Ask Claude Code:**
```
Run the calendar spread analysis with fresh market data
```

**What Claude Code does:**
1. ✅ Fetches LIVE spot price from Kite MCP (`mcp__kite__market` for NSE:NIFTY 50)
2. ✅ Fetches LIVE option quotes (OI, Volume, LTP, IV) for strikes around ATM
3. ✅ Fetches LIVE positions from Kite portfolio (if any exist)
4. ✅ Fetches LIVE quotes for position instruments (for P&L calculation)
5. ✅ Writes fresh data to `data/mcp_cache/*.json` with current timestamp
6. ✅ Runs `python main.py` (which now reads fresh <5s old cache)
7. ✅ System validates data is real (OI/Volume > 0)
8. ✅ Analyzes positions with CURRENT prices (accurate P&L, Greeks)
9. ✅ Generates entry recommendations (if no positions) OR adjustment alerts (if positions exist)
10. ✅ Sends email with recommendations/alerts

## Why This Workflow?

**Cache Prohibition (Constitution v1.6.0)**: Each fresh execution MUST fetch live data. Cache from a previous run (even 10 minutes old) is STALE and must be ignored. This applies to:
- **Entry recommendations**: OI, Volume, prices for strike selection
- **Position monitoring**: Current prices for P&L calculation
- **Greeks analysis**: Current spot, IV for risk metrics
- **Exit triggers**: Current P&L vs thresholds (30% profit, -50% stop loss)

**Position Monitoring Risk**: Using 10-minute-old prices can show:
- False P&L (position appears +20% when actually +5%)
- Missed stop loss trigger (price moved but cache didn't reflect it)
- False profit target alert (price spiked then dropped, but cache shows spike)

**Cache is session-scoped**: Cache is acceptable ONLY within the same execution (Steps 5-9 above). Between executions, cache MUST be invalidated.

## What Happens if You Run `python main.py` Directly?

```bash
# ❌ WRONG - Uses stale cache from previous run
$ python main.py

# System detects cache is old (e.g., 600 seconds)
# Logs: "Cache market_data.json is 600s old"
# Logs: "❌ NO REAL MARKET DATA AVAILABLE"
# Logs: "❌ CONSTITUTIONAL REQUIREMENT: Real OI, Volume, IV data is MANDATORY"
# Result: ABORTS, no recommendations, no email
```

This is BY DESIGN per Constitution v1.6.0 - the system will NOT generate recommendations with stale data.

## During Market Hours (9:15 AM - 3:30 PM IST)

Claude Code will fetch LIVE data from Kite and system will generate real recommendations based on current market conditions.

## Outside Market Hours

Kite MCP returns stale/empty data → System aborts → No recommendations.

## For Developers: Cache Location

- **Directory**: `data/mcp_cache/`
- **Files**: `market_data.json`, `quotes.json`, `positions.json`
- **Max Age**: 5 minutes (300 seconds)
- **Timestamp Format**: ISO 8601 without timezone (`2026-12-01T12:24:12`)

**To invalidate cache manually** (for testing):
```bash
rm -f data/mcp_cache/*.json
```

Then ask Claude Code to run analysis (will fetch fresh data).
