# Calendar Spread Multi-Agent System - Design Notes

**Last Updated**: 2026-11-24

## Overview
Building a multi-agent system to analyze calendar spread options strategies, suggest strikes, and send email alerts for adjustments.

## Key Decisions
- **Architecture**: Orchestrator + 4 specialized agents (Market Research, Position Monitor, Strategy Advisor, Alert Engine)
- **Frequency**: Run every 5-15 minutes during market hours
- **Mode**: Advisory only (no auto-execution)
- **Data Source**: Kite Connect API
- **Storage**: File-based (YAML configs, JSON state) - NO DATABASE
- **Language**: Python

## Project Structure (Proposed)
```
OptionsAnalysis/
├── config/          # YAML configuration files
├── state/           # JSON state files (alerts cache)
├── agents/          # Individual agent modules
├── utils/           # Kite client, Greeks calculator
└── main.py          # Orchestrator entry point
```

## Agent Responsibilities (Draft)

### 1. Orchestrator Agent
- Coordinates pipeline: Market → Position → Strategy → Alert
- Runs on schedule (cron or APScheduler)
- Maintains minimal state between runs

### 2. Market Research Agent
- Fetches: spot price, IV, volume, OI from Kite
- Analyzes: market regime (trending/sideways/volatile)
- Outputs: current market snapshot (in-memory only)

### 3. Position Monitor Agent
- Fetches current positions from Kite
- Calculates real-time Greeks (delta, theta, vega, gamma)
- Tracks P&L and risk metrics
- Outputs: position analysis (in-memory only)

### 4. Strategy Advisor Agent
- **For new positions**: Suggests optimal strike pairs for calendar spreads
- **For existing positions**: Recommends adjustments (roll, exit, add)
- Considers: spot price, IV levels, time decay, liquidity
- Outputs: list of recommendations with rationale

### 5. Alert Engine Agent
- Evaluates recommendations from Strategy Advisor
- Checks against last_alerts.json to prevent spam
- Sends email via SMTP for new/changed recommendations
- Updates alert cache file

## Configuration Parameters to Define

### Entry Rules
- Min/max days to front expiry (e.g., 25-35 days)
- Min/max days to back expiry (e.g., 55-65 days)
- Preferred IV conditions (low IV environments)
- Strike selection (ATM vs OTM)

### Adjustment Triggers
- Spot movement threshold (e.g., >2.5% from entry)
- IV spike threshold (e.g., >20% increase)
- Profit target percentage (e.g., 30%)
- Stop loss percentage (e.g., -50%)
- Theta decay targets

### Alert Priorities
- Critical: Stop loss hit, large spot move
- Warning: Profit target reached, consider adjustment
- Info: Daily position summary

## Technical Considerations

### Kite Connect Requirements
- API key and secret (from Kite dashboard)
- Access token refresh mechanism (expires daily)
- Rate limits: Handle API throttling gracefully
- Market hours: NSE 9:15 AM - 3:30 PM IST

### Greeks Calculation
- Use py_vollib or mibian library
- Need: spot, strike, expiry, IV, risk-free rate
- Calculate for each leg of calendar spread

### Email Notifications
- SMTP configuration (Gmail, SendGrid, or custom)
- Template for different alert types
- Include: position details, current P&L, specific recommendation

### Scheduling Strategy
- Run only during market hours (save resources)
- Maybe every 15 min during first/last hour (high volatility)
- Maybe every 30 min during mid-day (less volatile)
- Or uniform 15-min interval throughout

## Data Flow (Each Run)
```
1. main.py starts
2. Orchestrator.run():
   a. market_data = MarketResearch.analyze()
   b. positions = PositionMonitor.get_positions()
   c. recommendations = StrategyAdvisor.advise(market_data, positions)
   d. AlertEngine.notify(recommendations)
3. Exit (stateless)
```

## Questions to Resolve
- [ ] Which symbols to monitor? (NIFTY, BANKNIFTY, stocks?)
- [ ] How to handle multiple concurrent positions?
- [ ] Should we track strategy performance over time? (would need file logging)
- [ ] What expiry cycles to focus on? (monthly, weekly?)
- [ ] Risk management: max positions, capital allocation?
- [ ] Should system suggest rolling vs closing positions?

## Alternative Architectures to Consider
- **LangGraph**: Multi-agent framework with state management
- **CrewAI**: Role-based agent coordination
- **Custom**: Simple Python classes (most control, least overhead)
- **Claude Agent SDK**: If using Claude AI for decision-making

## Next Steps
- [ ] Rework and finalize architecture
- [ ] Decide on agent framework (or vanilla Python)
- [ ] Define calendar spread strategy rules precisely
- [ ] Set up Kite Connect authentication flow
- [ ] Implement Greeks calculation
- [ ] Design email notification templates
- [ ] Set up scheduling mechanism
- [ ] Add logging and error handling

## Notes
- User wants to rework some aspects before proceeding
- Keep it simple and stateless where possible
- Avoid over-engineering - start minimal, iterate
- Focus on calendar spreads initially (can extend to other strategies later)
