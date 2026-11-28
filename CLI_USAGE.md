# Calendar Spread Advisor - CLI Usage Guide

## 🚀 Running the System

### Basic Execution
```bash
python main.py
```
Runs the full calendar spread advisor pipeline:
- Fetches market data from Kite Connect
- Analyzes market regime
- Monitors positions or generates entry signals
- Sends email alerts for recommendations

---

## 📊 LLM Usage Reports

### View 7-Day Summary (Default)
```bash
python main.py --usage-report
```

Shows:
- Total tokens and costs for last 7 days
- Breakdown by task type (Market Regime, Entry Signals, Adjustments, Alerts)
- Daily cost trend
- Average tokens per session

### View Today's Detailed Report
```bash
python main.py --usage-report --type daily
```

Shows:
- All sessions from today
- Per-session token usage
- Task-level breakdown
- Success/failure counts

### View Specific Date
```bash
python main.py --usage-report --type daily --date 2026-11-25
```

### Check Cost Alerts
```bash
python main.py --usage-report --type alert
```

Checks if costs exceed configured thresholds:
- Daily threshold: $1.00 (default)
- Weekly threshold: $5.00 (default)

### Export to CSV
```bash
python main.py --usage-report --export-csv usage_data.csv
```

Exports usage data to CSV for analysis in Excel/Google Sheets/Python pandas.

### Custom Time Period
```bash
python main.py --usage-report --days 14
```

View last 14 days (instead of default 7).

---

## 🔍 System Validation

### Validate Setup
```bash
python main.py --validate
```

Checks:
- ✅ Python version (3.8+ required)
- ✅ Required directories exist
- ✅ Environment variables set
- ✅ Dependencies installed

Run this before first execution to ensure everything is configured correctly.

---

## ⚙️ Configuration

### View Current Config
```bash
python main.py --config
```

Displays current configuration values loaded from `config/settings.yaml`.

---

## 📋 Complete Examples

### Morning Routine
```bash
# Check if system is ready
python main.py --validate

# Run the advisor
python main.py

# Check if costs are within budget
python main.py --usage-report --type alert
```

### Weekly Review
```bash
# View 7-day summary
python main.py --usage-report

# Export for deeper analysis
python main.py --usage-report --export-csv weekly_usage.csv
```

### Troubleshooting High Costs
```bash
# View today's detailed breakdown
python main.py --usage-report --type daily

# Check which task types are most expensive
python main.py --usage-report --days 1
```

---

## 🎯 Usage Report Interpretation

### Cost Breakdown by Task Type

**Market Regime Analysis** (~36% of costs)
- Runs every session (24x/day)
- Analyzes if market is trending/sideways/volatile
- Optimization: Cache results for 30 minutes

**Entry Signal Generation** (~39% of costs)
- Runs only when no positions exist
- Most expensive per call (4,050 tokens avg)
- Optimization: Reduce context size in prompts

**Adjustment Recommendations** (~32% of costs)
- Runs only when positions exist
- Highest tokens per call (5,020 avg)
- Optimization: Simplify recommendation logic

**Alert Generation** (~27% of costs)
- Runs every session
- Most efficient (2,120 tokens avg)
- Keep current approach

### Daily Cost Trends

- **STABLE**: Normal operation, costs predictable
- **INCREASING**: May indicate more complex market conditions or longer prompts
- **DECREASING**: Efficiency improvements or fewer active positions

### Cost Efficiency Metric

`$0.003000 per 1K tokens` = Combined rate across input/output tokens

Lower is better. Monitor this over time to track optimization efforts.

---

## 🔐 Environment Variables

Required for system operation:

```bash
# NOTE: KITE_* credentials NOT needed - using Kite MCP with OAuth
# Kite authentication handled automatically via Claude Desktop

export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USER="your_email@gmail.com"
export SMTP_PASSWORD="your_app_password"
export ALERT_RECIPIENT="trader@example.com"
```

Add to `~/.bashrc` or `~/.zshrc` for persistence.

**Kite MCP Setup**: Configured in Claude Desktop at `~/Library/Application Support/Claude-3p/claude_desktop_config.json`

---

## 📂 File Structure

```
OptionsAnalysis/
├── main.py                        # CLI entry point
├── config/
│   └── settings.yaml              # System configuration
├── logs/
│   ├── llm_usage/                 # LLM token usage logs
│   │   ├── 2026-11-27.json       # Daily usage log
│   │   ├── 2026-11-26.json
│   │   └── usage_summary.json    # 7-day rolling summary
│   └── run_*.log                  # System execution logs
├── state/
│   └── last_alerts.json           # Alert deduplication state
├── agents/
│   ├── market_research.py         # Market regime analysis
│   ├── position_monitor.py        # Position tracking
│   ├── strategy_advisor.py        # Recommendation generation
│   └── alert_engine.py            # Alert management
└── utils/
    ├── llm_tracker.py             # Token usage tracking
    ├── usage_reporter.py          # Report generation
    ├── kite_client.py             # Kite Connect wrapper
    └── greeks_calculator.py       # Option Greeks calculation
```

---

## 🆘 Help

```bash
python main.py --help
```

Shows all available commands and options.

---

## 💡 Tips

1. **Run `--validate` first** - Catches configuration issues before they cause failures
2. **Check `--usage-report --type alert` daily** - Prevents budget overruns
3. **Export to CSV weekly** - Track trends over time in spreadsheet
4. **Optimize expensive tasks** - Focus on high-token-count operations first
5. **Monitor daily costs** - Should stabilize around $0.50-$0.60/day for 24 sessions

---

## 📞 Support

For issues or questions:
1. Check constitution: `.specify/memory/constitution.md`
2. Review specification: `specs/001-calendar-spread-advisor/spec.md`
3. Check logs: `logs/` directory
