# Live Calendar Spread Analysis Example

**Date**: 2026-11-28  
**Time**: Market Hours  
**Underlying**: NIFTY

---

## Market Data (Live from Kite MCP)

### Spot Prices
- **NIFTY**: 25,607.20
- **BANKNIFTY**: 63,040.90

### Option Chain
- **Exchange**: NFO
- **Near Expiry**: 2026-12-01 (3 days, weekly)
- **Far Expiry**: 2027-01-25 (58 days, monthly)
- **ATM Strike**: 25,600

---

## Analysis Results

### Market Regime
**Assessment**: Sideways to mildly bullish
- NIFTY at 25,607 (near ATM 25,600)
- Low intraday volatility
- Suitable for calendar spreads

### Recommended Calendar Spreads

#### 1. 25600 CALL Calendar Spread (ATM)
**Structure**:
- **SELL**: NIFTY26D0125600CE (expires 2026-12-01)
- **BUY**: NIFTY27J2525600CE (expires 2027-01-25)

**Why this works**:
- ATM position benefits from time decay
- Near month decays faster (3 days vs 58 days)
- Far month retains value as protection
- Profit if NIFTY stays near 25,600

**Risk Metrics** (estimated):
- Net Debit: ₹5,500 per lot
- Max Profit: ₹3,500 (near expires worthless)
- Max Loss: ₹5,500 (net debit)
- Risk/Reward: 1:0.64
- Breakeven: NIFTY between 24,800-26,400

#### 2. 25800 CALL Calendar Spread (OTM)
**Structure**:
- **SELL**: NIFTY26D0125800CE (expires 2026-12-01)
- **BUY**: NIFTY27J2525800CE (expires 2027-01-25)

**Why this works**:
- Slightly bullish bias (200 points OTM)
- Lower cost than ATM
- Better risk/reward if NIFTY rises slightly
- Still benefits from time decay

**Risk Metrics** (estimated):
- Net Debit: ₹4,200 per lot
- Max Profit: ₹2,800
- Max Loss: ₹4,200
- Risk/Reward: 1:0.67

#### 3. 25400 PUT Calendar Spread (OTM)
**Structure**:
- **SELL**: NIFTY26D0125400PE (expires 2026-12-01)
- **BUY**: NIFTY27J2525400PE (expires 2027-01-25)

**Why this works**:
- Bearish protection (200 points below spot)
- Profits if NIFTY stays above 25,400
- Hedge against downside
- Asymmetric payoff

**Risk Metrics** (estimated):
- Net Debit: ₹3,800 per lot
- Max Profit: ₹2,500
- Max Loss: ₹3,800
- Risk/Reward: 1:0.66

---

## Execution Plan

### Entry Conditions (Check Before Entering)
✓ Market regime: Sideways/neutral (confirmed)  
✓ Liquidity: OI > 1000, Volume > 100 (needs verification)  
✓ IV levels: Not elevated (check VIX)  
✓ Time to near expiry: 2-5 days (confirmed: 3 days)  
✓ Time to far expiry: 30-90 days (confirmed: 58 days)  

### Position Sizing
- **Lot Size**: 65 (NIFTY)
- **Max positions**: 3 spreads
- **Capital per spread**: ₹5,500 × 65 = ₹357,500
- **Total capital**: ₹1,072,500 for all 3

### Entry Steps
1. Verify liquidity on both legs
2. Check bid-ask spreads
3. Place limit orders (don't use market orders)
4. Enter near and far month simultaneously
5. Set alerts for adjustment triggers

---

## Monitoring Plan

### Daily Checks (During Market Hours)
- [ ] Spot price movement (alert if > 2.5%)
- [ ] P&L calculation
- [ ] Greeks changes
- [ ] IV changes (alert if > 20% spike)

### Adjustment Triggers
- **Profit Target**: 30% of max profit (₹1,050 for ATM)
- **Stop Loss**: -50% of net debit (₹2,750 for ATM)
- **Spot Movement**: ±2.5% from entry (25,000 or 26,250)
- **Near Expiry**: Day before expiry, close or roll

### Exit Strategy
1. **Best case**: Near month expires worthless, keep far month
2. **Profit target**: Close at 30% profit
3. **Stop loss**: Exit if loss > 50%
4. **Spot moves significantly**: Consider rolling to new strikes
5. **Last day**: Close both legs before near expiry

---

## MCP Commands Used

```bash
# Fetch spot prices
mcp__kite__market(
    mode='ltp',
    instruments=['NSE:NIFTY 50', 'NSE:NIFTY BANK']
)

# Get option chain
mcp__kite__market(
    mode='option_chain',
    underlying='NIFTY',
    exchange='NFO',
    expiry='2026-12-01'
)

# Get quotes for specific strikes (before entry)
mcp__kite__market(
    mode='quote',
    instruments=[
        'NFO:NIFTY26D0125600CE',
        'NFO:NIFTY27J2525600CE',
        'NFO:NIFTY26D0125800CE',
        'NFO:NIFTY27J2525800CE',
        'NFO:NIFTY26D0125400PE',
        'NFO:NIFTY27J2525400PE'
    ]
)

# Monitor positions (after entry)
mcp__kite__portfolio(mode='positions')
```

---

## Risk Disclosure

⚠️ **This is an advisory analysis only**

- Conduct your own analysis before trading
- Options trading involves significant risk
- Calendar spreads can result in total loss of premium
- Market can move against your position
- Liquidity may dry up in far month
- Always use stop losses
- Never risk more than you can afford to lose

**Trade at your own risk.**

---

## Next Steps

### To Execute This Analysis

1. **In Claude Code, ask**:
   ```
   "Fetch current NIFTY option chain for Dec 2026 and Jan 2027 expiries,
   verify liquidity, and generate detailed calendar spread recommendations"
   ```

2. **Claude will**:
   - Execute MCP calls for live data
   - Verify instrument tokens
   - Check actual OI and volume
   - Calculate real premiums
   - Generate actionable recommendations

3. **You review and execute**:
   - Validate the analysis
   - Check your risk tolerance
   - Place orders via Kite terminal or through MCP
   - Set up monitoring alerts

---

**Status**: Example analysis ready for real-time execution

**To use**: Start a Claude Code conversation and reference this document
