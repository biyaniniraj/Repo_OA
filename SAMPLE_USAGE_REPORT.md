# Sample LLM Usage Report Output

## Example 1: Weekly Summary Report

```
================================================================================
📊 LLM TOKEN USAGE REPORT
================================================================================

📅 Period: 2026-11-21 to 2026-11-27 (7 days)
🕐 Last Updated: 2026-11-27T15:30:00

================================================================================
📈 OVERALL TOTALS
================================================================================
  Total Sessions:        168
  Total Tokens:          1,296,800
    - Input Tokens:      1,064,000
    - Output Tokens:     232,800
  Total Cost:            $3.8904
  Avg Tokens/Session:    7,719
  Avg Cost/Session:      $0.0232
  Avg Sessions/Day:      24.0

================================================================================
🎯 BREAKDOWN BY TASK TYPE
================================================================================

  📌 Entry Signal Generation
     Calls:              126
     Total Tokens:       510,300
     Total Cost:         $1.5309
     Avg Tokens/Call:    4,050
     % of Total Cost:    39.3%

  📌 Market Regime Analysis
     Calls:              168
     Total Tokens:       476,000
     Total Cost:         $1.4280
     Avg Tokens/Call:    2,833
     % of Total Cost:    36.7%

  📌 Adjustment Recommendation
     Calls:              84
     Total Tokens:       421,680
     Total Cost:         $1.2650
     Avg Tokens/Call:    5,020
     % of Total Cost:    32.5%

  📌 Alert Generation
     Calls:              168
     Total Tokens:       356,160
     Total Cost:         $1.0685
     Avg Tokens/Call:    2,120
     % of Total Cost:    27.5%

================================================================================
📆 DAILY BREAKDOWN
================================================================================

Date         Sessions   Tokens          Cost (USD)  
--------------------------------------------------------------------------------
2026-11-27   24         185,400         $    0.5562
2026-11-26   24         185,200         $    0.5556
2026-11-25   24         186,100         $    0.5583
2026-11-24   24         184,900         $    0.5547
2026-11-23   24         185,600         $    0.5568
2026-11-22   24         184,700         $    0.5541
2026-11-21   24         184,900         $    0.5547

================================================================================
📉 TRENDS & INSIGHTS
================================================================================
  Daily Cost Trend:      STABLE
  Avg Tokens Trend:      STABLE
  Cost Efficiency:       $0.003000 per 1K tokens

================================================================================
```

## Example 2: Daily Report

```
================================================================================
📊 DAILY LLM USAGE REPORT - 2026-11-27
================================================================================

📈 DAILY SUMMARY
--------------------------------------------------------------------------------
  Total Sessions:        24
  Total Tokens:          185,400
    - Input:             152,000
    - Output:            33,400
  Total Cost:            $0.5562
  Avg Tokens/Session:    7,725
  Avg Cost/Session:      $0.0232

🎯 BREAKDOWN BY TASK TYPE
--------------------------------------------------------------------------------
  📌 Entry Signal Generation
     Calls:              18
     Tokens:             72,900
     Cost:               $0.2187
     Avg Tokens:         4,050
     Avg Latency:        2,050ms

  📌 Market Regime Analysis
     Calls:              24
     Tokens:             68,000
     Cost:               $0.2040
     Avg Tokens:         2,833
     Avg Latency:        1,200ms

  📌 Adjustment Recommendation
     Calls:              12
     Tokens:             60,240
     Cost:               $0.1807
     Avg Tokens:         5,020
     Avg Latency:        2,300ms

  📌 Alert Generation
     Calls:              24
     Tokens:             50,880
     Cost:               $0.1526
     Avg Tokens:         2,120
     Avg Latency:        950ms

🕐 SESSION DETAILS
--------------------------------------------------------------------------------
  Session #1: run_2026-11-27_09-15-32
    Time:        2026-11-27T09:15:32 (Duration: 46s)
    Tokens:      9,120
    Cost:        $0.0274
    Tasks:       3 (Success: 3, Failed: 0)

  Session #2: run_2026-11-27_09-30-45
    Time:        2026-11-27T09:30:45 (Duration: 67s)
    Tokens:      5,020
    Cost:        $0.0151
    Tasks:       1 (Success: 1, Failed: 0)

  Session #3: run_2026-11-27_09-45-18
    Time:        2026-11-27T09:45:18 (Duration: 52s)
    Tokens:      7,890
    Cost:        $0.0237
    Tasks:       3 (Success: 3, Failed: 0)

  Session #4: run_2026-11-27_10-00-32
    Time:        2026-11-27T10:00:32 (Duration: 48s)
    Tokens:      8,100
    Cost:        $0.0243
    Tasks:       3 (Success: 3, Failed: 0)

  Session #5: run_2026-11-27_10-15-54
    Time:        2026-11-27T10:15:54 (Duration: 71s)
    Tokens:      9,850
    Cost:        $0.0296
    Tasks:       4 (Success: 4, Failed: 0)

  ... and 19 more sessions

================================================================================
```

## Example 3: Cost Alert

```
⚠️ DAILY COST ALERT: $1.2450 exceeds threshold of $1.00
⚠️ WEEKLY COST ALERT: $6.8920 exceeds threshold of $5.00
```

## Example 4: Cost Optimization Insights

Based on the reports above, you can derive insights like:

### 💡 Optimization Opportunities

**1. Entry Signal Generation is Most Expensive (39.3% of costs)**
- Average 4,050 tokens per call
- Runs 18 times/day when no positions exist
- **Optimization**: Cache market regime analysis for 30 minutes to reduce redundant analysis

**2. Adjustment Recommendations are Longest (5,020 tokens)**
- Highest token usage per call
- **Optimization**: Simplify prompts, reduce context sent to LLM

**3. Alert Generation is Cheapest (27.5% of costs)**
- Only 2,120 tokens average
- Good efficiency - keep this approach

### 📊 Cost Projections

Based on current usage:
- **Daily**: $0.56
- **Weekly**: $3.89
- **Monthly**: ~$16.68
- **Yearly**: ~$200.16

### 🎯 Budget Planning

If targeting $10/month budget:
- Current: $16.68/month
- Need to reduce: 40% cost reduction
- Target: Reduce to ~15 sessions/day or optimize token usage per session
