"""
Comprehensive strike scoring engine for calendar spreads.

Evaluates strikes based on multiple factors:
- Liquidity (OI, volume, bid-ask)
- Positioning (ATM distance, moneyness)
- Greeks (theta, vega, delta)
- Economics (net debit, margin efficiency)
- Volatility (IV percentile, skew)
- Technical (support/resistance, max pain)
"""

import yaml
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import math


@dataclass
class StrikeData:
    """Complete data for a strike candidate."""
    # Required fields
    strike: int
    spot_price: float

    # Front leg (near expiry) - required
    front_expiry: str
    front_days: int
    front_price: float
    front_oi: int
    front_volume: int
    front_bid: float
    front_ask: float

    # Back leg (far expiry) - required
    back_expiry: str
    back_days: int
    back_price: float
    back_oi: int
    back_volume: int
    back_bid: float
    back_ask: float

    # Economics - required
    net_debit: float
    margin_blocked: float

    # Option type - with default
    option_type: str = "PE"  # PE or CE

    # Optional fields (IV and Greeks)
    front_iv: Optional[float] = None
    back_iv: Optional[float] = None

    front_delta: Optional[float] = None
    front_theta: Optional[float] = None
    front_vega: Optional[float] = None
    front_gamma: Optional[float] = None

    back_delta: Optional[float] = None
    back_theta: Optional[float] = None
    back_vega: Optional[float] = None
    back_gamma: Optional[float] = None


@dataclass
class ScoredStrike:
    """Strike with comprehensive scoring."""
    strike_data: StrikeData
    total_score: float
    factor_scores: Dict[str, float]
    factor_details: Dict[str, Any]
    rank: Optional[int] = None
    recommendation_tier: Optional[str] = None  # "primary", "alternative", "also_consider"


