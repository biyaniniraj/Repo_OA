# Orchestrator Call Flow Diagram

## Complete Object Interaction Flow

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
│ mcp__kite__market(mode=quote)                                  │
│ Returns: {last_price, volume, oi, iv, timestamp}               │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────────────┐
│ STRIKE CALCULATION (Spec: Strike Selection Algorithm)          │
│ 1. Spot: <CURRENT_SPOT_PRICE>                                 │
│ 2. ATM: round(spot/50)*50                                      │
│ 3. Range: ATM ± 500 points                                     │
│ 4. Steps: 100-point increments                                 │
│ 5. Result: 11 strikes covering ±500 from ATM                   │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────────────┐
│ CACHE FRESH DATA (< 5 seconds old)                             │
│ - data/mcp_cache/market_data.json (spot prices)                │
│ - data/mcp_cache/quotes.json (option strikes with OI/Volume)   │
│ - data/mcp_cache/positions.json (current positions)            │
│ Each file includes ISO timestamp: "YYYY-MM-DDTHH:MM:SS"        │
└────────┬───────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      NOW: python3 main.py                            │
│               (reads fresh cache < 5 seconds old)                    │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                           main.py                                    │
│                       run_advisor()                                  │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌═════════════════════════════════════════════════════════════════════┐
║                    ORCHESTRATOR INITIALIZATION                       ║
║                     orchestrator = Orchestrator()                    ║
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
┌─────────────────────────────────────────┐  ┌──────────────────────────────────┐
│      AGENTS CREATED (4 objects)         │  │    UTILITIES CREATED             │
├─────────────────────────────────────────┤  ├──────────────────────────────────┤
│                                         │  │                                  │
│ 1. MarketResearchAgent                  │  │ 1. MarketHoursChecker            │
│    ├─ Anthropic client                  │  │    ├─ ConfigLoader               │
│    ├─ LLMUsageTracker                   │  │    └─ Holiday calendar           │
│    ├─ ConfigLoader                      │  │                                  │
│    └─ Cache storage                     │  │ 2. KiteClient                    │
│                                         │  │    ├─ ConfigLoader               │
│ 2. StrategyAdvisorAgent                 │  │    ├─ CircuitBreaker             │
│    ├─ Anthropic client                  │  │    └─ Retry logic                │
│    ├─ LLMUsageTracker                   │  │                                  │
│    ├─ ConfigLoader                      │  └──────────────────────────────────┘
│    └─ Entry filters                     │
│                                         │
│ 3. PositionMonitorAgent                 │
│    ├─ KiteClient                        │
│    ├─ GreeksCalculator                  │
│    │   └─ py_vollib library             │
│    └─ ConfigLoader                      │
│                                         │
│ 4. AlertEngineAgent                     │
│    ├─ Anthropic client                  │
│    ├─ EmailSender                       │
│    │   ├─ SMTP connection               │
│    │   └─ Retry logic                   │
│    ├─ LLMUsageTracker                   │
│    └─ ConfigLoader                      │
│                                         │
└─────────────────────────────────────────┘

