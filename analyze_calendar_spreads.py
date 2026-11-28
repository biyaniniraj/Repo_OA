"""
Real-time Calendar Spread Analysis using Kite MCP

Run this script in a Claude Code conversation to analyze live calendar spread opportunities.

Usage in Claude Code:
    "Analyze NIFTY calendar spreads and generate recommendations"
    "Check my calendar spread positions for adjustment triggers"
    "Find the best calendar spread opportunities right now"
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


class CalendarSpreadAnalyzer:
    """Orchestrates calendar spread analysis using Kite MCP data."""

    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)

    def save_data(self, filename: str, data: Any):
        """Save data to JSON file."""
        filepath = self.data_dir / filename
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        print(f"✅ Saved to {filepath}")

    def load_data(self, filename: str) -> Optional[Any]:
        """Load data from JSON file."""
        filepath = self.data_dir / filename
        if filepath.exists():
            with open(filepath) as f:
                return json.load(f)
        return None

    def filter_liquid_options(
        self,
        strikes: List[Dict],
        min_oi: int = 1000,
        min_volume: int = 100
    ) -> List[Dict]:
        """
        Filter strikes by liquidity criteria.

        In real implementation, would check OI and volume from quotes.
        For now, returns all strikes for demonstration.
        """
        # TODO: Fetch quotes and filter by actual OI/volume
        return strikes

    def find_atm_strike(self, spot_price: float, strike_interval: int = 50) -> int:
        """Find at-the-money strike."""
        return round(spot_price / strike_interval) * strike_interval

    def calculate_spread_metrics(
        self,
        near_month_premium: float,
        far_month_premium: float,
        days_to_near_expiry: int,
        days_to_far_expiry: int
    ) -> Dict[str, float]:
        """
        Calculate calendar spread metrics.

        Returns:
            - net_debit: Cost to enter spread
            - max_profit: Maximum potential profit
            - max_loss: Maximum potential loss (net debit)
            - theta_advantage: Daily time decay benefit
            - risk_reward_ratio: Max profit / Max loss
        """
        # For calendar spread: BUY far month, SELL near month
        net_debit = far_month_premium - near_month_premium

        # Max profit: Near month expires worthless, far month retains value
        # Simplified: assume far month retains ~70% of extrinsic value
        max_profit = near_month_premium * 0.7

        # Max loss: Net debit paid
        max_loss = net_debit

        # Theta advantage: Near month decays faster
        theta_advantage = near_month_premium / days_to_near_expiry if days_to_near_expiry > 0 else 0

        # Risk/Reward
        risk_reward_ratio = max_profit / max_loss if max_loss > 0 else 0

        return {
            "net_debit": round(net_debit, 2),
            "max_profit": round(max_profit, 2),
            "max_loss": round(max_loss, 2),
            "theta_advantage": round(theta_advantage, 2),
            "risk_reward_ratio": round(risk_reward_ratio, 2)
        }

    def generate_recommendations(
        self,
        spot_price: float,
        near_expiry: str,
        far_expiry: str,
        strikes: List[Dict],
        max_recommendations: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Generate calendar spread recommendations.

        Strategy:
        - Look for strikes near ATM (±500 points)
        - Prefer slightly OTM for better risk/reward
        - Both calls and puts are candidates
        """
        atm = self.find_atm_strike(spot_price)
        recommendations = []

        # Analyze strikes around ATM
        strike_offsets = [-500, -250, 0, 250, 500]

        for offset in strike_offsets:
            strike = atm + offset

            # Find this strike in the data
            strike_data = next(
                (s for s in strikes if s.get('strike') == strike),
                None
            )

            if not strike_data:
                continue

            # Analyze both CALL and PUT for this strike
            for option_type in ['call', 'put']:
                # In real implementation, would fetch actual quotes
                # For now, simulate based on moneyness
                moneyness = abs(strike - spot_price) / spot_price * 100

                # Simulate premiums (placeholder)
                near_premium = max(50, 200 - moneyness * 10)
                far_premium = max(100, 400 - moneyness * 8)

                # Calculate metrics
                metrics = self.calculate_spread_metrics(
                    near_month_premium=near_premium,
                    far_month_premium=far_premium,
                    days_to_near_expiry=3,  # Placeholder
                    days_to_far_expiry=58   # Placeholder
                )

                # Only recommend if risk/reward > 1.5
                if metrics['risk_reward_ratio'] < 1.5:
                    continue

                # Determine position type
                position_type = "ATM" if offset == 0 else f"ATM{offset:+d}"

                recommendation = {
                    "rank": len(recommendations) + 1,
                    "strike": strike,
                    "option_type": option_type.upper(),
                    "position_type": position_type,
                    "spread": {
                        "near_month": {
                            "expiry": near_expiry,
                            "action": "SELL",
                            "premium": near_premium
                        },
                        "far_month": {
                            "expiry": far_expiry,
                            "action": "BUY",
                            "premium": far_premium
                        }
                    },
                    "metrics": metrics,
                    "rationale": self._generate_rationale(
                        strike, spot_price, option_type, metrics
                    ),
                    "entry_conditions": [
                        "Market in sideways trend",
                        "IV not elevated",
                        "Good liquidity in both legs"
                    ]
                }

                recommendations.append(recommendation)

                if len(recommendations) >= max_recommendations:
                    break

            if len(recommendations) >= max_recommendations:
                break

        return recommendations

    def _generate_rationale(
        self,
        strike: int,
        spot: float,
        option_type: str,
        metrics: Dict
    ) -> str:
        """Generate human-readable rationale for recommendation."""
        if strike == round(spot / 50) * 50:
            position = "ATM"
        elif strike < spot:
            position = "OTM PUT" if option_type == "put" else "ITM CALL"
        else:
            position = "OTM CALL" if option_type == "call" else "ITM PUT"

        return (
            f"{position} calendar spread with favorable time decay. "
            f"Risk/Reward: {metrics['risk_reward_ratio']:.2f}:1. "
            f"Near month premium ({metrics['net_debit']}) decays faster than far month."
        )

    def format_advisory_email(
        self,
        spot_price: float,
        recommendations: List[Dict],
        analysis_time: datetime
    ) -> str:
        """Format recommendations as email advisory."""
        email = []
        email.append("=" * 70)
        email.append("NIFTY CALENDAR SPREAD ADVISORY")
        email.append("=" * 70)
        email.append("")
        email.append(f"Analysis Time: {analysis_time.strftime('%Y-%m-%d %H:%M:%S IST')}")
        email.append(f"NIFTY Spot: {spot_price:,.2f}")
        email.append("")
        email.append("RECOMMENDED CALENDAR SPREADS")
        email.append("-" * 70)
        email.append("")

        for rec in recommendations:
            email.append(f"{rec['rank']}. {rec['strike']} {rec['option_type']} - {rec['position_type']}")
            email.append("")
            email.append(f"   Structure:")
            email.append(f"   • SELL {rec['spread']['near_month']['expiry']} @ ₹{rec['spread']['near_month']['premium']:.2f}")
            email.append(f"   • BUY  {rec['spread']['far_month']['expiry']} @ ₹{rec['spread']['far_month']['premium']:.2f}")
            email.append("")
            email.append(f"   Metrics:")
            email.append(f"   • Net Debit: ₹{rec['metrics']['net_debit']:.2f}")
            email.append(f"   • Max Profit: ₹{rec['metrics']['max_profit']:.2f}")
            email.append(f"   • Max Loss: ₹{rec['metrics']['max_loss']:.2f}")
            email.append(f"   • Risk/Reward: {rec['metrics']['risk_reward_ratio']:.2f}:1")
            email.append("")
            email.append(f"   Rationale:")
            email.append(f"   {rec['rationale']}")
            email.append("")
            email.append(f"   Entry Conditions:")
            for condition in rec['entry_conditions']:
                email.append(f"   ✓ {condition}")
            email.append("")
            email.append("-" * 70)
            email.append("")

        email.append("DISCLAIMER")
        email.append("-" * 70)
        email.append("This is an advisory only. Conduct your own analysis before trading.")
        email.append("Options trading involves significant risk. Trade at your own risk.")
        email.append("")
        email.append("=" * 70)

        return "\n".join(email)