class StrikeScorer:
    """Multi-factor strike scoring engine."""

    def __init__(self, config_path: str = "config/scoring_weights.yaml"):
        """Initialize scorer with configuration."""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        self.scoring_factors = self.config['scoring_factors']
        self.minimum_requirements = self.config['minimum_requirements']
        self.adjustments = self.config['adjustments']

    def score_strike(self, strike_data: StrikeData) -> Optional[ScoredStrike]:
        """
        Score a strike across all factors.

        Returns None if strike fails minimum requirements.
        """
        # Check minimum requirements first
        if not self._meets_minimum_requirements(strike_data):
            return None

        # Calculate individual factor scores
        factor_scores = {}
        factor_details = {}

        # 1. Liquidity (25%)
        liq_score, liq_details = self._score_liquidity(strike_data)
        factor_scores['liquidity'] = liq_score
        factor_details['liquidity'] = liq_details

        # 2. Positioning (25%)
        pos_score, pos_details = self._score_positioning(strike_data)
        factor_scores['positioning'] = pos_score
        factor_details['positioning'] = pos_details

        # 3. Greeks (20%)
        greek_score, greek_details = self._score_greeks(strike_data)
        factor_scores['greeks'] = greek_score
        factor_details['greeks'] = greek_details

        # 4. Economics (15%)
        econ_score, econ_details = self._score_economics(strike_data)
        factor_scores['economics'] = econ_score
        factor_details['economics'] = econ_details

        # 5. Volatility (10%)
        vol_score, vol_details = self._score_volatility(strike_data)
        factor_scores['volatility'] = vol_score
        factor_details['volatility'] = vol_details

        # 6. Technical (5%)
        tech_score, tech_details = self._score_technical(strike_data)
        factor_scores['technical'] = tech_score
        factor_details['technical'] = tech_details

        # Calculate weighted total score
        total_score = sum(factor_scores.values())

        # Apply bonuses/penalties
        total_score = self._apply_adjustments(strike_data, total_score, factor_details)

        return ScoredStrike(
            strike_data=strike_data,
            total_score=total_score,
            factor_scores=factor_scores,
            factor_details=factor_details
        )

    def _meets_minimum_requirements(self, strike: StrikeData) -> bool:
        """Check if strike meets minimum thresholds."""
        req = self.minimum_requirements

        checks = [
            strike.front_oi >= req['front_leg_oi'],
            strike.back_oi >= req['back_leg_oi'],
            (strike.front_ask - strike.front_bid) <= req['bid_ask_spread_max'],
            strike.net_debit >= req['net_debit_min'],
            strike.net_debit <= req['net_debit_max'],
        ]

        # IV percentile check (if available)
        if strike.front_iv is not None:
            # TODO: Need historical IV data to calculate percentile
            # For now, skip this check
            pass

        return all(checks)

    def _score_liquidity(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score liquidity factors (25% total weight)."""
        config = self.scoring_factors['liquidity']
        total_weight = config['total_weight']

        # Front OI score
        front_oi_config = config['subfactors']['front_leg_oi']
        front_oi_score = min(100, (strike.front_oi / front_oi_config['target']) * 100)

        # Back OI score
        back_oi_config = config['subfactors']['back_leg_oi']
        back_oi_score = min(100, (strike.back_oi / back_oi_config['target']) * 100)

        # Bid-ask spread score (tighter = better)
        spread_config = config['subfactors']['bid_ask_spread']
        front_spread = strike.front_ask - strike.front_bid
        back_spread = strike.back_ask - strike.back_bid
        avg_spread = (front_spread + back_spread) / 2

        # Inverse scoring: smaller spread = higher score
        spread_score = max(0, 100 - (avg_spread / spread_config['target']) * 100)

        # Weighted combination
        weighted_score = (
            front_oi_score * front_oi_config['weight'] +
            back_oi_score * back_oi_config['weight'] +
            spread_score * spread_config['weight']
        ) * total_weight

        details = {
            'front_oi': strike.front_oi,
            'front_oi_score': round(front_oi_score, 1),
            'back_oi': strike.back_oi,
            'back_oi_score': round(back_oi_score, 1),
            'avg_spread': round(avg_spread, 2),
            'spread_score': round(spread_score, 1),
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _score_positioning(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score positioning factors (25% total weight)."""
        config = self.scoring_factors['positioning']
        total_weight = config['total_weight']

        # ATM distance score
        atm_config = config['subfactors']['atm_distance']
        distance = abs(strike.strike - strike.spot_price)
        atm_score = max(0, 100 - (distance / atm_config['acceptable_range']) * 100)

        # Moneyness score
        moneyness_config = config['subfactors']['moneyness_preference']
        scoring_map = moneyness_config['scoring']

        if distance <= 25:
            moneyness_score = scoring_map['atm']
        elif distance <= 150:
            # Slight OTM/ITM
            if strike.option_type == "PE":
                moneyness_score = scoring_map['otm_slight'] if strike.strike < strike.spot_price else scoring_map['itm_slight']
            else:  # CE
                moneyness_score = scoring_map['otm_slight'] if strike.strike > strike.spot_price else scoring_map['itm_slight']
        else:
            # Deep OTM/ITM
            if strike.option_type == "PE":
                moneyness_score = scoring_map['deep_otm'] if strike.strike < strike.spot_price else scoring_map['deep_itm']
            else:
                moneyness_score = scoring_map['deep_otm'] if strike.strike > strike.spot_price else scoring_map['deep_itm']

        # Weighted combination
        weighted_score = (
            atm_score * atm_config['weight'] +
            moneyness_score * moneyness_config['weight']
        ) * total_weight

        details = {
            'atm_distance': round(distance, 0),
            'atm_score': round(atm_score, 1),
            'moneyness': 'ATM' if distance <= 25 else ('OTM' if strike.strike < strike.spot_price else 'ITM'),
            'moneyness_score': round(moneyness_score, 1),
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _score_greeks(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score Greeks (20% total weight)."""
        config = self.scoring_factors['greeks']
        total_weight = config['total_weight']

        # If Greeks not calculated, return neutral score
        if strike.front_theta is None:
            return total_weight * 50, {'note': 'Greeks not available, using neutral score'}

        # Net theta score (higher = better)
        theta_config = config['subfactors']['net_theta']
        net_theta = strike.front_theta - strike.back_theta
        theta_score = min(100, (abs(net_theta) / theta_config['target']) * 100)

        # Net vega score (positive preferred)
        vega_config = config['subfactors']['net_vega']
        net_vega = strike.back_vega - strike.front_vega
        vega_score = min(100, (net_vega / vega_config['target']) * 100) if net_vega > 0 else 50

        # Net delta score (closer to 0 = more neutral)
        delta_config = config['subfactors']['net_delta']
        net_delta = strike.back_delta - strike.front_delta
        delta_score = max(0, 100 - (abs(net_delta) / delta_config['acceptable_range']) * 100)

        # Weighted combination
        weighted_score = (
            theta_score * theta_config['weight'] +
            vega_score * vega_config['weight'] +
            delta_score * delta_config['weight']
        ) * total_weight

        details = {
            'net_theta': round(net_theta, 2),
            'theta_score': round(theta_score, 1),
            'net_vega': round(net_vega, 2),
            'vega_score': round(vega_score, 1),
            'net_delta': round(net_delta, 3),
            'delta_score': round(delta_score, 1),
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _score_economics(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score economic factors (15% total weight)."""
        config = self.scoring_factors['economics']
        total_weight = config['total_weight']

        # Net debit score (optimal around ₹10k)
        debit_config = config['subfactors']['net_debit']
        optimal = debit_config['optimal']
        debit_distance = abs(strike.net_debit - optimal)
        debit_score = max(0, 100 - (debit_distance / optimal) * 100)

        # Margin efficiency score
        efficiency_config = config['subfactors']['margin_efficiency']
        if strike.margin_blocked and strike.margin_blocked > 0:
            efficiency = strike.net_debit / (strike.net_debit + strike.margin_blocked)
            efficiency_score = (efficiency / efficiency_config['target']) * 100
        else:
            efficiency_score = 50  # Neutral if margin unknown

        # Risk/reward potential (estimated)
        rr_config = config['subfactors']['risk_reward_potential']
        # Rough estimate: 30% profit potential on net debit
        estimated_profit = strike.net_debit * 0.30
        rr_ratio = estimated_profit / strike.net_debit
        rr_score = min(100, (rr_ratio / rr_config['target']) * 100)

        # Weighted combination
        weighted_score = (
            debit_score * debit_config['weight'] +
            efficiency_score * efficiency_config['weight'] +
            rr_score * rr_config['weight']
        ) * total_weight

        details = {
            'net_debit': round(strike.net_debit, 2),
            'debit_score': round(debit_score, 1),
            'margin_blocked': round(strike.margin_blocked, 2) if strike.margin_blocked else None,
            'efficiency_score': round(efficiency_score, 1),
            'rr_score': round(rr_score, 1),
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _score_volatility(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score volatility factors (10% total weight)."""
        config = self.scoring_factors['volatility']
        total_weight = config['total_weight']

        # If IV data not available, return neutral score
        if strike.front_iv is None or strike.back_iv is None:
            return total_weight * 50, {'note': 'IV data not available, using neutral score'}

        # IV percentile score (lower = better for entry)
        iv_config = config['subfactors']['iv_percentile']
        # TODO: Need historical IV data to calculate percentile
        # For now, use a placeholder score
        iv_percentile_score = 70  # Placeholder

        # IV skew score
        skew_config = config['subfactors']['iv_skew']
        iv_ratio = strike.front_iv / strike.back_iv if strike.back_iv > 0 else 1.0
        optimal = skew_config['optimal_ratio']
        skew_distance = abs(iv_ratio - optimal)
        skew_score = max(0, 100 - (skew_distance / optimal) * 100)

        # Term structure score
        term_config = config['subfactors']['iv_term_structure']
        # Normal structure: back IV >= front IV
        is_normal = strike.back_iv >= strike.front_iv
        term_score = 100 if is_normal else 60

        # Weighted combination
        weighted_score = (
            iv_percentile_score * iv_config['weight'] +
            skew_score * skew_config['weight'] +
            term_score * term_config['weight']
        ) * total_weight

        details = {
            'front_iv': round(strike.front_iv, 2),
            'back_iv': round(strike.back_iv, 2),
            'iv_ratio': round(iv_ratio, 2),
            'skew_score': round(skew_score, 1),
            'term_structure': 'normal' if is_normal else 'inverted',
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _score_technical(self, strike: StrikeData) -> tuple[float, Dict]:
        """Score technical factors (5% total weight)."""
        config = self.scoring_factors['technical']
        total_weight = config['total_weight']

        # For now, return neutral score
        # TODO: Implement support/resistance detection
        # TODO: Implement max pain calculation

        weighted_score = total_weight * 50  # Neutral

        details = {
            'note': 'Technical analysis not yet implemented',
            'weighted_score': round(weighted_score, 2)
        }

        return weighted_score, details

    def _apply_adjustments(self, strike: StrikeData, base_score: float,
                          factor_details: Dict) -> float:
        """Apply bonus/penalty adjustments."""
        adjusted_score = base_score

        # Round number bonus
        if strike.strike % 500 == 0:
            adjusted_score += self.adjustments['round_number_bonus']

        # Liquidity tier bonus
        liq_details = factor_details['liquidity']
        front_oi = liq_details['front_oi']
        back_oi = liq_details['back_oi']

        if front_oi > 200000 and back_oi > 200000:
            adjusted_score += self.adjustments['liquidity_tier_bonus']['exceptional']
        elif front_oi > 100000 and back_oi > 100000:
            adjusted_score += self.adjustments['liquidity_tier_bonus']['excellent']
        elif front_oi > 50000 and back_oi > 50000:
            adjusted_score += self.adjustments['liquidity_tier_bonus']['good']

        return adjusted_score

    def rank_strikes(self, scored_strikes: List[ScoredStrike]) -> List[ScoredStrike]:
        """Rank scored strikes and assign tiers."""
        # Sort by total score
        ranked = sorted(scored_strikes, key=lambda x: x.total_score, reverse=True)

        # Assign ranks and tiers
        for i, strike in enumerate(ranked):
            strike.rank = i + 1
            if i == 0:
                strike.recommendation_tier = "primary"
            elif i < 3:
                strike.recommendation_tier = "alternative"
            else:
                strike.recommendation_tier = "also_consider"

        return ranked