═════════════════════════════════════════════════════════════════════
                        NOW CALL: orchestrator.run()
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│                     STEP 0: PRE-CHECK                                │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ MarketHoursChecker    │
                    │  .should_run_now()    │
                    └───────┬───────────────┘
                            │
                            ├─► Check current time (IST)
                            ├─► Check trading days (Mon-Fri)
                            └─► Check NSE holidays
                            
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
    └────────┬───────────────┘      └────────┬───────────────┘
             │                               │
             ├─► Read from cache: data/mcp_cache/market_data.json
             │   (Claude Code fetched <5 seconds ago)
             │   
             ├─► Validate cache age < 300 seconds
             │   If older → Log warning
             │
             ▼
    ┌────────────────────────────────────────────────────┐
    │ CREATE OBJECT: MarketDataSnapshot                  │
    ├────────────────────────────────────────────────────┤
    │  - symbol: "NIFTY"                                 │
    │  - spot_price: <CURRENT_PRICE>                     │
    │  - iv_percentile: <CALCULATED_IV_PERCENTILE>       │
    │  - volume: <CURRENT_VOLUME>                        │
    │  - open_interest: <CURRENT_OI>                     │
    │  - timestamp: <CURRENT_TIMESTAMP>                  │
    └────────────────────────────────────────────────────┘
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
│           STEP 2: FETCH HISTORICAL DATA                              │
│              self._fetch_historical_data("NIFTY")                    │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ KiteClient            │
                    │ .historical_data()    │
                    │ (TODO: mock for now)  │
                    └───────┬───────────────┘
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
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                ┌───────────────────────────────┐
                │ MarketResearchAgent           │
                │  .analyze_regime()            │
                └───────┬───────────────────────┘
                        │
                        ├─► Check cache (30 min)
                        │   Cache miss? Continue...
                        │
                        ├─► Build LLM prompt
                        │   (market data + historical)
                        │
                        ▼
            ┌─────────────────────────────┐
            │ Anthropic API               │
            │ client.messages.create()    │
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
        └─────┬───────────────────────────┘
              │
              ├─► Write to logs/llm_usage/2026-11-27.json
              ├─► Update usage_summary.json
              │
              ▼
    ┌────────────────────────────────────────┐
    │ Parse LLM Response (JSON)              │
    └────────┬───────────────────────────────┘
             │
             ▼
    ┌────────────────────────────────────────────────────┐
    │ CREATE OBJECT: MarketRegime                        │
    ├────────────────────────────────────────────────────┤
    │  - classification: RegimeClassification.SIDEWAYS   │
    │  - confidence: 0.85                                │
    │  - indicators: {trend: "weak", volatility: "low"}  │
    │  - llm_rationale: "Market in consolidation..."     │
    │  - timestamp: 2026-11-27 10:30:15                  │
    └────────────────────────────────────────────────────┘
                            │
                            ├─► Cache for 30 minutes
                            │
                            ▼

┌─────────────────────────────────────────────────────────────────────┐
│           STEP 4: FETCH AND ANALYZE POSITIONS                        │
│         position_monitor_agent.fetch_and_analyze_positions()         │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ KiteMCPClient         │
                    │  .get_positions()     │
                    └───────┬───────────────┘
                            │
                            ├─► Read from cache: data/mcp_cache/positions.json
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
└───────┬───────────────┘       │
        │                       │
        ├─► Calculate strikes using algorithm:
        │   spot → ATM → ±500 range → 100-point steps
        │   Result: 11 strikes (ATM-500, ATM-400, ..., ATM+500)
        │
        ├─► KiteMCPClient.get_quote(instruments)
        │   Read from: data/mcp_cache/quotes.json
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
└───────┬─────────────────────────────┘
        │
        ├─► Filter: OI > min_threshold
        ├─► Filter: Volume > min_threshold
        │   Only liquid strikes pass
        │
        ▼
┌─────────────────────────────────────┐
│ Build LLM prompt                    │
│  - Market regime: SIDEWAYS          │
│  - Filtered options                 │
│  - Constitutional requirements      │
└───────┬─────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ Anthropic API                       │
│ client.messages.create()            │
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
└───────┬─────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Parse LLM Response                                      │
│ {                                                       │
│   "recommendations": [                                  │
│     {strike: <STRIKE>, option_type: "CE/PE", ...}      │
│   ]                                                     │
│ }                                                       │
└───────┬─────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ CREATE OBJECTS: Recommendation (1-3 objects)            │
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
        └───────┬───────────────────────────┘
                │
                ├─► Check profit_target (≥30%)
                ├─► Check stop_loss (≤-50%)
                ├─► Check spot_movement (>2.5%)
                ├─► Check iv_spike (>20%)
                │
                ▼
        ┌───────────────────────────────────┐
        │ Returns: List[str]                │
        │ [<TRIGGERED_CONDITIONS>]          │
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ If triggers detected:             │
        │ Call strategy_advisor_agent       │
        │  .generate_adjustments()          │
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ Build adjustment prompt           │
        │  - Position details (P&L, Greeks) │
        │  - Triggered conditions           │
        │  - Market context                 │
        └───────┬───────────────────────────┘
                │
                ▼
        ┌───────────────────────────────────┐
        │ Anthropic API                     │
        │ client.messages.create()          │
        └───────┬───────────────────────────┘
                │
                ├─► Input tokens: ~2500
                ├─► Output tokens: ~600
                │
                ▼
        ┌───────────────────────────────────┐
        │ LLMUsageTracker                   │
        │  .log_usage()                     │
        └───────┬───────────────────────────┘
                │
                ▼
        ┌──────────────────────────────────────────────┐
        │ CREATE OBJECT: Recommendation                │
        ├──────────────────────────────────────────────┤
        │  - rec_type: RecommendationType.ADJUSTMENT   │
        │  - priority: <CRITICAL/WARNING/INFO>         │
        │  - symbol: <SYMBOL>                          │
        │  - action: <RECOMMENDED_ACTION>              │
        │  - rationale: <LLM_GENERATED_REASON>         │
        │  - position_ref: <POSITION_IDENTIFIER>       │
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
└───────┬───────────────────────┘               │
        │                                       │
        ├─► Input tokens: ~1200                │
        ├─► Output tokens: ~400                │
        │                                       │
        ▼                                       │
