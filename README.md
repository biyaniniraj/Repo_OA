# Calendar Spread Advisor System

**Version**: 1.0.0-alpha  
**Status**: Specification Phase  
**Constitution**: v1.3.0

---

## 📋 Overview

Multi-agent advisory system for calendar spread options trading analysis. Monitors market conditions, analyzes positions, recommends strike rates, and sends email alerts for adjustments.

**Key Principle**: Advisory-only, no auto-execution. All trades require manual review and execution.

---

## 🎯 Features

### Core Capabilities
- ✅ **Market Regime Analysis** - Identifies trending/sideways/volatile conditions
- ✅ **Entry Signal Generation** - Suggests calendar spread opportunities when no positions exist
- ✅ **Position Monitoring** - Tracks active positions with real-time Greeks and P&L
- ✅ **Adjustment Recommendations** - Alerts on profit targets, stop losses, spot moves, IV spikes
- ✅ **Email Notifications** - Smart deduplication prevents alert fatigue
- ✅ **LLM Usage Tracking** - Monitor token costs and optimize spending

### Technical Architecture
- **Multi-Agent Design**: Orchestrator + Market Research + Position Monitor + Strategy Advisor + Alert Engine
- **File-Based Storage**: YAML configs, JSON state - no database
- **Hybrid AI**: LLM for strategy/reasoning, deterministic code for calculations
- **Market Hours Only**: Runs 9:15 AM - 3:30 PM IST, respects API limits

---

## 📂 Project Structure

```
OptionsAnalysis/
├── .specify/                     # Spec-driven development artifacts
│   └── memory/
│       └── constitution.md       # Project principles (v1.3.0)
├── specs/
│   └── 001-calendar-spread-advisor/
│       ├── spec.md              # Feature specification
│       └── checklists/
│           └── requirements.md   # Quality checklist
├── main.py                       # CLI entry point
├── config/
│   └── settings.yaml            # System configuration (TBD)
├── agents/                       # Agent implementations (TBD)
│   ├── market_research.py
│   ├── position_monitor.py
│   ├── strategy_advisor.py
│   └── alert_engine.py
├── utils/                        # Utilities
│   ├── llm_tracker.py           # Token usage tracking (TBD)
│   ├── usage_reporter.py        # ✅ Report generation
│   ├── kite_client.py           # Kite Connect wrapper (TBD)
│   └── greeks_calculator.py     # Black-Scholes Greeks (TBD)
├── logs/
│   ├── llm_usage/               # Token usage logs
│   │   ├── YYYY-MM-DD.json
│   │   └── usage_summary.json
│   └── run_*.log                # System logs (TBD)
├── state/
│   └── last_alerts.json         # Alert deduplication (TBD)
└── docs/
    ├── CLI_USAGE.md             # ✅ CLI command reference
    ├── SAMPLE_USAGE_REPORT.md   # ✅ Example reports
    └── LLM_TRACKING_SUMMARY.md  # ✅ Implementation guide
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8+
- Kite MCP configured in Claude Code (OAuth authentication - no manual credentials needed)
- SMTP email account (Gmail/SendGrid)

### 2. Installation
```bash
# Clone/navigate to project
cd OptionsAnalysis

# Install dependencies
pip install -r requirements.txt

# Validate setup
python3 main.py --validate
```

### 3. Configuration
Set environment variables:
```bash
# NOTE: KITE_* credentials NOT needed - using Kite MCP with OAuth
export SMTP_HOST="smtp.gmail.com"
export SMTP_USER="your_email@gmail.com"
export SMTP_PASSWORD="your_app_password"
export ALERT_RECIPIENT="trader@example.com"
```

### 4. Run System
```bash
# Via Claude Code conversation (recommended)
"Analyze NIFTY calendar spreads"

# Or via Python CLI (needs MCP integration update)
python3 main.py
```

---

## 📊 LLM Usage Tracking

### View Reports
```bash
# 7-day summary
python3 main.py --usage-report

# Today's details
python3 main.py --usage-report --type daily

# Cost alerts
python3 main.py --usage-report --type alert

# Export to CSV
python3 main.py --usage-report --export-csv usage_data.csv
```

### Expected Costs
- **Per Session**: ~$0.023
- **Per Day**: ~$0.56 (24 sessions during market hours)
- **Per Month**: ~$16.68
- **Per Year**: ~$200

See `docs/LLM_TRACKING_SUMMARY.md` for optimization strategies.

---

## 📖 Documentation

| Document | Description |
|----------|-------------|
| `.specify/memory/constitution.md` | Project principles and architecture standards |
| `specs/001-calendar-spread-advisor/spec.md` | Feature specification with user stories |
| `docs/CLI_USAGE.md` | Complete CLI command reference |
| `docs/SAMPLE_USAGE_REPORT.md` | Example usage reports and interpretations |
| `docs/LLM_TRACKING_SUMMARY.md` | Token tracking implementation guide |
| `DESIGN_NOTES.md` | Original design discussions |

---

## 🔧 Development Status

### ✅ Completed
- [x] Constitution (v1.3.0)
- [x] Feature specification
- [x] CLI framework with usage reporting
- [x] Usage reporter implementation
- [x] Documentation suite

### 🚧 In Progress
- [ ] Core agent implementations
- [ ] LLM tracker integration
- [ ] Kite Connect client wrapper
- [ ] Greeks calculator
- [ ] Configuration management

### 📋 Planned
- [ ] Alert deduplication engine
- [ ] Email notification system
- [ ] Testing framework
- [ ] Deployment automation
- [ ] Performance monitoring

---

## 🎯 Next Steps

### For Implementation (/speckit-plan)
Ready to proceed with implementation planning:
```bash
# Generate implementation plan from specification
# This will create detailed technical design and task breakdown
```

### For Development
1. Implement `utils/llm_tracker.py`
2. Create agent base class with tracking
3. Implement Kite Connect client wrapper
4. Build Greeks calculator
5. Develop individual agents
6. Integration testing
7. Production deployment

---

## 📐 Constitutional Principles

### Core Values
1. **Advisory-Only** - Never auto-execute trades
2. **File-Based** - No databases, YAML configs, JSON state
3. **Multi-Agent** - Specialized agents with clear boundaries
4. **Calendar Spread Focus** - Strategy-specific analysis
5. **Market Hours Only** - Respects NSE hours and API limits

### Observability Requirements
- Run logging with timestamps and outcomes
- API monitoring with rate limit tracking
- LLM token usage tracking with 7-day rolling summary
- Alert audit trail for review and improvement
- Error tracking with full context

See constitution for complete details: `.specify/memory/constitution.md`

---

## 🤝 Contributing

This project follows spec-driven development:
1. All changes must align with constitutional principles
2. Features require specifications before implementation
3. Quality checklists validate completeness
4. LLM usage is tracked and optimized

---

## 📞 Support

- **Documentation**: Check `docs/` directory
- **Constitution**: `.specify/memory/constitution.md`
- **Specification**: `specs/001-calendar-spread-advisor/spec.md`
- **CLI Help**: `python3 main.py --help`
- **Validation**: `python3 main.py --validate`

---

## ⚖️ License

[To be determined]

---

## ⚠️ Disclaimer

This is an advisory system only. All trading recommendations must be manually reviewed before execution. The system does not place trades automatically. Options trading carries significant risk - trade at your own risk.

---

**Last Updated**: 2026-11-27  
**Constitution Version**: 1.3.0  
**Specification**: 001-calendar-spread-advisor (Validated)
