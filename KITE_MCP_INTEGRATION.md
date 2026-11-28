# Kite MCP Integration Guide

**Last Updated**: 2026-11-28

## Overview

This guide explains how to use Kite MCP tools with the Calendar Spread Advisor system running in Claude Code.

## Why Kite MCP Instead of Python SDK?

**We are NOT using the KiteConnect Python SDK. Here's why MCP is better:**

### ❌ Problems with KiteConnect Python SDK
- Manual access token management (expires daily)
- Need to handle token refresh yourself
- Requires environment variables and secrets
- Tight coupling to Python code
- Complex error handling for auth failures

### ✅ Advantages of Kite MCP
- No manual access token management
- Automatic session refresh via OAuth (7-day sessions)
- Built-in approval workflows for order placement
- Works seamlessly across all Claude Code environments (Desktop, CLI, IDE, Web)
- Session persists across conversations
- Direct integration with Claude's reasoning for analysis
- Natural language interface - no code needed
- Zero configuration required

## Available MCP Tools

### 1. Session Management
```python
# Check session status
mcp__kite__session(mode='status')

# Logout (invalidate session)
mcp__kite__session(mode='logout')
```

### 2. Portfolio & Positions
```python
# Get user profile
mcp__kite__portfolio(mode='profile')

# Get margins and funds
mcp__kite__portfolio(mode='margins')

# Get holdings
mcp__kite__portfolio(mode='holdings', type='full')  # or 'summary', 'compact'

# Get positions
mcp__kite__portfolio(mode='positions')
```

### 3. Market Data
```python
# Get quotes for instruments
mcp__kite__market(
    mode='quote',
    instruments=['NSE:NIFTY 50', 'NFO:NIFTY24DEC22000CE']
)

# Get last traded price only (lighter)
mcp__kite__market(
    mode='ltp',
    instruments=['NSE:NIFTY 50']
)

# Get option chain
mcp__kite__market(
    mode='option_chain',
    underlying='NIFTY',
    exchange='NFO',
    expiry='2024-12-26'  # Optional, defaults to nearest expiry
)

# Search instruments
mcp__kite__market(
    mode='search',
    search_mode='search',
    query='NIFTY',
    filter_on='name'
)

# Get historical data
mcp__kite__market(
    mode='historical',
    instrument_token=256265,  # NIFTY 50
    from_date='2024-11-01',
    to_date='2024-11-28',
    interval='day',
    oi=True  # Include open interest
)
```

### 4. Orders
```python
# List today's orders
mcp__kite__orders(mode='list')

# Place order (requires approval)
mcp__kite__orders(
    mode='place',
    exchange='NFO',
    tradingsymbol='NIFTY24DEC22000CE',
    transaction_type='BUY',
    quantity=50,
    order_type='LIMIT',
    price=150.0,
    product='NRML',
    variety='regular',
    approval_method='auto'  # or 'browser' for mobile clients
)

# Check approval status
mcp__kite__orders(
    mode='approval_status',
    approval_id='<approval_id_from_response>'
)

# Modify order
mcp__kite__orders(
    mode='modify',
    order_id='<order_id>',
    variety='regular',
    price=145.0
)

# Cancel order
mcp__kite__orders(
    mode='cancel',
    order_id='<order_id>',
    variety='regular'
)
```

### 5. GTT (Good Till Triggered)
```python
# List GTT orders
mcp__kite__gtt(mode='list')

# Place GTT
mcp__kite__gtt(
    mode='place',
    trigger_type='single',
    exchange='NFO',
    tradingsymbol='NIFTY24DEC22000CE',
    transaction_type='SELL',
    quantity=50,
    trigger_value=180.0,
    limit_price=180.0,
    last_price=150.0,
    product='NRML'
)
```

## Integration Patterns

### Pattern 1: Run Analysis in Claude Code

The easiest way is to run your analysis directly within Claude Code conversations:

**Example:**
```
You: "Analyze NIFTY calendar spread opportunities for December/January expiries"

Claude will:
1. Fetch NIFTY spot price using mcp__kite__market
2. Get option chains for both expiries
3. Calculate Greeks for potential spreads
4. Generate recommendations based on your trading rules
5. Format as email-ready advisory
```

### Pattern 2: Hybrid Approach (Recommended)

Keep your Python agents but use Claude Code + MCP for data fetching:

**agents/kite_mcp_bridge.py:**
```python
"""Bridge between Python agents and Kite MCP tools."""

import json
from typing import Dict, List, Any

class KiteMCPBridge:
    """
    Provides data fetching interface for agents.
    
    In Claude Code context, this module's functions become 
    instructions for Claude to call MCP tools and return results.
    """
    
    @staticmethod
    def get_spot_price(symbol: str) -> float:
        """Get current spot price for symbol."""
        # Claude will call: mcp__kite__market(mode='ltp', instruments=[f'NSE:{symbol}'])
        raise NotImplementedError("Call via Claude Code MCP")
    
    @staticmethod
    def get_option_chain(underlying: str, expiry: str = None) -> Dict[str, Any]:
        """Get option chain data."""
        # Claude will call: mcp__kite__market(mode='option_chain', underlying=underlying, expiry=expiry)
        raise NotImplementedError("Call via Claude Code MCP")
    
    @staticmethod
    def get_positions() -> List[Dict[str, Any]]:
        """Get current positions."""
        # Claude will call: mcp__kite__portfolio(mode='positions')
        raise NotImplementedError("Call via Claude Code MCP")
```

### Pattern 3: File-Based Communication

Your agents write data requests to files, Claude Code reads them and executes MCP calls:

