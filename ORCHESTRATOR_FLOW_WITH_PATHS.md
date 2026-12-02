# Orchestrator Call Flow with File Paths

## Complete Object Interaction Flow (With File System Paths)

```
┌─────────────────────────────────────────────────────────────────────┐
│                    USER INVOKES SYSTEM (CORRECT WAY)                 │
│          "Claude Code, run calendar spread analysis"                 │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 CLAUDE CODE FETCHES FRESH DATA                       │
│           ⚠️ CONSTITUTIONAL REQUIREMENT v1.6.0 ⚠️                    │
│                                                                      │
│    Constitution: /Users/niraj_biyani/Desktop/OptionsAnalysis/       │
│                  .specify/memory/constitution.md (Section VI)        │
│    Spec: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          specs/001-calendar-spread-advisor/spec.md                   │
│          (Strike Selection Algorithm, Cache Invalidation)            │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
        ▼                       ▼                       ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│ Fetch Spot Price │  │ Fetch Positions  │  │ Fetch Option     │
│ NSE:NIFTY 50     │  │ (if any exist)   │  │ Quotes           │
└────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
         │                     │                      │
         ▼                     ▼                      ▼
┌────────────────────────────────────────────────────────────────┐
│ MCP Tool: mcp__kite__market(mode=quote)                        │
│ Server: Kite MCP (configured in Claude Code)                   │
│ Returns: {last_price, volume, oi, iv, timestamp, ...}          │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────────────┐
│ STRIKE CALCULATION (see spec for algorithm)                    │
│ 1. Spot: <CURRENT_SPOT_PRICE>                                 │
│ 2. ATM: round(spot/50)*50                                      │
│ 3. Range: ATM ± 500 points                                     │
│ 4. Steps: 100-point increments                                 │
│ 5. Result: 11 strikes covering ±500 from ATM                   │
│                                                                │
│ Instrument format: NFO:NIFTY{YY}{MONTH}{DD}{STRIKE}{CE/PE}    │
│ Example: NFO:NIFTY26D2225950CE (NIFTY, Dec 22, 25950 Call)    │
│ Month codes in spec: D=Dec, N=Jan, F=Feb, M=Mar, etc.          │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────────────┐
│ CACHE FRESH DATA (< 5 seconds old)                             │
│                                                                │
│ Cache Directory: /Users/niraj_biyani/Desktop/OptionsAnalysis/  │
│                  data/mcp_cache/                                │
│                                                                │
│ Files created:                                                 │
│ - market_data.json (spot prices, OHLC)                         │
│ - quotes.json (option strikes with OI/Volume/LTP/IV)           │
│ - positions.json (current positions from portfolio)            │
│                                                                │
│ Each file includes ISO timestamp: "YYYY-MM-DDTHH:MM:SS"        │
│ Max age: 300 seconds (5 minutes)                               │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      NOW: python3 main.py                            │
│               (reads fresh cache < 5 seconds old)                    │
│                                                                      │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/main.py        │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                           main.py                                    │
│                       run_advisor()                                  │
│                                                                      │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/main.py        │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌═════════════════════════════════════════════════════════════════════┐
║                    ORCHESTRATOR INITIALIZATION                       ║
║                     orchestrator = Orchestrator()                    ║
║                                                                      ║
║ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  ║
║       agents/orchestrator.py                                         ║
╚═════════════════════════════════════════════════════════════════════╝
                                │
                ┌───────────────┼───────────────┐
                │               │               │
                ▼               ▼               ▼
    ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
    │ Create Agents   │ │ Create Utils    │ │   Load Config   │
    └────────┬────────┘ └────────┬────────┘ └────────┬────────┘
             │                   │                   │
             │                   │                   │
    ┌────────┴────────────────────────────────────────┴────────┐
    │                                                            │
    ▼                                                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│                  AGENTS CREATED (4 objects)                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│ 1. MarketResearchAgent                                               │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          agents/market_research.py                                   │
│    ├─ Anthropic client (anthropic library)                          │
│    ├─ LLMUsageTracker                                               │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/llm_tracker.py                                    │
│    │   Logs: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         logs/llm_usage/YYYY-MM-DD.json                          │
│    │         logs/llm_usage/usage_summary.json                       │
│    ├─ ConfigLoader                                                   │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/config_loader.py                                  │
│    └─ Cache storage (in-memory)                                     │
│                                                                      │
│ 2. StrategyAdvisorAgent                                              │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          agents/strategy_advisor.py                                  │
│    ├─ Anthropic client (anthropic library)                          │
│    ├─ LLMUsageTracker                                               │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/llm_tracker.py                                    │
│    ├─ ConfigLoader                                                   │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/config_loader.py                                  │
│    └─ Entry filters (from config)                                   │
│                                                                      │
│ 3. PositionMonitorAgent                                              │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          agents/position_monitor.py                                  │
│    ├─ KiteMCPClient (reads from cache)                              │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/kite_mcp_client.py                                │
│    ├─ GreeksCalculator                                              │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/greeks_calculator.py                              │
│    │   Library: py_vollib.black_scholes.greeks.analytical           │
│    └─ ConfigLoader                                                   │
│        File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│              utils/config_loader.py                                  │
│                                                                      │
│ 4. AlertEngineAgent                                                  │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          agents/alert_engine.py                                      │
│    ├─ Anthropic client (anthropic library)                          │
│    ├─ EmailSender                                                    │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/email_sender.py                                   │
│    │   Protocol: SMTP (smtplib)                                     │
│    ├─ LLMUsageTracker                                               │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/llm_tracker.py                                    │
│    └─ ConfigLoader                                                   │
│        File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│              utils/config_loader.py                                  │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    UTILITIES CREATED                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│ 1. MarketHoursChecker                                                │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          utils/market_hours.py                                       │
│    ├─ ConfigLoader                                                   │
│    │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│    │         utils/config_loader.py                                  │
│    └─ Holiday calendar                                              │
│        File: /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│              config/nse_holidays.yaml                                │
│                                                                      │
│ 2. KiteMCPClient (reads cache, NOT direct API)                       │
│    File: /Users/niraj_biyani/Desktop/OptionsAnalysis/               │
│          utils/kite_mcp_client.py                                    │
│    ├─ Cache Directory: data/mcp_cache/                              │
│    │   - market_data.json                                            │
│    │   - quotes.json                                                 │
│    │   - positions.json                                              │
│    ├─ Cache age validation (max 300s)                               │
│    └─ No direct MCP calls (Claude Code populates cache)             │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                   CONFIGURATION FILES LOADED                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│ 1. System Settings:                                                  │
│    /Users/niraj_biyani/Desktop/OptionsAnalysis/                     │
│    config/settings.yaml                                              │
│                                                                      │
│ 2. Trading Rules:                                                    │
│    /Users/niraj_biyani/Desktop/OptionsAnalysis/                     │
│    config/trading_rules.yaml                                         │
│                                                                      │
│ 3. NSE Holidays:                                                     │
│    /Users/niraj_biyani/Desktop/OptionsAnalysis/                     │
│    config/nse_holidays.yaml                                          │
│                                                                      │
│ 4. Environment Variables:                                            │
│    /Users/niraj_biyani/Desktop/OptionsAnalysis/                     │
│    config/.env                                                       │
│    (ANTHROPIC_API_KEY, SMTP credentials - NOT Kite, using MCP)      │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

═════════════════════════════════════════════════════════════════════
                        NOW CALL: orchestrator.run()
        File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
              agents/orchestrator.py (line 33)
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│                     STEP 0: PRE-CHECK                                │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ MarketHoursChecker    │
                    │  .should_run_now()    │
                    │                       │
                    │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                    │       utils/market_hours.py
                    └───────┬───────────────┘
                            │
                            ├─► Check current time (IST)
                            ├─► Check trading days (Mon-Fri)
                            ├─► Check NSE holidays from:
                            │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
                            │   config/nse_holidays.yaml
                            └─► Validate against market hours (9:15-15:30)
                            
                    ┌───────────────────────┐
                    │  Decision:            │
                    │  - Market Open? YES   │
                    │  - Continue...        │
                    └───────┬───────────────┘
                            │
                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│              STEP 1: READ MARKET DATA (from fresh cache)             │
│                self._fetch_market_data()                             │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/orchestrator.py (line 149)                              │
└─────────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┴───────────────┐
                ▼                               ▼
    ┌────────────────────────┐      ┌────────────────────────┐
    │ For symbol "NIFTY"     │      │ For symbol "BANKNIFTY" │
    └────────┬───────────────┘      └────────┬───────────────┘
             │                               │
             ▼                               ▼
    ┌────────────────────────┐      ┌────────────────────────┐
    │ KiteMCPClient          │      │ KiteMCPClient          │
    │  .get_market_snapshot()│      │  .get_market_snapshot()│
    │                        │      │                        │
    │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
    │       utils/kite_mcp_client.py
    └────────┬───────────────┘      └────────┬───────────────┘
             │                               │
             ├─► Read from cache:
             │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
             │   data/mcp_cache/market_data.json
             │   (Claude Code fetched <5 seconds ago)
             │   
             ├─► Validate cache age < 300 seconds
             │   If older → Log warning
             │   
             │   Returns: {last_price, volume, oi}
             │
             ▼
    ┌────────────────────────────────────────────────────────┐
    │ CREATE OBJECT: MarketDataSnapshot                      │
    │                                                        │
    │ Class: /Users/niraj_biyani/Desktop/OptionsAnalysis/   │
    │        models/market_data.py                           │
    ├────────────────────────────────────────────────────────┤
    │  - symbol: "NIFTY"                                     │
    │  - spot_price: <CURRENT_PRICE>                         │
    │  - iv_percentile: <CALCULATED_IV_PERCENTILE>           │
    │  - volume: <CURRENT_VOLUME>                            │
    │  - open_interest: <CURRENT_OI>                         │
    │  - timestamp: <CURRENT_TIMESTAMP>                      │
    └────────────────────────────────────────────────────────┘
                            │
                            ▼
                ┌─────────────────────────┐
                │ Returns: Dict           │
                │ {                       │
                │   "NIFTY": snapshot1,   │
                │   "BANKNIFTY": snapshot2│
                │ }                       │
                └───────────┬─────────────┘
                            │
                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│           STEP 2: READ HISTORICAL DATA (from cache)                  │
│              self._fetch_historical_data("NIFTY")                    │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/orchestrator.py (line 173)                              │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ KiteMCPClient         │
                    │ .get_historical_data()│
                    │                       │
                    │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                    │       utils/kite_mcp_client.py
                    └───────┬───────────────┘
                            │
                            ├─► Read from cache:
                            │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
                            │   data/mcp_cache/historical_*.json
                            │
                            ▼
                ┌─────────────────────────────┐
                │ Returns: List[Dict]         │
                │ [                           │
                │   {date, close, high, low}, │
                │   {date, close, high, low}, │
                │   ... (5 days)              │
                │ ]                           │
                └───────────┬─────────────────┘
                            │
                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│              STEP 3: ANALYZE MARKET REGIME                           │
│           market_research_agent.analyze_regime()                     │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/market_research.py                                      │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                ┌───────────────────────────────┐
                │ MarketResearchAgent           │
                │  .analyze_regime()            │
                │                               │
                │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                │       agents/market_research.py
                └───────┬───────────────────────┘
                        │
                        ├─► Check cache (30 min, in-memory)
                        │   Cache miss? Continue...
                        │
                        ├─► Build LLM prompt
                        │   (market data + historical)
                        │
                        ▼
            ┌─────────────────────────────┐
            │ Anthropic API               │
            │ client.messages.create()    │
            │                             │
            │ External: api.anthropic.com │
            │ Library: anthropic (pip)    │
            └─────┬───────────────────────┘
                  │
                  ├─► Model: claude-sonnet-4
                  ├─► Input tokens: ~2000
                  ├─► Output tokens: ~500
                  │
                  ▼
        ┌─────────────────────────────────┐
        │ LLMUsageTracker                 │
        │  .log_usage()                   │
        │                                 │
        │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │       utils/llm_tracker.py
        └─────┬───────────────────────────┘
              │
              ├─► Write to:
              │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
              │   logs/llm_usage/2026-11-27.json
              │
              ├─► Update:
              │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
              │   logs/llm_usage/usage_summary.json
              │
              ▼
    ┌────────────────────────────────────────┐
    │ Parse LLM Response (JSON)              │
    └────────┬───────────────────────────────┘
             │
             ▼
    ┌────────────────────────────────────────────────────────┐
    │ CREATE OBJECT: MarketRegime                            │
    │                                                        │
    │ Class: /Users/niraj_biyani/Desktop/OptionsAnalysis/   │
    │        models/market_data.py                           │
    ├────────────────────────────────────────────────────────┤
    │  - classification: RegimeClassification.SIDEWAYS       │
    │  - confidence: 0.85                                    │
    │  - indicators: {trend: "weak", volatility: "low"}      │
    │  - llm_rationale: "Market in consolidation..."         │
    │  - timestamp: 2026-11-27 10:30:15                      │
    └────────────────────────────────────────────────────────┘
                            │
                            ├─► Cache for 30 minutes (in-memory)
                            │
                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│           STEP 4: READ AND ANALYZE POSITIONS (from cache)            │
│         position_monitor_agent.fetch_and_analyze_positions()         │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/position_monitor.py                                     │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ KiteMCPClient         │
                    │  .get_positions()     │
                    │                       │
                    │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                    │       utils/kite_mcp_client.py
                    └───────┬───────────────┘
                            │
                            ├─► Read from cache:
                            │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
                            │   data/mcp_cache/positions.json
                            │   (Claude Code fetched LIVE positions <5s ago)
                            │   Returns: [{tradingsymbol, quantity, ...}]
                            │
                            ├─► If positions exist: Fetch LIVE quotes for
                            │   position instruments (for P&L calculation)
                            │   Read from: data/mcp_cache/quotes.json
                            │   
                            ├─► ⚠️ CRITICAL: Use CURRENT prices for P&L
                            │   (not stale cache from previous runs)
                            │
                            ▼
                    ┌───────────────────────┐
                    │ self._identify_       │
                    │  calendar_spreads()   │
                    │ (TODO: returns [])    │
                    │                       │
                    │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                    │       agents/orchestrator.py (line 185)
                    └───────┬───────────────┘
                            │
                            ▼
                ┌─────────────────────────┐
                │ Decision Point:         │
                │ calendar_positions == []│
                │ (empty list)            │
                └───────┬────────┬────────┘
                        │        │
            No Positions│        │Has Positions
                        │        │
                        ▼        ▼

┌─────────────────────────────┐  ┌─────────────────────────────┐
│   PATH A: NO POSITIONS      │  │   PATH B: HAS POSITIONS     │
│   Generate Entry Signals    │  │   Monitor & Adjust          │
└─────────────────────────────┘  └─────────────────────────────┘

═════════════════════════════════════════════════════════════════════
                            PATH A: NO POSITIONS
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│          STEP 5A: GENERATE ENTRY SIGNALS                             │
│         strategy_advisor_agent.generate_entry_signals()              │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/strategy_advisor.py (line 30)                           │
└─────────────────────────────────────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
        ▼                       ▼                       ▼
   For NIFTY              For BANKNIFTY         (more symbols...)
        │                       │
        ▼                       │
┌───────────────────────┐       │
│ self._fetch_          │       │
│  options_chain()      │       │
│                       │       │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       agents/orchestrator.py (line 194)
└───────┬───────────────┘       │
        │                       │
        ├─► Calculate strikes using algorithm:
        │   spot → ATM → ±500 range → 100-point steps
        │   Result: 11 strikes (ATM-500, ATM-400, ..., ATM+500)
        │   
        │   Algorithm documented in:
        │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │   specs/001-calendar-spread-advisor/spec.md
        │
        ├─► KiteMCPClient.get_quote(instruments)
        │   Read from: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │                data/mcp_cache/quotes.json
        │   
        │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │         utils/kite_mcp_client.py
        │   
        ├─► Validate: strikes match what Claude Code cached
        │   If mismatch → ABORT with error
        │
        ├─► Validate: real OI/Volume (not zeros)
        │   If all zeros → ABORT (fake data)
        │
        ▼                       │
┌─────────────────────────────────────┐
│ Returns: Dict[float, Dict]          │
│ {                                   │
│   <STRIKE_1>: {oi:<OI>, volume:<V>},│
│   <STRIKE_2>: {oi:<OI>, volume:<V>},│
│   ...  (11 strikes total)           │
│ }                                   │
└───────┬─────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ StrategyAdvisorAgent                │
│  ._filter_options_by_liquidity()    │
│                                     │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       agents/strategy_advisor.py (line 84)
└───────┬─────────────────────────────┘
        │
        ├─► Filter: OI > min_threshold
        ├─► Filter: Volume > min_threshold
        │   Only liquid strikes pass
        │
        ├─► Filters from config:
        │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │   config/settings.yaml
        │
        ▼
┌─────────────────────────────────────┐
│ Build LLM prompt                    │
│  - Market regime: <DETECTED_REGIME> │
│  - Filtered options                 │
│  - Constitutional requirements      │
│                                     │
│ Method: ._build_entry_prompt()     │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       agents/strategy_advisor.py (line 100)
└───────┬─────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ Anthropic API                       │
│ client.messages.create()            │
│                                     │
│ External: api.anthropic.com         │
│ Method: ._call_llm()                │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       agents/strategy_advisor.py (line 165)
└───────┬─────────────────────────────┘
        │
        ├─► Model: claude-sonnet-4
        ├─► Input tokens: ~3000
        ├─► Output tokens: ~800
        │
        ▼
┌─────────────────────────────────────┐
│ LLMUsageTracker                     │
│  .log_usage()                       │
│                                     │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       utils/llm_tracker.py
└───────┬─────────────────────────────┘
        │
        ├─► Write to:
        │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │   logs/llm_usage/2026-11-27.json
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Parse LLM Response                                      │
│ {                                                       │
│   "recommendations": [                                  │
│     {strike: <STRIKE>, option_type: "CE/PE", ...}      │
│   ]                                                     │
│ }                                                       │
│                                                         │
│ Method: ._parse_entry_response()                       │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/     │
│       agents/strategy_advisor.py (line 183)             │
└───────┬─────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ CREATE OBJECTS: Recommendation (1-3 objects)            │
│                                                         │
│ Classes from:                                           │
│ /Users/niraj_biyani/Desktop/OptionsAnalysis/           │
│ models/recommendation.py                                │
├─────────────────────────────────────────────────────────┤
│ For each recommendation:                                │
│                                                         │
│ 1. CREATE: SuggestedEntry object                       │
│    ├─ strike: <RECOMMENDED_STRIKE>                     │
│    ├─ option_type: OptionType.CE or PE                 │
│    ├─ front_expiry: <DATE_15_30_DAYS>                  │
│    ├─ back_expiry: <DATE_31_65_DAYS_MONTHLY>           │
│    ├─ position_size_lots: <CALCULATED_SIZE>            │
│    └─ expected_risk_reward: <CALCULATED_RATIO>         │
│                                                         │
│ 2. CREATE: Recommendation object                       │
│    ├─ rec_type: RecommendationType.ENTRY               │
│    ├─ priority: Priority.INFO                          │
│    ├─ symbol: <SYMBOL>                                 │
│    ├─ action: "ENTER"                                  │
│    ├─ rationale: <LLM_GENERATED_REASON>                │
│    └─ suggested_entry: (SuggestedEntry above)          │
│                                                         │
└───────┬─────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ Returns: List[Recommendation]       │
│ [rec1, rec2]                        │
└───────┬─────────────────────────────┘
        │
        └───────────────────────────────────┐
                                            │
═════════════════════════════════════════════════════════════════════
                            PATH B: HAS POSITIONS
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│          STEP 5B: MONITOR POSITIONS                                  │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/position_monitor.py                                     │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
        ┌───────────────────────────────────┐
        │ For each calendar spread position │
        └───────┬───────────────────────────┘
                │
                ├─► Update Greeks
                │   ├─ GreeksCalculator
                │   │   .calculate(front_leg)
                │   │   
                │   │   File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                │   │         utils/greeks_calculator.py
                │   │   
                │   │   Library: py_vollib.black_scholes.greeks.analytical
                │   │
                │   └─ GreeksCalculator
                │       .calculate(back_leg)
                │
                ├─► Calculate P&L
                │   - front_leg.pnl
                │   - back_leg.pnl
                │   - total_pnl
                │   - pnl_percentage
                │
                ▼
        ┌───────────────────────────────────┐
        │ PositionMonitorAgent              │
        │  .detect_triggers()               │
        │                                   │
        │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │       agents/position_monitor.py
        └───────┬───────────────────────────┘
                │
                ├─► Check profit_target (≥30%)
                ├─► Check stop_loss (≤-50%)
                ├─► Check spot_movement (>2.5%)
                ├─► Check iv_spike (>20%)
                │
                │   Thresholds from:
                │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
                │   config/trading_rules.yaml
                │
                ▼
        ┌───────────────────────────────────┐
        │ Returns: List[str]                │
        │ ["profit_target", "spot_movement"]│
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ If triggers detected:             │
        │ Call strategy_advisor_agent       │
        │  .generate_adjustments()          │
        │                                   │
        │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │       agents/strategy_advisor.py (line 231)
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ Build adjustment prompt           │
        │  - Position details (P&L, Greeks) │
        │  - Triggered conditions           │
        │  - Market context                 │
        │                                   │
        │ Method: ._build_adjustment_prompt()
        │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │       agents/strategy_advisor.py (line 294)
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ Anthropic API                     │
        │ client.messages.create()          │
        │                                   │
        │ External: api.anthropic.com       │
        └───────┬───────────────────────────┘
                │
                ├─► Input tokens: ~2500
                ├─► Output tokens: ~600
                │
                ▼
        ┌───────────────────────────────────┐
        │ LLMUsageTracker                   │
        │  .log_usage()                     │
        │                                   │
        │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │       utils/llm_tracker.py
        │                                   │
        │ Writes to:                        │
        │ /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │ logs/llm_usage/2026-11-27.json    │
        └───────┬───────────────────────────┘
                │
                ▼
        ┌──────────────────────────────────────────────┐
        │ CREATE OBJECT: Recommendation                │
        │                                              │
        │ Class: /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │        models/recommendation.py              │
        ├──────────────────────────────────────────────┤
        │  - rec_type: RecommendationType.ADJUSTMENT   │
        │  - priority: Priority.WARNING                │
        │  - symbol: "NIFTY"                           │
        │  - action: "TAKE_PROFIT"                     │
        │  - rationale: "Target profit achieved..."    │
        │  - position_ref: "NIFTY-22000CE-CAL"         │
        └───────┬──────────────────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ Returns: List[Recommendation]     │
        │ [adjustment_rec]                  │
        └───────┬───────────────────────────┘
                │
                └───────────────────────────────────┐
                                                    │
                                                    ▼

═════════════════════════════════════════════════════════════════════
                      PATHS MERGE: SEND ALERTS
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│              STEP 6: SEND ALERTS                                     │
│         alert_engine_agent.process_and_send_alerts()                 │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/alert_engine.py                                         │
└─────────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┴───────────────┐
                │                               │
                ▼                               ▼
     For each recommendation          For each recommendation
                │                               │
                ▼                               │
┌───────────────────────────────┐               │
│ AlertEngineAgent              │               │
│  .generate_email_content()    │               │
│                               │               │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       agents/alert_engine.py
└───────┬───────────────────────┘               │
        │                                       │
        ▼                                       │
┌───────────────────────────────┐               │
│ Build email prompt            │               │
│  - Recommendation details     │               │
│  - Entry or adjustment?       │               │
│  - Priority level             │               │
└───────┬───────────────────────┘               │
        │                                       │
        ▼                                       │
┌───────────────────────────────┐               │
│ Anthropic API                 │               │
│ client.messages.create()      │               │
│                               │               │
│ External: api.anthropic.com   │               │
└───────┬───────────────────────┘               │
        │                                       │
        ├─► Input tokens: ~1200                │
        ├─► Output tokens: ~400                │
        │                                       │
        ▼                                       │
┌───────────────────────────────┐               │
│ LLMUsageTracker               │               │
│  .log_usage()                 │               │
│                               │               │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       utils/llm_tracker.py    │               │
│                               │               │
│ Writes to:                    │               │
│ /Users/niraj_biyani/Desktop/OptionsAnalysis/  │
│ logs/llm_usage/2026-11-27.json│               │
└───────┬───────────────────────┘               │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ Parse email (subject + body)                │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        ├─► Check for credentials in body      │
        │   (security validation)               │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ EmailSender                                 │ │
│  .send(subject, body, priority)             │ │
│                                             │ │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
│       utils/email_sender.py                 │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        ├─► Add priority prefix:                │
        │   "[INFO] 📊" or "[WARNING] ⚠️"        │
        │                                       │
        ├─► SMTP config from:                   │
        │   /Users/niraj_biyani/Desktop/OptionsAnalysis/
        │   config/.env                          │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ SMTP Connection                             │ │
│  - Connect to smtp.gmail.com:587            │ │
│  - STARTTLS encryption                      │ │
│  - Login with credentials                   │ │
│                                             │ │
│ Library: smtplib (Python standard)          │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        ├─► Retry logic (max 3 attempts)       │
        │   with exponential backoff            │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ Email Sent!                                 │ │
│  - To: trader@example.com                   │ │
│  - Subject: [INFO] NIFTY Entry Opportunity  │ │
│  - Body: Professional formatted email       │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        └───────────────────────────────────────┘
                            │
                            ▼
                ┌─────────────────────────┐
                │ Returns: Dict           │
                │ {                       │
                │   alerts_sent: 2,       │
                │   send_failures: 0      │
                │ }                       │
                └───────┬─────────────────┘
                        │
                        ▼

═════════════════════════════════════════════════════════════════════
                            FINAL STEP
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│              STEP 7: RETURN SUMMARY                                  │
│                                                                      │
│ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/                  │
│       agents/orchestrator.py (line 132)                              │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                ┌─────────────────────────────────┐
                │ Calculate elapsed time          │
                │ (end_time - start_time)         │
                └───────┬─────────────────────────┘
                        │
                        ▼
                ┌─────────────────────────────────────────┐
                │ Return execution summary dict:          │
                │ {                                       │
                │   "status": "success",                  │
                │   "timestamp": "2026-11-27T10:30:00",   │
                │   "elapsed_seconds": <DURATION>,        │
                │   "regime": <DETECTED_REGIME>,          │
                │   "recommendations_generated": <COUNT>, │
                │   "alerts_sent": <COUNT>                │
                │ }                                       │
                └───────┬─────────────────────────────────┘
                        │
                        ▼
                ┌─────────────────────────────────┐
                │ Back to main.py                 │
                │ System execution complete!      │
                │                                 │
                │ File: /Users/niraj_biyani/Desktop/OptionsAnalysis/
                │       main.py                   │
                └─────────────────────────────────┘

═════════════════════════════════════════════════════════════════════
                      FILE SYSTEM STRUCTURE
═════════════════════════════════════════════════════════════════════

/Users/niraj_biyani/Desktop/OptionsAnalysis/
│
├── main.py                                    ← Entry point
│
├── agents/
│   ├── __init__.py
│   ├── base_agent.py                          ← Base class for all agents
│   ├── market_research.py                     ← MarketResearchAgent
│   ├── strategy_advisor.py                    ← StrategyAdvisorAgent
│   ├── position_monitor.py                    ← PositionMonitorAgent
│   ├── alert_engine.py                        ← AlertEngineAgent
│   └── orchestrator.py                        ← Orchestrator (main workflow)
│
├── models/
│   ├── __init__.py
│   ├── market_data.py                         ← MarketDataSnapshot, MarketRegime
│   ├── position.py                            ← PositionLeg, CalendarSpreadPosition
│   ├── recommendation.py                      ← Recommendation, SuggestedEntry
│   └── alert.py                               ← AlertRecord (for deduplication)
│
├── utils/
│   ├── __init__.py
│   ├── config_loader.py                       ← ConfigLoader (YAML + Pydantic)
│   ├── market_hours.py                        ← MarketHoursChecker
│   ├── llm_tracker.py                         ← LLMUsageTracker
│   ├── email_sender.py                        ← EmailSender (SMTP)
│   ├── kite_mcp_client.py                     ← KiteMCPClient (reads cache)
│   ├── greeks_calculator.py                   ← GreeksCalculator (Black-Scholes)
│   └── usage_reporter.py                      ← UsageReporter (CLI reporting)
│
├── config/
│   ├── .env                                   ← Environment variables (credentials)
│   ├── .env.example                           ← Template for .env
│   ├── settings.yaml                          ← System configuration
│   ├── trading_rules.yaml                     ← Entry/exit criteria, triggers
│   └── nse_holidays.yaml                      ← 2026-2027 holiday calendar
│
├── data/
│   └── mcp_cache/                             ← Fresh cache (populated by Claude Code)
│       ├── market_data.json                   ← Spot prices, OHLC
│       ├── quotes.json                        ← Option quotes (OI, Volume, LTP, IV)
│       └── positions.json                     ← Current positions from portfolio
│
├── logs/
│   └── llm_usage/
│       ├── 2026-11-27.json                    ← Daily LLM usage log
│       └── usage_summary.json                 ← 7-day rolling summary
│
├── tests/
│   ├── unit/
│   │   ├── test_config_loader.py              ← 7 tests
│   │   ├── test_greeks.py                     ← 6 tests
│   │   └── test_position_monitor.py           ← 6 tests
│   │
│   └── integration/
│       ├── test_market_research_agent.py      ← Integration tests
│       └── test_strategy_advisor_agent.py     ← Integration tests
│
├── requirements.txt                            ← Python dependencies
├── .gitignore                                  ← Git exclusions
│
├── .specify/
│   └── memory/
│       └── constitution.md                    ← Constitutional requirements (v1.6.0)
│
├── specs/
│   └── 001-calendar-spread-advisor/
│       └── spec.md                            ← Feature spec (Strike Selection Algorithm)
│
├── ORCHESTRATOR_FLOW.md                       ← Flow diagram (generic process)
├── ORCHESTRATOR_FLOW_WITH_PATHS.md            ← This file (with file paths)
├── RUNME.md                                   ← User workflow documentation
├── MVP_COMPLETE.md                            ← MVP documentation
└── IMPLEMENTATION_PROGRESS.md                 ← Task tracking

═════════════════════════════════════════════════════════════════════
                   EXTERNAL DEPENDENCIES
═════════════════════════════════════════════════════════════════════

Python Libraries (from requirements.txt):
├── anthropic                   ← Anthropic API client
├── py_vollib                   ← Black-Scholes Greeks calculation
├── pydantic                    ← Data validation
├── PyYAML                      ← YAML config parsing
└── smtplib                     ← SMTP email (Python standard library)
NOTE: kiteconnect SDK NOT used - using Kite MCP instead

External Services:
├── api.anthropic.com           ← Claude LLM API
├── Kite MCP server             ← Called by Claude Code (OAuth, not direct API)
└── smtp.gmail.com:587          ← Gmail SMTP server (or configured)

Data Flow:
1. Claude Code → Kite MCP → data/mcp_cache/*.json (LIVE data)
2. Python main.py → Reads cache → Generates recommendations
3. Python → SMTP → Sends email alerts

═════════════════════════════════════════════════════════════════════
                      KEY METHOD LOCATIONS
═════════════════════════════════════════════════════════════════════

Main Workflow:
  orchestrator.run()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/orchestrator.py:33

Market Hours Check:
  market_hours_checker.should_run_now()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/utils/market_hours.py

Fetch Market Data:
  orchestrator._fetch_market_data()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/orchestrator.py:149

Analyze Regime:
  market_research_agent.analyze_regime()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/market_research.py

Generate Entry Signals:
  strategy_advisor_agent.generate_entry_signals()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/strategy_advisor.py:30

Monitor Positions:
  position_monitor_agent.fetch_and_analyze_positions()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/position_monitor.py

Detect Triggers:
  position_monitor_agent.detect_triggers()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/position_monitor.py

Generate Adjustments:
  strategy_advisor_agent.generate_adjustments()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/strategy_advisor.py:231

Send Alerts:
  alert_engine_agent.process_and_send_alerts()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/agents/alert_engine.py

Calculate Greeks:
  greeks_calculator.calculate()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/utils/greeks_calculator.py

Track LLM Usage:
  llm_tracker.log_usage()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/utils/llm_tracker.py

Send Email:
  email_sender.send()
  → /Users/niraj_biyani/Desktop/OptionsAnalysis/utils/email_sender.py

═════════════════════════════════════════════════════════════════════
