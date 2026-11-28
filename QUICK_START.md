# Quick Start Guide - Calendar Spread Advisor with Kite MCP

**Last Updated**: 2026-11-28  
**Status**: ✅ Ready to Use

---

## ⚡ 30-Second Start

Just talk to Claude Code:

```
"Analyze NIFTY calendar spreads for this week"
```

That's it! Claude will handle everything.

---

## 🎯 Common Commands

### Analysis
```
"Find calendar spread opportunities on NIFTY"
"Analyze BANKNIFTY calendar spreads"
"Show me the best calendar spreads right now"
"Calculate Greeks for 25600 CALL calendar spread"
```

### Monitoring
```
"Check my calendar spread positions"
"Check for adjustment triggers"
"Calculate P&L for my positions"
"Alert me if NIFTY moves more than 2.5%"
```

### Data Fetching
```
"Get NIFTY spot price"
"Fetch option chain for December expiry"
"Show me quotes for 25600 CE in both months"
"What expiries are available for NIFTY?"
```

### Reports
```
"Generate daily calendar spread report"
"Create advisory email for calendar spreads"
"Save analysis to file"
"Export recommendations as JSON"
```

---

## 📋 Before You Start

### ✅ Already Configured
- [x] Kite MCP server connected
- [x] Session authenticated
- [x] Integration tested
- [x] Documentation ready

### ⚠️ Pre-Trading Checklist
- [ ] Market hours (9:15 AM - 3:30 PM IST)
- [ ] Kite session valid (check: "check kite session")
- [ ] Sufficient margin available
- [ ] Risk limits defined

---

## 🔄 Typical Workflow

### Morning (9:15 AM)
```
You: "Check kite session and analyze NIFTY calendar spreads"

Claude:
✅ Session valid
📊 NIFTY at 25,607
📋 Found 3 opportunities
📧 Advisory generated
```

### Every 15 Minutes (9:30 AM - 3:15 PM)
```
You: "Check my positions for triggers"

Claude:
📈 Position 1: +12% P&L
📈 Position 2: -8% P&L  
✅ No triggers
```

### End of Day (3:30 PM)
```
You: "Generate daily report"

Claude:
📊 Summary: 3 positions, +₹8,500 P&L
📈 Best: 25600 CE spread +18%
📉 Worst: 25800 CE spread -5%
💡 Recommendations for tomorrow
```

---

## 🎓 Key Concepts

### What is a Calendar Spread?
- **Sell** near-month option (expires soon)
- **Buy** far-month option (same strike)
- Profit from time decay difference
- Works best in sideways markets

### When to Use
✅ Low volatility  
✅ Sideways/neutral outlook  
✅ 2-5 days to near expiry  
✅ 30-90 days to far expiry  

### When to Avoid
❌ High volatility (VIX > 25)  
❌ Strong trending market  
❌ Major events pending  
❌ Poor liquidity  

---

## 💰 Cost Expectations

### Trading Costs
- Net debit per spread: ₹3,500 - ₹6,000
- Lot size: 65 (NIFTY)
- Capital per position: ₹227,500 - ₹390,000

### System Costs
- MCP calls: **FREE**
- LLM analysis: ~$0.56/day (~₹47/day)
- Monthly: ~₹1,400 for analysis

**Total monthly cost: ~₹1,400 (analysis only)**

---

## 🚨 Risk Management

### Position Limits
- Max 3 calendar spreads at once
- Max 1 lot per spread (for starters)
- Total capital at risk: < 10% of portfolio

### Stop Losses
- Hard stop: -50% of net debit
- Trailing stop: 30% profit target
- Time stop: Exit day before near expiry

### Trigger Alerts
- Spot moves > 2.5%
- P&L hits +30% or -50%
- IV spikes > 20%
- 1 day to near expiry

---

## 🔧 Troubleshooting

### "Session expired"
```
Solution:
1. Close Claude Desktop
2. Reopen Claude Desktop  
3. Try again (OAuth will trigger)
```

### "No recommendations"
```
Check:
- Market hours?
- Liquidity filters too strict?
- Recent data fetched?
Try: "relax filters and analyze again"
```

### "Rate limited"
```
Solution: Wait 60 seconds
MCP handles this automatically
```

---

## 📚 Documentation Index

### Getting Started
- `QUICK_START.md` ← You are here
- `INTEGRATION_COMPLETE.md` - Setup summary
- `README.md` - Project overview

### Detailed Guides
- `KITE_MCP_INTEGRATION.md` - Complete MCP guide
- `data/live_analysis_example.md` - Real example
- `IMPLEMENTATION_PROGRESS.md` - Development status

### Scripts
- `demo_mcp_integration.py` - Demo workflow
- `analyze_calendar_spreads.py` - Analysis script
- `main.py` - Original CLI (needs updating)

---

## 🎯 Your First Analysis (Step-by-Step)

### 1. Check Session
```
You: "check kite session status"
```
Expected: ✅ Session valid

### 2. Get Market Data
```
You: "get NIFTY spot price and option chain"
```
Expected: Spot price and strikes list

### 3. Analyze Opportunities
```
You: "analyze calendar spread opportunities from this data"
```
Expected: 0-3 recommendations with metrics

### 4. Review Recommendations
```
You: "explain the top recommendation in detail"
```
Expected: Detailed breakdown with entry/exit plan

### 5. Save for Later
```
You: "save this analysis to data/analysis.json"
```
Expected: File saved confirmation

---

## 🤖 Auto Mode

For hands-off operation:

```
You: "Monitor my NIFTY calendar spreads every 15 minutes 
     and alert me if any trigger is detected"
```

Claude will:
- Check positions every 15 mins
- Calculate P&L and Greeks
- Detect triggers automatically
- Alert only when action needed
- Run during market hours only

---

## 💡 Pro Tips

### Optimize Costs
- Batch fetch data once, analyze multiple strategies
- Cache regime analysis for 60 minutes
- Use scheduled checks (every 15 mins) not continuous

### Improve Accuracy
- Always verify liquidity before entry
- Check actual bid-ask spreads
- Compare with historical patterns
- Cross-reference with technical charts

### Stay Disciplined
- Follow your stop losses
- Don't chase trades
- Keep position sizes consistent
- Review end-of-day always

---

## 📞 Get Help

### In Claude Code
```
"Show me help for Kite MCP"
"What MCP tools are available?"
"Explain how calendar spreads work"
```

### MCP Documentation
```
You: "call mcp__kite__help with key='/'"
```

### This Project
```
You: "Show me the README"
You: "What's in IMPLEMENTATION_PROGRESS.md?"
```

---

## ✅ Status Check

Run this anytime to verify everything works:

```
You: "Run full system check:
     1. Verify kite session
     2. Fetch test data
     3. Run sample analysis
     4. Generate test report"
```

Expected output:
✅ Session active  
✅ Data fetched  
✅ Analysis complete  
✅ Report generated  

---

## 🚀 You're Ready!

**Everything is set up. Just start talking to Claude Code!**

Try this now:
```
"Analyze NIFTY calendar spreads and show me the best opportunity"
```

---

**Happy Trading! 📈**

*Remember: This is advisory only. Always do your own analysis before trading.*
