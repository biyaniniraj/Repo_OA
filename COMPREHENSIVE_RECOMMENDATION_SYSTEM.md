# Comprehensive Calendar Spread Recommendation System

**Created**: 2026-11-28  
**Status**: Implementation Complete (Ready for Integration)

---

## Overview

Built a **multi-factor strike selection engine** that evaluates calendar spread opportunities across **6 major factor categories** with **18 individual metrics**.

---

## Architecture

```
recommendation_engine.py (Orchestrator)
    ↓
├─ strike_scorer.py (Multi-factor scoring)
│   ↓
│   └─ scoring_weights.yaml (Configurable weights)
│
├─ greeks_calculator.py (Black-Scholes Greeks)
│
└─ recommendation_email.py (Enhanced presentation)
```

---

## Scoring Factors (100% Total Weight)

### 1. **Liquidity (25%)**
   - **Front Leg OI** (10%): Target 50k+
   - **Back Leg OI** (10%): Target 100k+
   - **Bid-Ask Spread** (5%): Target ₹2 or less

### 2. **Positioning (25%)**
   - **ATM Distance** (15%): Closer to ATM = higher score
   - **Moneyness Preference** (10%): ATM=100, slight OTM=85, ITM=70

### 3. **Greeks & Risk (20%)**
   - **Net Theta** (10%): Higher positive theta preferred
   - **Net Vega** (5%): Positive vega exposure desired
   - **Net Delta** (5%): Near-zero for neutrality

### 4. **Economics (15%)**
   - **Net Debit** (6.75%): Optimal ~₹10k per lot
   - **Margin Efficiency** (5.25%): Net debit / total capital
   - **Risk/Reward Potential** (3%): Estimated profit / max loss

### 5. **Volatility (10%)**
   - **IV Percentile** (5%): Lower IV for entry
   - **IV Skew** (3%): Front vs Back IV ratio
   - **IV Term Structure** (2%): Normal vs inverted

### 6. **Technical (5%)**
   - **Support/Resistance** (3%): Proximity to key levels (TODO)
   - **Max Pain** (2%): Distance from max pain strike (TODO)

---

## Bonus Adjustments

- **Round Number**: +5 points for strikes ending in 00 (25500, 26000)
- **Liquidity Tiers**:
  - Exceptional (OI > 200k both legs): +15 points
  - Excellent (OI > 100k): +10 points
  - Good (OI > 50k): +5 points
- **Volume Surge**: +10 if today's volume > 2x average (TODO)
- **OI Increase**: +5 if OI up from yesterday (TODO)

---

## Strike Selection Logic

### Phase 1: Candidate Identification
```python
1. Find ATM strike (round spot to nearest 50)
2. Include ATM ±200 (9 strikes total)
3. Find top 5 strikes by front leg OI
4. Find top 5 strikes by back leg OI
5. Merge and deduplicate → ~15-20 candidates
```

### Phase 2: Data Enrichment
```python
For each candidate:
1. Fetch front leg data (price, OI, volume)
2. Fetch back leg data
3. Calculate net debit and margin
4. Estimate IV from market prices
5. Calculate Greeks (delta, theta, vega, gamma)
```

### Phase 3: Scoring & Ranking
```python
1. Score across all 6 factor categories
2. Apply weighted combination
3. Add bonuses (round numbers, liquidity tiers)
4. Filter by minimum requirements
5. Rank by total score
6. Return top 3
```

---

## Key Files Created

### 1. `config/scoring_weights.yaml`
- **Purpose**: Centralized scoring configuration
- **Customizable**: All weights and thresholds
- **Features**: Subfactor breakdown, minimum requirements, bonus rules

### 2. `agents/strike_scorer.py`
- **Purpose**: Multi-factor scoring engine
- **Functions**:
  - `score_strike()`: Calculate composite score
  - `_score_liquidity()`, `_score_positioning()`, etc.
  - `rank_strikes()`: Sort and assign tiers

### 3. `utils/greeks_calculator.py`
- **Purpose**: Black-Scholes Greeks calculation
- **Functions**:
  - `calculate_all()`: Delta, theta, vega, gamma, rho
  - `estimate_iv_from_price()`: Newton-Raphson IV solver
- **Features**: Handles both CE and PE, daily theta

### 4. `agents/recommendation_engine.py`
- **Purpose**: End-to-end recommendation orchestration
- **Functions**:
  - `generate_recommendations()`: Main entry point
  - `_identify_candidates()`: Smart strike selection
  - `format_comparison_table()`: HTML output

### 5. `utils/recommendation_email.py` (Enhanced)
- **Purpose**: Detailed email presentation
- **Features**:
  - Capital requirements (net debit + margin)
  - Factor score breakdowns
  - Comparison tables
  - Capital allocation guide

---

## What's Different from Before

### ❌ Old Logic (Simple)
```python
1. Pick ATM strike
2. Check if OI > 1000
3. Done
```

### ✅ New Logic (Comprehensive)
```python
1. Evaluate 15-20 candidate strikes
2. Score across 18 metrics
3. Balance liquidity vs theta vs economics
4. Greeks-based risk assessment
5. Rank by composite score
6. Present top 3 with comparison
```

---

## Integration Requirements

### Dependencies to Add
```bash
pip install scipy  # For norm.cdf(), norm.pdf() in Greeks
```

### Configuration
All weights are in `config/scoring_weights.yaml` - **fully customizable**.

