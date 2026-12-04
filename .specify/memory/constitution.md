# OptionsAnalysis Constitution

<!--
Sync Impact Report:
- Version: 1.9.0 → 1.10.0 (Calculated IV)
- Modified sections: Section VI - permit model-derived IV from fresh traded prices.
- Rationale: Kite Connect does not supply IV; user approved calculation on 2026-12-04.
- Impact: IV is labelled as calculated; invalid inputs or solver failure abort the run.
- Status: Amendment approved 2026-12-04

Previous amendments:
- Version: 1.8.0 → 1.9.0 (Daily Summary Emails)
- Modified sections: Section VI Implementation - added daily summary email behavior
- Rationale: User requested always-send emails with visual indicators for profit/loss thresholds
- Impact: System now sends daily summary regardless of triggers, with color-coded alerts
- Status: Amendment approved 2026-12-04

- Version: 1.7.0 → 1.8.0 (Auto-Fetch Architecture) - 2026-12-03
- Version: 1.6.0 → 1.7.0 (Monthly Expiry Mandate for Both Legs) - 2026-12-02
- Version: 1.5.0 → 1.6.0 (Cache Prohibition for Fresh Executions) - 2026-12-01
- Version: 1.4.0 → 1.5.0 (Real Market Data Requirement) - 2026-12-01
- Version: 1.3.0 → 1.4.0 (Kite MCP Integration) - 2026-11-28
- Version: 1.2.0 → 1.3.0 (LLM Usage Tracking Added) - 2026-11-27
-->

## Core Principles

### I. Advisory-Only Operations (NON-NEGOTIABLE)
The system MUST NOT execute trades automatically. All recommendations are advisory only and require manual human review and execution. The system analyzes positions, suggests adjustments, and sends alerts - but never places orders.

**Rationale**: Automated trading carries significant financial risk. The system is designed to augment human decision-making, not replace it. This principle protects capital and ensures human oversight of all trading decisions.

### II. File-Based Stateless Architecture
The system MUST use file-based storage (YAML for configuration, JSON for minimal state). Database systems (SQLite, PostgreSQL, etc.) are explicitly avoided. The system operates in a largely stateless manner, fetching fresh market data on each run.

**Rationale**: For an advisory system running every 5-15 minutes, persistent historical storage adds unnecessary complexity. Market data is sourced fresh from Kite Connect API. Only minimal deduplication state (last_alerts.json) requires persistence between runs.

### III. Multi-Agent Specialization
The system MUST be organized as specialized agents with clear responsibilities: Market Research, Position Monitor, Strategy Advisor, and Alert Engine - coordinated by an Orchestrator. Each agent has a single, well-defined purpose.

**Rationale**: Agent specialization promotes modularity, testability, and maintainability. Each agent can be developed, tested, and improved independently. Clear boundaries prevent tangled dependencies and make the system easier to reason about.

### IV. Calendar Spread Focus
The system MUST prioritize calendar spread strategy analysis. While the architecture may be extensible to other strategies, the initial implementation focuses exclusively on calendar spreads with well-defined entry/exit rules.

**Rationale**: Calendar spreads are the user's primary trading strategy. Focusing on a single strategy initially allows for depth of analysis and refinement before expanding scope. Strategy-specific rules can be more precise than generic options analysis.

### V. Market Hours Operation Only
The system MUST run only during NSE market hours (9:15 AM - 3:30 PM IST) and MUST respect Kite Connect API rate limits. The system handles API throttling gracefully and never overwhelms external services.

**Rationale**: Options pricing outside market hours is unreliable. Running continuously wastes resources and risks API quota exhaustion. Respecting rate limits ensures stable API access and good API citizenship.

## Trading Constraints

### Position Management Rules
- **Entry timing**: 
  - Front leg: 15-30 days to expiry, **MUST use monthly expiry (last expiry date of the calendar month)**
  - Back leg: 31-65 days to expiry, **MUST use monthly expiry (last expiry date of the calendar month)**
  - **Weekly expiries are NOT permitted** - both legs must be monthly for maximum liquidity
  - **Monthly expiry identification**: Pick the LAST expiry date of each calendar month from the available expiries list
- Preferred entry: Low IV environments
- Strike selection: ATM or slightly OTM based on market regime
- Exit triggers: Profit target (30%), stop loss (-50%), spot movement (>2.5%), IV spike (>20%)

