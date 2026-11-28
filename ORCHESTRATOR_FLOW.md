# Orchestrator Call Flow Diagram

## Complete Object Interaction Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER RUNS COMMAND                            │
│                      python3 main.py                                 │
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
│              STEP 1: FETCH MARKET DATA                               │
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
    │ KiteClient             │      │ KiteClient             │
    │  .get_market_snapshot()│      │  .get_market_snapshot()│
    └────────┬───────────────┘      └────────┬───────────────┘
             │                               │
             ├─► Kite API: quote("NSE:NIFTY 50")
             │   Returns: {last_price, volume, oi}
             │
             ▼
    ┌────────────────────────────────────────────────────┐
    │ CREATE OBJECT: MarketDataSnapshot                  │
    ├────────────────────────────────────────────────────┤
    │  - symbol: "NIFTY"                                 │
    │  - spot_price: 22000.0                             │
    │  - iv_percentile: 35.0                             │
    │  - volume: 1500000                                 │
    │  - open_interest: 8000000                          │
    │  - timestamp: 2026-11-27 10:30:00                  │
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
                    │ KiteClient            │
                    │  .get_positions()     │
                    └───────┬───────────────┘
                            │
                            ├─► Kite API: positions()
                            │   Returns: [{tradingsymbol, quantity, ...}]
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
        ├─► KiteClient          │
        │   Get all strikes     │
        │   (TODO: mock data)   │
        │                       │
        ▼                       │
┌─────────────────────────────────────┐
│ Returns: Dict[float, Dict]          │
│ {                                   │
│   21500.0: {oi:5000, volume:2000},  │
│   22000.0: {oi:12000, volume:5000}, │
│   22500.0: {oi:8000, volume:3000}   │
│ }                                   │
└───────┬─────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ StrategyAdvisorAgent                │
│  ._filter_options_by_liquidity()    │
└───────┬─────────────────────────────┘
        │
        ├─► Filter: OI > 1000
        ├─► Filter: Volume > 500
        │   Only 22000 strike passes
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
│     {strike: 22000, option_type: "CE", ...}            │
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
│    ├─ strike: 22000.0                                  │
│    ├─ option_type: OptionType.CE                       │
│    ├─ front_expiry: 2026-12-10 (15 days)               │
│    ├─ back_expiry: 2027-01-10 (45 days)                │
│    ├─ position_size_lots: 1                            │
│    └─ expected_risk_reward: 2.5                        │
│                                                         │
│ 2. CREATE: Recommendation object                       │
│    ├─ rec_type: RecommendationType.ENTRY               │
│    ├─ priority: Priority.INFO                          │
│    ├─ symbol: "NIFTY"                                  │
│    ├─ action: "ENTER"                                  │
│    ├─ rationale: "ATM strike offers optimal..."        │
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
        │ ["profit_target", "spot_movement"]│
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
                │   "elapsed_seconds": 42,                │
                │   "regime": "SIDEWAYS",                 │
                │   "recommendations_generated": 2,       │
                │   "alerts_sent": 2                      │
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
  ✓ KiteClient
  ✓ GreeksCalculator
  ✓ EmailSender
  ✓ LLMUsageTracker
  ✓ CircuitBreaker

DATA MODELS (5):
  ✓ MarketDataSnapshot (2 instances: NIFTY, BANKNIFTY)
  ✓ MarketRegime (1 instance)
  ✓ CalendarSpreadPosition (0-N instances)
  ✓ Recommendation (0-3 instances)
  ✓ SuggestedEntry (0-3 instances)

EXTERNAL SERVICES (2):
  ✓ Anthropic API (3-5 calls per run)
  ✓ Kite Connect API (multiple calls)
  ✓ SMTP Server (1-3 email sends)

LOGGING & TRACKING:
  ✓ Python logging (console output)
  ✓ LLM token usage logs (JSON files)
  ✓ Usage summary (rolling 7 days)

═════════════════════════════════════════════════════════════════════

## Execution Time Breakdown

| Step | Component | Approx Time | LLM Cost |
|------|-----------|-------------|----------|
| 0    | Market hours check | <0.1s | $0 |
| 1    | Fetch market data | 1-2s | $0 |
| 2    | Fetch historical | 1-2s | $0 |
| 3    | Analyze regime | 2-3s | $0.0075 |
| 4    | Fetch positions | 1-2s | $0 |
| 5A   | Entry signals | 3-5s | $0.011 |
| 5B   | Adjustments | 2-3s | $0.008 |
| 6    | Email alerts | 2-3s | $0.005 |
| 7    | Return summary | <0.1s | $0 |
|------|-----------|-------------|----------|
| **Total** | **~15-25s** | **~$0.03** |

Note: Times are estimates for single run with real API calls