**Example adjustments:**
```yaml
# Give more weight to liquidity
liquidity:
  total_weight: 0.35  # Was 0.25

# Care less about technical analysis
technical:
  total_weight: 0.00  # Was 0.05
```

---

## Sample Output

### Recommendation Email Will Include:

#### 1. **Top 3 Recommendations** (ranked by score)
```
Recommendation #1: NIFTY 25500 PE Calendar
Score: 87.3 / 100
- Liquidity: 24.1 / 25 ✅✅ (Exceptional OI)
- Positioning: 20.5 / 25 ✅ (Slight OTM)
- Greeks: 17.2 / 20 ✅ (High theta, positive vega)
- Economics: 13.8 / 15 ✅ (Good efficiency)
- Volatility: 8.1 / 10 ✅
- Technical: 2.5 / 5

Capital Required: ₹81,698
Net Theta: +12.5 per day
Net Vega: +48.3
```

#### 2. **Strike Comparison Table**
```
Strike | Front OI | Back OI   | Net Debit | Score | Status
25400  | 65,000   | 185,000   | ₹8,950    | 72.3  | 
25500  | 186,745  | 1,058,135 | ₹9,698    | 87.3  | ✅ Rank #1
25600  | 61,750   | 77,220    | ₹9,458    | 78.5  | ✅ Rank #2
25700  | 117,975  | 74,490    | ₹10,250   | 74.1  | ✅ Rank #3
25800  | 55,000   | 68,000    | ₹11,100   | 68.9  |
```

#### 3. **Factor Breakdown** (for each recommendation)
Shows exactly why each strike scored what it did.

#### 4. **Greeks Summary**
```
Front Leg: Delta=-0.42, Theta=-8.2, Vega=15.3
Back Leg:  Delta=-0.38, Theta=+4.3, Vega=63.6
Net:       Delta=-0.04, Theta=+12.5, Vega=+48.3
```

---

## What's NOT Yet Implemented

### Phase 2 Features (Near-term):
1. ✅ OI comparison
2. ✅ Greeks calculation  
3. ✅ Net debit comparison
4. ⏳ **IV Percentile** - Need historical IV data API
5. ⏳ **Volume surge detection** - Need intraday volume tracking
6. ⏳ **OI change tracking** - Need yesterday vs today OI diff

### Phase 3 Features (Future):
7. ⏳ **Support/Resistance** - Technical analysis engine
8. ⏳ **Max Pain calculation** - PCR analysis
9. ⏳ **Real bid/ask spreads** - Need quote API (not option_chain)
10. ⏳ **Backtesting** - Historical performance validation

---

## Configuration Examples

### Conservative Trader (Prioritize Liquidity)
```yaml
liquidity:
  total_weight: 0.40  # 40% on liquidity
positioning:
  total_weight: 0.15
greeks:
  total_weight: 0.15
economics:
  total_weight: 0.20
volatility:
  total_weight: 0.10
```

### Aggressive Trader (Prioritize Greeks/Returns)
```yaml
liquidity:
  total_weight: 0.15
positioning:
  total_weight: 0.20
greeks:
  total_weight: 0.35  # 35% on Greeks
economics:
  total_weight: 0.20  # 20% on returns
volatility:
  total_weight: 0.10
```

### ATM Purist (Prioritize Positioning)
```yaml
liquidity:
  total_weight: 0.20
positioning:
  total_weight: 0.40  # 40% on ATM proximity
greeks:
  total_weight: 0.20
economics:
  total_weight: 0.15
volatility:
  total_weight: 0.05
```

---

## Next Steps

### To Use This System:

1. **Install dependency**:
   ```bash
   pip install scipy
   ```

2. **Test Greeks calculator**:
   ```python
   from utils.greeks_calculator import get_calculator
   
   calc = get_calculator()
   greeks = calc.calculate_all(
       spot_price=25607,
       strike=25600,
       days_to_expiry=17,
       volatility=0.15,
       option_type="PE"
   )
   print(greeks)
   ```

3. **Test scoring engine**:
   ```python
   from agents.strike_scorer import StrikeScorer, StrikeData
   
   scorer = StrikeScorer()
   # Create StrikeData... (see recommendation_engine.py)
   scored = scorer.score_strike(strike_data)
   print(f"Score: {scored.total_score}")
   ```

4. **Generate recommendations** (full integration):
   ```python
   from agents.recommendation_engine import RecommendationEngine
   
   engine = RecommendationEngine()
   recommendations = engine.generate_recommendations(
       spot_price=25607,
       option_chain_front=front_data,
       option_chain_back=back_data,
       front_expiry="2026-12-15",
       back_expiry="2027-01-25",
       front_days=17,
       back_days=58,
       option_type="PE",
       top_n=3
   )
   ```

5. **Send enhanced email** with comparison tables and factor breakdowns

---

## Benefits

✅ **Data-driven**: 18 metrics vs 1 (OI only)  
✅ **Transparent**: See exactly why each strike scored what it did  
✅ **Configurable**: Adjust weights to match your trading style  
✅ **Comprehensive**: Liquidity + Greeks + Economics + Volatility  
✅ **Comparative**: Shows top OI strikes vs recommendations  
✅ **Educational**: Learn what makes a good calendar spread  

---

**Status**: Ready for integration and testing  
**Customization**: Fully configurable via YAML  
**Extensibility**: Easy to add new factors