### Entry Signal Generation
When no active positions exist, the system MUST analyze market conditions and suggest potential calendar spread opportunities. Each suggestion must include:
- Recommended symbol (NIFTY/BANKNIFTY)
- Specific strike rates for both front and back legs
- Option type (CE/PE - Call or Put)
- Expiry dates for each leg
- Entry rationale based on current market regime, IV levels, and technical indicators
- Expected risk/reward profile
- Suggested position sizing

**Criteria for Entry Signals**:
- Market regime favorable (trending/sideways identification)
- IV percentile in acceptable range (preferably low to neutral)
- Adequate liquidity in both option legs (minimum open interest and volume thresholds)
- Risk/reward ratio meets minimum threshold (>1:2)
- Spot price stability or expected direction aligns with strategy

### VI. Real Market Data Requirement (NON-NEGOTIABLE)
The system MUST NOT generate any recommendations OR analyze positions without REAL market data from Kite MCP. The system MUST have actual Open Interest (OI), Volume, and Last Traded Price (LTP), and model-derived Implied Volatility (IV), for option strikes being analyzed or monitored. IV MAY be calculated from fresh spot and option prices using Black-Scholes; it MUST be identified as calculated, with model assumptions disclosed. Missing or stale inputs, invalid prices, or failure to solve MUST abort the operation; fixed or fallback IV values are prohibited. If real data is unavailable (due to market hours, API issues, or cache staleness), the system MUST ABORT operations entirely.

**Cache Prohibition for Fresh Executions**: Each fresh execution (invoked by user or scheduler) MUST fetch LIVE data from Kite MCP, NOT read from cache. This applies to ALL operations: entry signal generation, position monitoring, P&L calculation, Greeks analysis, and exit recommendations. Cache is only acceptable for data fetched within the SAME execution session. Stale cache from previous runs MUST be ignored or invalidated. The workflow is: (1) Claude Code fetches fresh data via MCP tools → (2) Caches it → (3) Python main.py runs using that fresh cache → (4) Next execution repeats from step 1.

**Rationale**: Trading recommendations AND position analysis based on fake or fallback market data are financially dangerous and misleading. Model-derived IV is an estimate based on real market prices, not an exchange-provided observation. Real liquidity metrics (OI, Volume) are critical for calendar spread viability. Using fabricated data could lead to recommending illiquid strikes or spreads with poor execution risk. Stale cache (hours old) can show outdated OI/Volume/prices that no longer reflect current market conditions.

**Position Monitoring Risk**: Using stale prices for open positions can show false P&L (position appears profitable when actually in loss, or vice versa). Outdated IV affects Greeks calculations. Exit triggers (stop loss, profit target) based on old prices can miss critical adjustment opportunities or generate false alarms. Financial safety requires actual market conditions, not approximations or historical snapshots.

**Implementation**: The orchestrator MUST verify that option chain data contains real market quotes. If Kite MCP returns empty/stale data, the system MUST log clear error messages and exit without generating recommendations. No fallback values are permitted for recommendation generation. Cache files MUST include timestamps, and cache readers MUST reject data older than 5 minutes.

**Auto-Fetch Architecture** (v1.8.0): The KiteMCPClient detects stale cache and attempts auto-fetch when market is open. Due to technical constraints (Python cannot directly call MCP tools, which exist only in Claude Code sessions), the workflow is: (1) Python detects stale cache + market open → (2) Attempts fetch (logs clear need) → (3) Claude Code fetches data via MCP → (4) Python re-runs with fresh cache. This eliminates blind aborts and makes the system self-documenting about data needs.

**Daily Summary Emails** (v1.9.0): The system sends a daily summary email after each analysis run when configured (`email.daily_summary.enabled: true`). The email includes:
- Current positions with P&L, Greeks, and days to expiry
- Market regime analysis and spot price
- Entry/exit recommendations (if any)
- Visual indicators: Green strip for profit targets met (≥30%), Red strip for stop loss exceeded (≤-50%)
- HTML formatting for readability

This ensures the user receives regular updates even when no action triggers are met, maintaining visibility into portfolio status. The feature is configurable per spec requirement for "optional, configurable" daily summaries.

**Known Limitation - Position Entry Metadata**: Kite positions API provides current holdings but not original entry date/spot price. The system approximates these values when detecting existing positions, which may affect historical P&L tracking accuracy. For precise tracking, entry metadata should be stored separately when positions are opened (future enhancement).

### Symbols Monitored
Initially: NIFTY and BANKNIFTY index options. Individual stock options may be added later based on liquidity and user preference.

### Risk Management
- System tracks multiple concurrent positions independently
- Each position analyzed for Greeks (delta, theta, vega, gamma)
- P&L monitoring per position
- Alert prioritization: Critical (stop loss) > Warning (profit target) > Info (daily summary)

