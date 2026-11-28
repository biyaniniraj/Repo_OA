"""
Comprehensive Calendar Spread Recommendation Engine.

Orchestrates:
1. Market data fetching
2. Strike candidate identification
3. Greeks calculation
4. Multi-factor scoring
5. Ranking and filtering
6. Presentation formatting
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from agents.strike_scorer import StrikeScorer, StrikeData, ScoredStrike
from utils.greeks_calculator import get_calculator, estimate_iv_from_price


class RecommendationEngine:
    """Generate comprehensive calendar spread recommendations."""

    def __init__(self):
        """Initialize recommendation engine."""
        self.scorer = StrikeScorer()
        self.greeks_calc = get_calculator()
        self.logger = logging.getLogger(__name__)

    def generate_recommendations(
        self,
        spot_price: float,
        option_chain_front: Dict,
        option_chain_back: Dict,
        front_expiry: str,
        back_expiry: str,
        front_days: int,
        back_days: int,
        option_type: str = "PE",
        top_n: int = 3
    ) -> List[ScoredStrike]:
        """
        Generate top N calendar spread recommendations.

        Args:
            spot_price: Current underlying price
            option_chain_front: Front leg option chain data
            option_chain_back: Back leg option chain data
            front_expiry: Front leg expiry date string
            back_expiry: Back leg expiry date string
            front_days: Days to front expiry
            back_days: Days to back expiry
            option_type: "PE" or "CE"
            top_n: Number of recommendations to return

        Returns:
            List of top N scored strikes
        """
        self.logger.info(f"Generating recommendations for {option_type} calendar spreads")

        # Step 1: Identify candidate strikes
        candidates = self._identify_candidates(
            spot_price, option_chain_front, option_chain_back, option_type
        )

        self.logger.info(f"Found {len(candidates)} candidate strikes")

        # Step 2: Enrich with complete data
        enriched_candidates = []
        for strike_price in candidates:
            strike_data = self._build_strike_data(
                strike_price, spot_price,
                option_chain_front, option_chain_back,
                front_expiry, back_expiry,
                front_days, back_days,
                option_type
            )

            if strike_data:
                enriched_candidates.append(strike_data)

        self.logger.info(f"Enriched {len(enriched_candidates)} strikes with complete data")

        # Step 3: Calculate Greeks for each candidate
        for strike_data in enriched_candidates:
            self._calculate_greeks(strike_data)

        # Step 4: Score each candidate
        scored_strikes = []
        for strike_data in enriched_candidates:
            scored = self.scorer.score_strike(strike_data)
            if scored:
                scored_strikes.append(scored)

        self.logger.info(f"Successfully scored {len(scored_strikes)} strikes")

        # Step 5: Rank and return top N
        ranked = self.scorer.rank_strikes(scored_strikes)

        return ranked[:top_n]

    def _identify_candidates(
        self,
        spot_price: float,
        front_chain: Dict,
        back_chain: Dict,
        option_type: str
    ) -> List[int]:
        """
        Identify candidate strikes for evaluation.

        Strategy:
        1. Find top 5 strikes by front leg OI
        2. Find top 5 strikes by back leg OI
        3. Find ATM and ATM ±2 strikes
        4. Merge and deduplicate
        """
        candidates = set()

        # Round spot to nearest strike
        atm_strike = round(spot_price / 50) * 50

        # Add ATM ±2 strikes
        for offset in [-200, -150, -100, -50, 0, 50, 100, 150, 200]:
            candidates.add(atm_strike + offset)

        # Find top OI strikes in front leg
        front_strikes = self._extract_strikes_from_chain(front_chain, option_type)
        front_sorted = sorted(front_strikes, key=lambda x: x['oi'], reverse=True)
        for strike_data in front_sorted[:5]:
            candidates.add(strike_data['strike'])

        # Find top OI strikes in back leg
        back_strikes = self._extract_strikes_from_chain(back_chain, option_type)
        back_sorted = sorted(back_strikes, key=lambda x: x['oi'], reverse=True)
        for strike_data in back_sorted[:5]:
            candidates.add(strike_data['strike'])

        return sorted(list(candidates))

    def _extract_strikes_from_chain(self, chain: Dict, option_type: str) -> List[Dict]:
        """Extract strike data from option chain."""
        strikes = []

        if 'strikes' not in chain:
            return strikes

        for strike_obj in chain['strikes']:
            strike_price = strike_obj['strike']

            option_data = strike_obj.get('put' if option_type == 'PE' else 'call')
            if not option_data:
                continue

            strikes.append({
                'strike': strike_price,
                'oi': option_data.get('oi', 0) or 0,
                'volume': option_data.get('volume', 0) or 0,
                'last_price': option_data.get('last_price', 0) or 0,
                # Note: Kite doesn't provide bid/ask in option_chain, only in quote
                # We'll need to fetch quotes separately for bid/ask
            })

        return strikes

    def _build_strike_data(
        self,
        strike: int,
        spot_price: float,
        front_chain: Dict,
        back_chain: Dict,
        front_expiry: str,
        back_expiry: str,
        front_days: int,
        back_days: int,
        option_type: str
    ) -> Optional[StrikeData]:
        """Build complete StrikeData object for a strike."""
        # Find strike in front chain
        front_data = self._find_strike_in_chain(front_chain, strike, option_type)
        if not front_data:
            return None

        # Find strike in back chain
        back_data = self._find_strike_in_chain(back_chain, strike, option_type)
        if not back_data:
            return None

        # Calculate net debit
        net_debit_per_contract = back_data['last_price'] - front_data['last_price']
        lot_size = 65  # NIFTY lot size (should be configurable)
        net_debit = net_debit_per_contract * lot_size

        # Estimate margin (rough approximation)
        # ATM margin ~₹75k, adjust based on moneyness
        atm_margin = 75000
        distance_ratio = abs(strike - spot_price) / spot_price
        margin_blocked = atm_margin * (1 - distance_ratio * 0.5)  # Rough estimate
        margin_blocked = max(50000, min(90000, margin_blocked))

        # For bid/ask, use approximation if not available
        # Typically bid-ask spread is 0.5-1% of price
        front_spread = max(1, front_data['last_price'] * 0.01)
        back_spread = max(1, back_data['last_price'] * 0.01)

        return StrikeData(
            strike=strike,
            spot_price=spot_price,
            front_expiry=front_expiry,
            front_days=front_days,
            front_price=front_data['last_price'],
            front_oi=front_data['oi'],
            front_volume=front_data['volume'],
            front_bid=front_data['last_price'] - front_spread / 2,
            front_ask=front_data['last_price'] + front_spread / 2,
            back_expiry=back_expiry,
            back_days=back_days,
            back_price=back_data['last_price'],
            back_oi=back_data['oi'],
            back_volume=back_data['volume'],
            back_bid=back_data['last_price'] - back_spread / 2,
            back_ask=back_data['last_price'] + back_spread / 2,
            net_debit=net_debit,
            margin_blocked=margin_blocked,
            option_type=option_type
        )

    def _find_strike_in_chain(self, chain: Dict, strike: int, option_type: str) -> Optional[Dict]:
        """Find specific strike in option chain."""
        if 'strikes' not in chain:
            return None

        for strike_obj in chain['strikes']:
            if strike_obj['strike'] == strike:
                option_data = strike_obj.get('put' if option_type == 'PE' else 'call')
                if option_data:
                    return {
                        'last_price': option_data.get('last_price', 0) or 0,
                        'oi': option_data.get('oi', 0) or 0,
                        'volume': option_data.get('volume', 0) or 0,
                    }

        return None

    def _calculate_greeks(self, strike_data: StrikeData):
        """Calculate Greeks for both legs of the calendar spread."""
        # Estimate IV from market prices
        front_iv = estimate_iv_from_price(
            strike_data.front_price,
            strike_data.spot_price,
            strike_data.strike,
            strike_data.front_days,
            strike_data.option_type
        )

        back_iv = estimate_iv_from_price(
            strike_data.back_price,
            strike_data.spot_price,
            strike_data.strike,
            strike_data.back_days,
            strike_data.option_type
        )

        # Calculate front leg Greeks
        front_greeks = self.greeks_calc.calculate_all(
            strike_data.spot_price,
            strike_data.strike,
            strike_data.front_days,
            front_iv,
            strike_data.option_type
        )

        # Calculate back leg Greeks
        back_greeks = self.greeks_calc.calculate_all(
            strike_data.spot_price,
            strike_data.strike,
            strike_data.back_days,
            back_iv,
            strike_data.option_type
        )

        # Update strike_data with IVs and Greeks
        strike_data.front_iv = front_iv
        strike_data.back_iv = back_iv

        strike_data.front_delta = front_greeks['delta']
        strike_data.front_theta = front_greeks['theta']
        strike_data.front_vega = front_greeks['vega']
        strike_data.front_gamma = front_greeks['gamma']

        strike_data.back_delta = back_greeks['delta']
        strike_data.back_theta = back_greeks['theta']
        strike_data.back_vega = back_greeks['vega']
        strike_data.back_gamma = back_greeks['gamma']

    def format_comparison_table(
        self,
        all_strikes: List[ScoredStrike],
        top_recommendations: List[ScoredStrike]
    ) -> str:
        """
        Format comparison table showing top OI strikes vs recommendations.

        Returns HTML table string.
        """
        # Find top 3 by OI
        sorted_by_front_oi = sorted(
            all_strikes,
            key=lambda x: x.strike_data.front_oi,
            reverse=True
        )[:3]

        sorted_by_back_oi = sorted(
            all_strikes,
            key=lambda x: x.strike_data.back_oi,
            reverse=True
        )[:3]

        # Combine top OI strikes
        top_oi_strikes = {
            strike.strike_data.strike: strike
            for strike in sorted_by_front_oi + sorted_by_back_oi
        }

        # Add recommended strikes
        comparison_strikes = {}
        for strike in top_recommendations:
            comparison_strikes[strike.strike_data.strike] = strike
        for strike_num, strike in top_oi_strikes.items():
            if strike_num not in comparison_strikes:
                comparison_strikes[strike_num] = strike

        # Sort by strike price
        sorted_strikes = sorted(comparison_strikes.values(),
                               key=lambda x: x.strike_data.strike)

        # Build HTML table
        html = """
