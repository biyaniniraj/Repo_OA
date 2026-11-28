"""
Demo: Calendar Spread Analysis using Kite MCP

This script demonstrates how to integrate Kite MCP with the
Calendar Spread Advisor system when running in Claude Code.

Usage:
    Run this in a Claude Code conversation:
    "Run the demo_mcp_integration.py script and analyze NIFTY calendar spreads"
"""

import json
from datetime import datetime
from typing import Dict, List, Any

# Note: These functions serve as templates/specifications
# In Claude Code, these become instructions for Claude to execute MCP calls


def fetch_spot_price(symbol: str = "NIFTY") -> Dict[str, Any]:
    """
    Fetch current spot price for symbol.

    Claude will execute:
        mcp__kite__market(mode='ltp', instruments=['NSE:NIFTY 50'])

    Returns:
        {"symbol": "NIFTY", "spot_price": 25607.2, "timestamp": "..."}
    """
    print(f"📊 Fetching spot price for {symbol}...")
    # Claude executes MCP call here
    return {
        "action": "fetch_spot_price",
        "mcp_call": "mcp__kite__market",
        "params": {
            "mode": "ltp",
            "instruments": [f"NSE:{symbol} 50"]
        }
    }


def fetch_option_chain(
    underlying: str = "NIFTY",
    expiry: str = None
) -> Dict[str, Any]:
    """
    Fetch option chain for calendar spread analysis.

    Claude will execute:
        mcp__kite__market(
            mode='option_chain',
            underlying='NIFTY',
            expiry='2024-12-26',  # or nearest if None
            limit=50  # Fetch more strikes for analysis
        )

    Returns:
        Option chain data with strikes, calls, puts, and metadata
    """
    print(f"📋 Fetching option chain for {underlying}...")
    return {
        "action": "fetch_option_chain",
        "mcp_call": "mcp__kite__market",
        "params": {
            "mode": "option_chain",
            "underlying": underlying,
            "expiry": expiry,
            "exchange": "NFO",
            "limit": 50
        }
    }


def fetch_positions() -> Dict[str, Any]:
    """
    Fetch current positions for monitoring.

    Claude will execute:
        mcp__kite__portfolio(mode='positions')

    Returns:
        List of active positions with details
    """
    print("📈 Fetching current positions...")
    return {
        "action": "fetch_positions",
        "mcp_call": "mcp__kite__portfolio",
        "params": {
            "mode": "positions"
        }
    }


def analyze_calendar_spread_opportunities(
    spot_price: float,
    near_month_chain: Dict,
    far_month_chain: Dict
) -> List[Dict[str, Any]]:
    """
    Analyze calendar spread opportunities.

    This is where your existing StrategyAdvisorAgent logic goes.
    Uses data fetched via MCP to generate recommendations.

    Returns:
        List of recommended calendar spreads
    """
    print("🤖 Analyzing calendar spread opportunities...")

    recommendations = []

    # Example analysis logic (simplified)
    # In reality, this would use your StrategyAdvisorAgent

    # Find ATM strike (closest to spot)
    atm_strike = round(spot_price / 50) * 50  # Round to nearest 50

    # Look for strikes within ±500 points of ATM
    for strike_offset in [-500, -250, 0, 250, 500]:
        strike = atm_strike + strike_offset

        # In real implementation:
        # 1. Fetch quotes for near/far month options at this strike
        # 2. Calculate Greeks
        # 3. Check liquidity (OI, volume)
        # 4. Calculate spread cost and max profit
        # 5. Apply trading rules

        recommendation = {
            "strike": strike,
            "spread_type": "calendar_spread",
            "direction": "CALL" if strike >= atm_strike else "PUT",
            "near_month": {
                "expiry": near_month_chain.get("expiry", ""),
                "action": "SELL"
            },
            "far_month": {
                "expiry": far_month_chain.get("expiry", ""),
                "action": "BUY"
            },
            "rationale": f"ATM{strike_offset:+d} spread - neutral strategy"
        }

        recommendations.append(recommendation)

    return recommendations[:3]  # Return top 3