## Architecture Standards

### Technology Stack
- **Language**: Python
- **API Integration**: Kite MCP (Model Context Protocol) for market data and trading operations - NOT KiteConnect Python SDK
- **Configuration**: YAML files for static configuration
- **State Management**: JSON files for minimal stateful data (alert deduplication)
- **Scheduling**: Conversational monitoring via Claude Code or task scheduler for periodic execution
- **Greeks Calculation**: Black-Scholes calculation library (py_vollib, mibian, or equivalent)
- **Notifications**: Email notification service (SMTP or equivalent)

### Security Standards
- **Kite Authentication**: OAuth authentication via Kite MCP server (automatic 7-day session refresh, no manual token management required)
- **Configuration Security**: Files containing sensitive data (SMTP passwords) MUST be listed in `.gitignore` and excluded from version control. Kite credentials are managed by MCP OAuth flow.
- **Alert Content Safety**: Email alerts and notifications MUST NOT contain credentials or sensitive data. Position details and P&L information are acceptable.
- **API Rate Limiting**: Kite MCP handles rate limiting automatically. The system MUST respect Kite API limits (10 requests/second, 1000/minute) and implement exponential backoff for retries.

### Observability & Logging
- **Run Logging**: Each system run MUST log: start timestamp, end timestamp, execution duration, outcome (success/failure), and summary of actions taken.
- **Agent-Level Logging**: Each agent MUST log its activities, including: data fetched, analysis performed, recommendations generated, and any errors encountered.
- **Error Tracking**: All exceptions and failures MUST be logged with full stack traces, context information, and timestamp. Critical errors MUST generate alerts.
- **API Monitoring**: API call statistics MUST be tracked including: request count, response times, rate limit status, and error rates per endpoint.
- **State Persistence**: Log files MUST be rotated to prevent disk space exhaustion. Minimum retention: 2 days of detailed logs, 7 days of summary logs.
- **Audit Trail**: All recommendations and alerts sent MUST be logged with full context for later review and system improvement.
- **Log Location**: All logs MUST be written to a dedicated `logs/` directory with structured filenames (e.g., `run_YYYY-MM-DD_HH-MM-SS.log`).
- **LLM Token Usage Tracking**: The system MUST track LLM API usage for cost monitoring and optimization. Each LLM call MUST record: task type, agent name, model used, input/output tokens, cost (USD), latency, timestamp, and success status. Daily usage logs MUST be maintained with per-task-type breakdowns. A rolling 7-day summary MUST be automatically updated after each session. Usage reports MUST be accessible via CLI command. Token usage data enables cost analysis, identifies optimization opportunities, and prevents budget overruns.

### Agent Framework Decision
Framework choice (LangGraph, CrewAI, custom Python, or Claude Agent SDK) to be finalized based on complexity needs. Start with simplest approach (custom Python classes) and add framework only if orchestration complexity justifies it.

### Code Quality Requirements
- Each agent MUST be independently testable
- Market data fetching MUST handle API failures gracefully
- Configuration validation MUST occur at startup
- All alerts MUST include position context, rationale, and actionable recommendations
- Error handling MUST prevent one agent failure from crashing the entire pipeline

### Data Flow Pattern
Every run follows this sequence:
1. Orchestrator starts
2. Market Research analyzes current market state
3. Position Monitor fetches and analyzes existing positions
4. Strategy Advisor generates recommendations based on market + positions
5. Alert Engine evaluates, deduplicates, and sends alerts
6. System exits cleanly (stateless)

## Governance

### Constitution Authority
This constitution supersedes all other development practices and design decisions. When implementation choices conflict with these principles, the constitution takes precedence.

### Amendment Process
Amendments require:
1. Clear justification documenting why the change is necessary
2. Version bump following semantic versioning (MAJOR for principle removals/redefinitions, MINOR for additions, PATCH for clarifications)
3. Update to LAST_AMENDED_DATE
4. Review of impact on existing code/specifications

### Compliance Verification
- All specifications MUST be validated against constitution principles
- Implementation plans MUST cite relevant constitutional principles
- Code reviews MUST verify adherence to architecture standards
- Trading constraint violations MUST be flagged in alerts

### Development Guidance
Runtime development guidance and best practices are documented in `.specify/memory/guidance.md` (to be created). The constitution defines **what** is required; guidance documents explain **how** to implement it.

**Version**: 1.10.0 | **Ratified**: 2026-11-25 | **Last Amended**: 2026-12-04