**data_requests/fetch_queue.json:**
```json
{
  "pending": [
    {
      "id": "req_001",
      "type": "option_chain",
      "params": {
        "underlying": "NIFTY",
        "expiry": "2024-12-26"
      }
    }
  ]
}
```

Claude Code monitors this file, executes requests, and writes results to `data_responses/`.

## Workflow Examples

### Example 1: Entry Signal Generation

```bash
# In Claude Code conversation
You: "Check for calendar spread entry opportunities on NIFTY"

# Claude will:
# 1. Check session status
# 2. Get current NIFTY spot
# 3. Fetch near and far month option chains
# 4. Filter by liquidity (OI > 1000, volume > 100)
# 5. Calculate Greeks for potential spreads
# 6. Generate 0-3 recommendations
# 7. Format as advisory email
```

### Example 2: Position Monitoring

```bash
You: "Monitor my active calendar spread positions and check for adjustment triggers"

# Claude will:
# 1. Fetch positions via mcp__kite__portfolio(mode='positions')
# 2. Identify calendar spreads (matching strike, different expiries)
# 3. Get current quotes for each leg
# 4. Calculate P&L and Greeks
# 5. Check triggers:
#    - Profit target (30%)
#    - Stop loss (-50%)
#    - Spot movement (2.5%)
#    - IV spike (20%+)
# 6. Generate adjustment recommendations if triggered
# 7. Format alert with priority level
```

### Example 3: Automated Scheduled Runs

Create a simple runner script:

**run_advisor.sh:**
```bash
#!/bin/bash

# Run every 15 minutes during market hours via cron
# Requires Claude Code CLI

echo "Running calendar spread advisor..."

# Use SendMessage to send task to Claude Code session
claude-code message "Check NIFTY calendar spread positions and opportunities. 
If any triggers detected, generate advisory email to nirajbiyani@yahoo.co.in"

# Or use the ! prefix to run in existing session
# ! python3 check_positions.py
```

## Session Management

### Check Session Status
```bash
# In Claude Code
You: "check kite session status"

# Claude responds with:
# - authenticated: true/false
# - kite_session_expired: true/false  
# - expires_at: timestamp
# - refresh_available: true/false
```

### Handle Expired Sessions

When session expires:
1. Close Claude Desktop app
2. Reopen Claude Desktop
3. Next MCP call will trigger OAuth re-auth
4. Approve in browser
5. Session refreshed automatically

## Best Practices

### 1. Session Checks
Always check session before critical operations:
```
"Check kite session first, then fetch positions"
```

### 2. Error Handling
MCP tools return structured errors - Claude can parse and retry:
```
"Try fetching option chain, if rate limited wait 5 seconds and retry"
```

### 3. Batching
Fetch multiple quotes in one call:
```python
mcp__kite__market(
    mode='quote',
    instruments=[
        'NFO:NIFTY24DEC22000CE',
        'NFO:NIFTY24DEC22000PE',
        'NFO:NIFTY25JAN22000CE',
        'NFO:NIFTY25JAN22000PE'
    ]
)
```

### 4. Approval Workflows
For order placement:
- Use `approval_method='auto'` by default
- Claude will show approval form
- User reviews and approves
- Order placed automatically
- Status tracked via approval_id

### 5. Data Persistence
Save fetched data to files for agent consumption:
```
"Fetch NIFTY option chain and save to data/nifty_option_chain.json"
```

## Cost Optimization

### MCP Calls vs LLM Calls
- MCP calls: Free (Kite API rate limits apply)
- LLM analysis: Costs tokens

**Strategy:**
1. Fetch all data via MCP in one go
2. Run LLM analysis once on complete dataset
3. Cache regime analysis (60 mins)
4. Only re-fetch changed data

### Example Optimized Flow
```python
# Efficient: One LLM call after all data fetched
data = {
    "spot": fetch_via_mcp(),
    "option_chain": fetch_via_mcp(),
    "positions": fetch_via_mcp(),
    "historical": fetch_via_mcp()
}

# Single LLM call with all context
recommendations = analyze_with_llm(data)
```

## Troubleshooting

### "Session expired"
```bash
# Check status
You: "check kite session"

# If expired, re-authenticate
# Close and reopen Claude Desktop
```

### "Rate limited"
```bash
# MCP handles this automatically with retry
# Or manually wait
You: "wait 5 seconds then try again"
```

### "Instrument not found"
```bash
# Search first
You: "search for NIFTY December 22000 call option"

# Use exact ID from search results
```

## Migration from KiteConnect SDK

### Before (kite_client.py)
```python
from utils.kite_client import get_kite_client

client = get_kite_client()
positions = client.get_positions()
```

### After (Claude Code + MCP)
```python
# In Claude Code conversation:
You: "Fetch my positions and save to data/positions.json"

# Your Python agent reads the file:
with open('data/positions.json') as f:
    positions = json.load(f)
```

## Next Steps

1. **Test MCP integration**: Try examples above in Claude Code
2. **Update agents**: Modify to read from MCP-fetched data files
3. **Create workflows**: Design conversation patterns for your use cases
4. **Automate**: Set up scheduled Claude Code sessions for monitoring

## Support

- **MCP Documentation**: Call `mcp__kite__help(key='/')` for reference
- **Session Issues**: Check `/troubleshooting/authentication`
- **Data Issues**: Check `/troubleshooting/data`
- **Order Issues**: Check reference at https://mcp.kite.trade/reference/order-approvals/

---

**Key Takeaway**: Run your analysis workflows AS CONVERSATIONS in Claude Code. Let Claude orchestrate MCP calls, data fetching, analysis, and report generation. Your Python agents become specialized calculators (Greeks, P&L) rather than orchestrators.