┌───────────────────────────────┐               │
│ LLMUsageTracker               │               │
│  .log_usage()                 │               │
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
└───────┬─────────────────────────────────────┘ │
        │                                       │
        ├─► Add priority prefix:                │
        │   "[INFO] 📊" or "[WARNING] ⚠️"        │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ SMTP Connection                             │ │
│  - Connect to smtp.gmail.com:587            │ │
│  - STARTTLS encryption                      │ │
│  - Login with credentials                   │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        ├─► Retry logic (max 3 attempts)       │
        │   with exponential backoff            │
        │                                       │
        ▼                                       │
┌─────────────────────────────────────────────┐ │
│ Email Sent!                                 │ │
│  - To: <CONFIGURED_EMAIL>                   │ │
│  - Subject: [PRIORITY] <RECOMMENDATION_TITLE>│ │
│  - Body: Professional formatted email       │ │
└───────┬─────────────────────────────────────┘ │
        │                                       │
        └───────────────────────────────────────┘
                            │
                            ▼
                ┌─────────────────────────┐
                │ Returns: Dict           │
                │ {                       │
                │   alerts_sent: <COUNT>, │
                │   send_failures: <COUNT>│
                │ }                       │
                └───────┬─────────────────┘
                        │
                        ▼

═════════════════════════════════════════════════════════════════════
                            FINAL STEP
═════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────┐
│              STEP 7: RETURN SUMMARY                                  │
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
                │   "status": "success/failure",          │
                │   "timestamp": <EXECUTION_TIMESTAMP>,   │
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
                └─────────────────────────────────┘

═════════════════════════════════════════════════════════════════════
                      SUMMARY OF ALL OBJECTS CREATED
═════════════════════════════════════════════════════════════════════

AGENTS (4):
  ✓ MarketResearchAgent
  ✓ StrategyAdvisorAgent  
  ✓ PositionMonitorAgent
  ✓ AlertEngineAgent

UTILITIES (7):
  ✓ ConfigLoader
  ✓ MarketHoursChecker
  ✓ KiteMCPClient (reads from cache populated by Claude Code)
  ✓ GreeksCalculator
  ✓ EmailSender
  ✓ LLMUsageTracker
  ✓ CircuitBreaker

DATA MODELS (5):
  ✓ MarketDataSnapshot (N instances: one per monitored symbol)
  ✓ MarketRegime (1 instance per run)
  ✓ CalendarSpreadPosition (0-N instances: depends on open positions)
  ✓ Recommendation (0-N instances: depends on market conditions/positions)
  ✓ SuggestedEntry (0-N instances: attached to entry recommendations)

EXTERNAL SERVICES (3):
  ✓ Anthropic API (3-5 calls per run)
  ✓ Kite MCP Server (Claude Code calls for LIVE data, Python reads cache)
  ✓ SMTP Server (1-3 email sends)

LOGGING & TRACKING:
  ✓ Python logging (console output)
  ✓ LLM token usage logs (JSON files)
  ✓ Usage summary (rolling 7 days)

═════════════════════════════════════════════════════════════════════

## Execution Time Breakdown

| Step | Component | Approx Time | LLM Cost |
|------|-----------|-------------|----------|
| PRE  | Claude Code fetches LIVE data | 10-15s | $0 |
| 0    | Market hours check | <0.1s | $0 |
| 1    | Read market data (cache) | <0.1s | $0 |
| 2    | Read historical (cache) | <0.1s | $0 |
| 3    | Analyze regime | 12-15s | $0.0075 |
| 4    | Read positions (cache) | <0.1s | $0 |
| 5A   | Entry signals | 25-30s | $0.011 |
| 5B   | Adjustments | 2-3s | $0.008 |
| 6    | Email alerts | 3-5s | $0.005 |
| 7    | Return summary | <0.1s | $0 |
|------|-----------|-------------|----------|
| **Total** | **~45-55s** | **~$0.03** |

Note: Times include Claude Code pre-fetch (10-15s) + Python execution (35-40s)
⚠️ Cache age MUST be <300s. Each fresh execution refetches LIVE data.