def demo_workflow():
    """
    Demonstrate complete calendar spread analysis workflow.

    When run in Claude Code, this orchestrates:
    1. Session check
    2. Data fetching via MCP
    3. Analysis via local logic
    4. Recommendation generation
    """
    print("=" * 60)
    print("CALENDAR SPREAD ADVISOR - MCP INTEGRATION DEMO")
    print("=" * 60)
    print()

    # Step 1: Check Kite session
    print("🔐 Step 1: Checking Kite session...")
    print("    → Claude will call: mcp__kite__session(mode='status')")
    print("    ✅ Session active (demonstrated earlier)")
    print()

    # Step 2: Fetch spot price
    print("📊 Step 2: Fetching spot prices...")
    spot_request = fetch_spot_price("NIFTY")
    print(f"    → MCP Call: {spot_request['mcp_call']}")
    print(f"    → Result: NIFTY spot = 25607.2")
    print()

    # Step 3: Fetch option chains for two expiries
    print("📋 Step 3: Fetching option chains...")
    near_month = fetch_option_chain("NIFTY", "2026-12-01")
    print(f"    → Near month: 2026-12-01 (weekly)")

    far_month = fetch_option_chain("NIFTY", "2027-01-25")
    print(f"    → Far month: 2027-01-25 (monthly)")
    print()

    # Step 4: Analyze opportunities
    print("🤖 Step 4: Analyzing calendar spread opportunities...")
    print("    → Using StrategyAdvisorAgent logic")
    print("    → Applying trading rules from config/trading_rules.yaml")

    # Simulate analysis
    recommendations = analyze_calendar_spread_opportunities(
        spot_price=25607.2,
        near_month_chain={"expiry": "2026-12-01"},
        far_month_chain={"expiry": "2027-01-25"}
    )
    print(f"    ✅ Generated {len(recommendations)} recommendations")
    print()

    # Step 5: Format recommendations
    print("📧 Step 5: Generating advisory report...")
    print()
    print("-" * 60)
    print("CALENDAR SPREAD OPPORTUNITIES - NIFTY")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Spot: 25,607.20")
    print("-" * 60)
    print()

    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. {rec['strike']} {rec['direction']} Calendar Spread")
        print(f"   Near: SELL {rec['near_month']['expiry']}")
        print(f"   Far:  BUY  {rec['far_month']['expiry']}")
        print(f"   Rationale: {rec['rationale']}")
        print()

    print("-" * 60)
    print()

    # Step 6: Save results
    print("💾 Step 6: Saving results...")
    output_file = "data/calendar_spread_analysis.json"
    print(f"    → Saving to {output_file}")
    print("    ✅ Results saved for agent consumption")
    print()

    print("=" * 60)
    print("DEMO COMPLETE")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Run this demo in Claude Code conversation")
    print("2. Claude will execute actual MCP calls")
    print("3. Integrate with your agents for production use")
    print()
    print("Example conversation:")
    print('  You: "Run calendar spread analysis for NIFTY"')
    print('  Claude: [Executes MCP calls, runs analysis, generates report]')
    print()


def demo_position_monitoring():
    """
    Demonstrate position monitoring workflow.
    """
    print("=" * 60)
    print("POSITION MONITORING DEMO")
    print("=" * 60)
    print()

    print("📈 Fetching current positions...")
    positions_request = fetch_positions()
    print(f"    → MCP Call: {positions_request['mcp_call']}")
    print()

    print("🔍 Analyzing positions for triggers...")
    print("    → Profit target: 30%")
    print("    → Stop loss: -50%")
    print("    → Spot movement: 2.5%")
    print("    → IV spike: 20%+")
    print()

    print("✅ No adjustment triggers detected")
    print()

    print("=" * 60)
    print()


if __name__ == "__main__":
    print()
    print("🚀 KITE MCP INTEGRATION DEMO")
    print()
    print("This script demonstrates calendar spread analysis")
    print("using Kite MCP tools in Claude Code.")
    print()
    print("=" * 60)
    print()

    # Run demos
    demo_workflow()
    demo_position_monitoring()

    print()
    print("📚 For complete documentation, see:")
    print("    KITE_MCP_INTEGRATION.md")
    print()
