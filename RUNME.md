# How to Run Calendar Spread Analysis

## ⚠️ CRITICAL: Never run `python main.py` directly!

The system requires FRESH market data from Kite MCP for EVERY execution. Running `main.py` directly will use stale cache data from the previous run, violating Constitutional requirement v1.6.0.

## Correct Workflow (MANDATORY)

**Ask an assistant with Kite MCP access:**
```
Run the calendar spread analysis with fresh market data
```

**What the assistant does:**
1. Fetch spot, historical candles, all net positions, option expiries and option quotes from Kite MCP in the same execution. Follow position pagination to completion and fetch quotes for both monthly legs across the strikes selected by the orchestrator.
2. Save the responses as the JSON bundle described below and run `scripts/run_prepared_analysis.py`. It validates the bundle, creates a temporary per-run cache and runs `main.py` with output in a new directory.
3. Each option IV is derived from its live LTP using European Black-Scholes, the configured risk-free rate and zero dividend yield. This is model-calculated IV, not a Kite-provided value or an IV percentile. Missing or stale quotes, stale last-trade timestamps, invalid prices or failed calculations abort the run.
4. If enabled, a successful run sends the configured daily summary email.

**Current limitations:** Position monitoring does not yet integrate verified live leg prices and IV. Any active NIFTY/BANKNIFTY option position causes analysis to abort rather than risk missing a calendar spread or using a fixed IV. Entry signals also abort because historical IV percentile is not yet available; calculated IV is not a substitute. Do not rely on the system for these analyses until those integrations are implemented.

### Input bundle

The assistant saves a JSON object in a private location. `fetched_at` is the timezone-aware time immediately **before** starting the MCP fetches; all fetches must belong to this execution and finish within five minutes. Preserve the exchange `timestamp` and `last_trade_time` from the quote responses. `positions_complete` is true only after all pages are retrieved, and `positions` contains net rows only.

```json
{
  "fetched_at": "2026-12-04T10:00:00+05:30",
  "positions_complete": true,
  "positions": [],
  "market_data": {"NSE:NIFTY 50": {"timestamp": "...", "last_price": 25000}},
  "historical": {"NSE:NIFTY 50": [{"date": "...", "close": 25000, "high": 25100, "low": 24900}]},
  "option_chains": {"NIFTY": {"expiries": ["2026-12-29", "2027-01-25"]}},
  "quotes": {"NFO:NIFTY26DEC25000CE": {"timestamp": "...", "last_trade_time": "...", "last_price": 400, "oi": 1000, "volume": 500}}
}
```

The example shows the shape only: a real run needs every required strike for both legs, not just one quote. Never use example data for analysis. Quotes must have positive LTP, OI and volume. A last trade older than five minutes is rejected even if the quote snapshot is newer.

```bash
python3 scripts/run_prepared_analysis.py --input /private/path/fetch.json --output-dir /private/path/new-analysis
```

The output directory must not already exist. The script does not fetch MCP data itself; an MCP-capable assistant must create the bundle. It preserves the repository's existing output and cache files. The generated run can still write normal logs and, when configured, send email.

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

**Cache is session-scoped**: Cache is acceptable ONLY within the same execution. Between executions, data must be fetched again.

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

An MCP-capable assistant fetches live data. The run can generate recommendations only if all required data and other dependencies are available.

## Outside Market Hours

The market-hours check skips analysis outside market hours.

## For Developers: Cache Location

- **Prepared run**: temporary per-run directory, removed after execution
- **Legacy direct run**: `data/mcp_cache/`
- **Max Age**: 5 minutes (300 seconds)
- **Prepared bundle timestamp format**: timezone-aware ISO 8601