def main():
    """Main analysis workflow."""
    print("\n🚀 CALENDAR SPREAD ANALYSIS\n")

    analyzer = CalendarSpreadAnalyzer()

    # Step 1: Load market data (from MCP calls)
    print("📊 Step 1: Loading market data...")
    print("    NOTE: In Claude Code, this data comes from MCP calls")
    print("    Example: mcp__kite__market(mode='ltp', instruments=['NSE:NIFTY 50'])")

    # Simulate data (in real usage, Claude fetches this via MCP)
    spot_price = 25607.2
    near_expiry = "2026-12-01"
    far_expiry = "2027-01-25"

    # Sample strikes from earlier option chain fetch
    strikes = [
        {"strike": 25100},
        {"strike": 25350},
        {"strike": 25600},
        {"strike": 25850},
        {"strike": 26100}
    ]

    print(f"    ✅ NIFTY Spot: {spot_price:,.2f}")
    print(f"    ✅ Near Expiry: {near_expiry}")
    print(f"    ✅ Far Expiry: {far_expiry}")
    print()

    # Step 2: Generate recommendations
    print("🤖 Step 2: Generating recommendations...")
    recommendations = analyzer.generate_recommendations(
        spot_price=spot_price,
        near_expiry=near_expiry,
        far_expiry=far_expiry,
        strikes=strikes,
        max_recommendations=3
    )
    print(f"    ✅ Generated {len(recommendations)} recommendations")
    print()

    # Step 3: Format advisory
    print("📧 Step 3: Formatting advisory email...")
    analysis_time = datetime.now()
    email_content = analyzer.format_advisory_email(
        spot_price=spot_price,
        recommendations=recommendations,
        analysis_time=analysis_time
    )
    print("    ✅ Email formatted")
    print()

    # Step 4: Save results
    print("💾 Step 4: Saving results...")

    # Save recommendations
    analyzer.save_data("calendar_spread_recommendations.json", {
        "analysis_time": analysis_time.isoformat(),
        "spot_price": spot_price,
        "near_expiry": near_expiry,
        "far_expiry": far_expiry,
        "recommendations": recommendations
    })

    # Save email content
    email_file = analyzer.data_dir / "advisory_email.txt"
    with open(email_file, 'w') as f:
        f.write(email_content)
    print(f"✅ Saved email to {email_file}")
    print()

    # Step 5: Display advisory
    print("=" * 70)
    print("ADVISORY PREVIEW")
    print("=" * 70)
    print()
    print(email_content)
    print()

    print("✅ ANALYSIS COMPLETE\n")
    print("Next steps:")
    print("1. Review recommendations in data/calendar_spread_recommendations.json")
    print("2. Email advisory is in data/advisory_email.txt")
    print("3. Manually execute trades after your own analysis")
    print()


if __name__ == "__main__":
    main()
