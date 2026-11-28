# Implementation Plan: Calendar Spread Advisor System

**Branch**: `001-calendar-spread-advisor` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-calendar-spread-advisor/spec.md`

## Summary

Multi-agent advisory system for calendar spread options trading that monitors market conditions, analyzes positions, recommends strike rates, and sends email alerts. Uses hybrid architecture combining LLM-based reasoning (market regime analysis, entry/adjustment recommendations) with deterministic code (Greeks calculation, trigger detection, deduplication). File-based storage, runs every 15 minutes during NSE market hours, advisory-only with no auto-execution.

## Technical Context

**Language/Version**: Python 3.8+ (confirmed in constitution and assumptions)

**Primary Dependencies**:
- kiteconnect (Kite Connect API client library)
- py_vollib or mibian (Black-Scholes Greeks calculation)
- PyYAML (configuration management)
- anthropic or openai SDK (LLM API for strategy/regime analysis)
- smtplib (built-in, email notifications)
- APScheduler or cron (task scheduling)

**Storage**: File-based only (YAML for config, JSON for state) - **NO DATABASE**

**Testing**: pytest (unit tests for agents, integration tests for pipeline, mock LLM responses)

**Target Platform**: Linux/macOS server or desktop machine with stable internet (Python cross-platform)

**Project Type**: Scheduled batch system (advisory service) with multi-agent orchestration

**Performance Goals**:
- Complete full pipeline in <60 seconds (SC-005)
- 99% uptime during market hours (SC-003)
- LLM cost: ~$0.56/day, ~$17/month (24 sessions/day)

**Constraints**:
- Must run ONLY during NSE market hours (9:15 AM - 3:30 PM IST)
- Must respect Kite Connect API rate limits
- No trade auto-execution (advisory only, constitutional requirement)
- Stateless architecture - no persistent historical data
- LLM latency: 1-3 seconds per call acceptable

**Scale/Scope**:
- 2 symbols monitored (NIFTY, BANKNIFTY)
- Up to 10 concurrent positions tracked
- 24 system runs per day (every 15 minutes during market hours)
- 4-6 LLM calls per run (market regime, entry signals OR adjustments, alert generation)
- ~7,700 tokens per session, ~185k tokens per day

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### ✅ Core Principles Compliance

| Principle | Requirement | Plan Compliance |
|-----------|-------------|-----------------|
| **I. Advisory-Only** | No auto-execution | ✅ PASS - System generates recommendations only, requires manual trade execution |
| **II. File-Based** | YAML config, JSON state, no DB | ✅ PASS - config/ for YAML, state/ for JSON, no database dependencies |
| **III. Multi-Agent** | Specialized agents with clear boundaries | ✅ PASS - 5 agents: Orchestrator, Market Research, Position Monitor, Strategy Advisor, Alert Engine |
| **IV. Calendar Spread Focus** | Exclusive focus on calendar spreads | ✅ PASS - All logic specific to calendar spread analysis |
| **V. Market Hours Only** | NSE hours, respect API limits | ✅ PASS - Scheduler checks market hours, exponential backoff for rate limits |

### ✅ Architecture Standards Compliance

| Standard | Requirement | Plan Compliance |
|----------|-------------|-----------------|
| **Technology Stack** | Python, Kite Connect, file-based, scheduler | ✅ PASS - All specified technologies used |
| **Security** | Env vars for creds, no hardcoding, no creds in alerts | ✅ PASS - Environment variables for Kite/SMTP, security checklist in code quality |
| **Observability** | Run logging, API monitoring, LLM tracking, audit trail | ✅ PASS - Comprehensive logging infrastructure + LLM usage tracker |
| **Code Quality** | Independent testability, graceful failures, validation | ✅ PASS - Each agent testable, error handling per requirement |
| **Data Flow** | Orchestrator → Market → Position → Strategy → Alert → Exit | ✅ PASS - Exact sequence implemented in main orchestration loop |

### ⚠️ Potential Concerns (None - All Resolved)

No constitutional violations. All requirements align with principles and standards.

## Project Structure

### Documentation (this feature)

```text
specs/001-calendar-spread-advisor/
├── plan.md              # This file (Phase 0-1 output)
├── research.md          # Phase 0 output (technology decisions)
├── data-model.md        # Phase 1 output (entities & state)
├── quickstart.md        # Phase 1 output (validation scenarios)
├── contracts/           # Phase 1 output (agent interfaces)
│   ├── market_research_agent.md
│   ├── position_monitor_agent.md
│   ├── strategy_advisor_agent.md
│   └── alert_engine_agent.md
├── checklists/
│   └── requirements.md  # Already created (specification quality)
└── tasks.md             # Phase 2 output (NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
OptionsAnalysis/
├── main.py                       # Orchestrator entry point + CLI
├── config/
│   ├── settings.yaml            # System configuration
│   ├── trading_rules.yaml       # Entry/exit rules, thresholds
│   └── .env.example             # Environment variable template
├── agents/
│   ├── __init__.py
│   ├── base_agent.py            # Base class with logging, LLM tracking
│   ├── orchestrator.py          # Pipeline coordinator
│   ├── market_research.py       # Market regime analysis (LLM)
│   ├── position_monitor.py      # Position fetching, Greeks calc (deterministic)
│   ├── strategy_advisor.py      # Entry signals & adjustments (LLM)
│   └── alert_engine.py          # Deduplication & email alerts (hybrid)
├── utils/
│   ├── __init__.py
│   ├── kite_client.py           # Kite Connect API wrapper
│   ├── greeks_calculator.py     # Black-Scholes Greeks
│   ├── llm_tracker.py           # Token usage tracking
│   ├── usage_reporter.py        # ✅ Already implemented
│   ├── config_loader.py         # YAML configuration loader
│   ├── market_hours.py          # NSE market hours checker
│   └── email_sender.py          # SMTP email wrapper
├── models/
│   ├── __init__.py
│   ├── market_data.py           # Market Data Snapshot dataclass
│   ├── position.py              # Calendar Spread Position dataclass
│   ├── recommendation.py        # Entry/Adjustment Recommendation dataclass
│   └── alert.py                 # Alert Record dataclass
├── state/
│   └── last_alerts.json         # Alert deduplication state (auto-generated)
├── logs/
│   ├── run_YYYY-MM-DD_HH-MM-SS.log
│   └── llm_usage/
│       ├── YYYY-MM-DD.json
│       └── usage_summary.json
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures
│   ├── unit/
│   │   ├── test_greeks.py
│   │   ├── test_kite_client.py
│   │   ├── test_market_hours.py
│   │   └── test_config_loader.py
│   ├── integration/
│   │   ├── test_market_research_agent.py
│   │   ├── test_position_monitor_agent.py
│   │   ├── test_strategy_advisor_agent.py
│   │   └── test_alert_engine_agent.py
│   └── e2e/
│       └── test_full_pipeline.py
├── .gitignore                   # Exclude state/, logs/, .env
├── requirements.txt             # Python dependencies
├── README.md                    # ✅ Already created
└── docs/
    ├── CLI_USAGE.md             # ✅ Already created
    ├── SAMPLE_USAGE_REPORT.md   # ✅ Already created
    └── LLM_TRACKING_SUMMARY.md  # ✅ Already created
```

**Structure Decision**: Single project (Option 1) selected. This is a monolithic scheduled batch system, not a web service or mobile app. All agents run in a single Python process orchestrated by main.py. File-based architecture eliminates need for separate backend/frontend or multi-service deployment.

## Complexity Tracking

> **Not Applicable** - No constitutional violations requiring justification.

All design decisions align with constitutional principles:
- Multi-agent architecture mandated by Constitution III
- File-based storage mandated by Constitution II
- Hybrid LLM + deterministic approach is implementation detail, not complexity
- Python standard library + minimal dependencies keeps complexity low