<h4>📊 Strike Comparison Analysis</h4>
<table style="border-collapse: collapse; width: 100%; font-size: 13px;">
  <tr style="background-color: #2c5aa0; color: white;">
    <th style="padding: 8px; border: 1px solid #ddd;">Strike</th>
    <th style="padding: 8px; border: 1px solid #ddd;">Front OI</th>
    <th style="padding: 8px; border: 1px solid #ddd;">Back OI</th>
    <th style="padding: 8px; border: 1px solid #ddd;">Net Debit</th>
    <th style="padding: 8px; border: 1px solid #ddd;">Score</th>
    <th style="padding: 8px; border: 1px solid #ddd;">Status</th>
  </tr>
"""

        for scored in sorted_strikes:
            sd = scored.strike_data
            is_recommended = any(r.strike_data.strike == sd.strike
                               for r in top_recommendations)

            row_color = "#d4edda" if is_recommended else "#ffffff"
            status = f"✅ Rank #{scored.rank}" if is_recommended else ""

            html += f"""
  <tr style="background-color: {row_color};">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>{sd.strike}</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">{sd.front_oi:,}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{sd.back_oi:,}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹{sd.net_debit:,.0f}</td>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>{scored.total_score:.1f}</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">{status}</td>
  </tr>
"""

        html += "</table>"

        return html
