"""Strategy Advisor Agent - Entry and adjustment recommendations."""

import json
from datetime import date, timedelta
from typing import Dict, List, Any, Optional
from anthropic import Anthropic

from agents.base_agent import BaseAgent
from models.market_data import MarketDataSnapshot, MarketRegime
from models.recommendation import Recommendation, RecommendationType, SuggestedEntry
from models.position import OptionType
from models.strike_evaluation import StrikeEvaluation
from utils.email_sender import Priority


class StrategyAdvisorAgent(BaseAgent):
    """Generate entry signals and adjustment recommendations."""

    def __init__(self):
        """Initialize Strategy Advisor Agent."""
        super().__init__("StrategyAdvisorAgent")

        # Initialize Anthropic client
        api_key = self.config.get_anthropic_api_key()
        self.client = Anthropic(api_key=api_key)

        # Get entry filters from config
        self.entry_filters = self.agent_config.get("entry_filters", {})
        self.max_recommendations = self.agent_config.get("max_recommendations_per_run", 3)

    def generate_entry_signals(
        self,
        market_data: MarketDataSnapshot,
        regime: MarketRegime,
        options_chain: Dict[float, Dict[str, Any]],
        front_expiry_date = None,
        back_expiry_date = None
    ) -> tuple[List[Recommendation], List[StrikeEvaluation]]:
        """
        Generate entry recommendations when no positions exist.

        Args:
            market_data: Current market snapshot
            regime: Market regime analysis
            options_chain: Options chain with strike -> quote data

        Returns:
            Tuple of (recommendations, all_strike_evaluations)
        """
        self.log_info(
            f"Generating entry signals for {market_data.symbol}",
            regime=regime.classification.value,
            regime_confidence=regime.confidence
        )

        if market_data.iv_percentile is None:
            raise RuntimeError(
                "Cannot generate entry signals: historical IV percentile is unavailable. "
                "Calculated option IV is not an IV percentile."
            )

        # Filter options by liquidity
        filtered_options = self._filter_options_by_liquidity(options_chain)

        if not filtered_options:
            self.log_info("No liquid options found, skipping entry signals")
            return [], []

        # Build prompt
        prompt = self._build_entry_prompt(market_data, regime, filtered_options, front_expiry_date, back_expiry_date)

        # Call LLM (increased max_tokens for detailed evaluation of all strikes)
        with self.usage_tracker.track("entry_signals", self.agent_name) as session:
            response = self._call_llm(prompt, max_tokens=6000)
            session.log(
                response.usage.input_tokens,
                response.usage.output_tokens,
                metadata={"symbol": market_data.symbol}
            )

        # Parse response
        recommendations, strike_evaluations = self._parse_entry_response(response, market_data.symbol)

        # Limit to max recommendations
        recommendations = recommendations[:self.max_recommendations]

        self.log_info(
            f"Generated {len(recommendations)} entry recommendations"
        )

        return recommendations, strike_evaluations

    def _filter_options_by_liquidity(
        self,
        options_chain: Dict[float, Dict[str, Any]]
    ) -> Dict[float, Dict[str, Any]]:
        """Filter options by liquidity criteria."""
        min_oi = self.entry_filters.get("min_open_interest", 1000)
        min_volume = self.entry_filters.get("min_volume", 500)

        filtered = {}
        for strike, data in options_chain.items():
            if (data.get("oi", 0) >= min_oi and
                data.get("volume", 0) >= min_volume):
                filtered[strike] = data

        return filtered

    def _build_entry_prompt(
        self,
        market_data: MarketDataSnapshot,
        regime: MarketRegime,
        options: Dict[float, Dict[str, Any]],
        front_expiry_date = None,
        back_expiry_date = None
    ) -> str:
        """Build LLM prompt for entry signals."""
        # Format options chain
        options_str = "\n".join([
            f"Strike {strike}: OI={data['oi']:,}, Volume={data['volume']:,}, calculated IV={data['iv']:.2f}, LTP=₹{data['ltp']}"
            for strike, data in sorted(options.items())
        ])

        # Get trading rules
        trading_rules = self.config.get_trading_rules()
        entry_criteria = trading_rules.entry_criteria

        return f"""You are advising on calendar spread options entries for {market_data.symbol}.

Market Context:
- Regime: {regime.classification.value} (confidence: {regime.confidence:.2f})
- Spot Price: ₹{market_data.spot_price:,.2f}
- IV Percentile: {market_data.iv_percentile}
- {regime.llm_rationale}

Liquid Options (filtered by OI > 1000, Volume > 500):
{options_str}

Constitutional Requirements:
- Front leg: {entry_criteria['front_leg']['min_days_to_expiry']}-{entry_criteria['front_leg']['max_days_to_expiry']} days to expiry (weekly or monthly)
- Back leg: {entry_criteria['back_leg']['min_days_to_expiry']}-{entry_criteria['back_leg']['max_days_to_expiry']} days to expiry (MUST use monthly expiry - last Thursday of the month)
- Same strike for both legs
- Risk/reward ratio > {self.entry_filters.get('min_risk_reward', 2.0)}:1
- Only enter when conditions are favorable
- IMPORTANT: Back leg MUST be the monthly expiry (last Thursday) for maximum liquidity and open interest

Your task:
1. EVALUATE ALL strikes above with their actual market data values
2. SELECT exactly 3 calendar spread opportunities ranked by overall assessment

For EACH strike in the options chain above, provide:
- Actual Open Interest (from the data provided above)
- Actual Volume (from the data provided above)
- Actual IV (from the data provided above)
- Expected Risk/Reward ratio for calendar spread at this strike
- Overall Score (0-10) for ranking purposes only
- Brief notes on key characteristics

Then select the top 3 as recommendations.

CRITICAL DATE INSTRUCTIONS - USE THESE EXACT DATES:
- TODAY'S DATE: {date.today().isoformat()}
- Front leg expiry: {front_expiry_date.isoformat() if front_expiry_date else 'TBD'}
- Back leg expiry: {back_expiry_date.isoformat() if back_expiry_date else 'TBD'} (monthly expiry)
- YOU MUST USE THESE EXACT EXPIRY DATES in your recommendations
- DO NOT calculate your own dates - use the ones provided above

Respond with JSON:
{{
  "strike_evaluations": [
    {{
      "strike": 26050.0,
      "option_type": "CE",
      "moneyness": "ITM|ATM|OTM",
      "open_interest": 13000,
      "volume": 4000,
      "iv": 0.28,
      "risk_reward": 2.3,
      "overall_score": 7.4,
      "notes": "Brief note on key characteristics"
    }}
  ],
  "recommendations": [
    {{
      "strike": 26150.0,
      "option_type": "CE",
      "front_expiry": "YYYY-MM-DD",
      "back_expiry": "YYYY-MM-DD",
      "position_size_lots": 1,
      "expected_risk_reward": 2.8,
      "rationale": "Detailed explanation (minimum 50 characters)"
    }}
  ]
}}

Respond only with valid JSON."""

    def _call_llm(self, prompt: str, max_tokens: int = 2000):
        """Call Anthropic API."""
        llm_config = self.get_llm_config()

        response = self.client.messages.create(
            model=llm_config['model'],
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response

    def _parse_entry_response(
        self,
        response,
        symbol: str
    ) -> tuple[List[Recommendation], List[StrikeEvaluation]]:
        """Parse LLM response into Recommendation objects and strike evaluations."""
        try:
            # Extract text (skip thinking blocks)
            text = next((b.text for b in response.content if hasattr(b, "text")), None)
            if not text:
                raise ValueError("No text content in response")

            # Strip markdown code fences if present
            text = text.strip()
            if text.startswith("```json"):
                text = text[7:]  # Remove ```json
            if text.startswith("```"):
                text = text[3:]  # Remove ```
            if text.endswith("```"):
                text = text[:-3]  # Remove trailing ```
            text = text.strip()

            # Parse JSON
            data = json.loads(text)

            # Parse strike evaluations
            strike_evaluations = []
            for eval_data in data.get("strike_evaluations", []):
                try:
                    evaluation = StrikeEvaluation(
                        strike=float(eval_data["strike"]),
                        option_type=eval_data["option_type"],
                        moneyness=eval_data["moneyness"],
                        open_interest=int(eval_data["open_interest"]),
                        volume=int(eval_data["volume"]),
                        iv=float(eval_data["iv"]),
                        risk_reward=float(eval_data["risk_reward"]),
                        overall_score=float(eval_data["overall_score"]),
                        notes=eval_data.get("notes", "")
                    )
                    strike_evaluations.append(evaluation)
                except (KeyError, ValueError) as e:
                    self.log_error(f"Failed to parse strike evaluation", e)
                    continue

            # Sort by overall score and assign ranks
            strike_evaluations.sort(key=lambda x: x.overall_score, reverse=True)
            for i, eval in enumerate(strike_evaluations[:3], 1):
                eval.rank = i

            # Parse recommendations
            recommendations = []
            for rec_data in data.get("recommendations", []):
                try:
                    # Parse dates
                    front_expiry = date.fromisoformat(rec_data["front_expiry"])
                    back_expiry = date.fromisoformat(rec_data["back_expiry"])

                    # CRITICAL VALIDATION: Ensure dates are in the future, not past
                    today = date.today()
                    if front_expiry < today:
                        self.log_error(f"LLM returned past date for front_expiry: {front_expiry}, today is {today}. SKIPPING this recommendation.")
                        continue
                    if back_expiry < today:
                        self.log_error(f"LLM returned past date for back_expiry: {back_expiry}, today is {today}. SKIPPING this recommendation.")
                        continue

                    # Validate front leg is within acceptable range (15-30 days)
                    days_to_front = (front_expiry - today).days
                    if not (15 <= days_to_front <= 30):
                        self.log_error(f"Front leg expiry {front_expiry} is {days_to_front} days away (expected 15-30). SKIPPING.")
                        continue

                    # Validate back leg is within acceptable range (31-65 days)
                    days_to_back = (back_expiry - today).days
                    if not (31 <= days_to_back <= 65):
                        self.log_error(f"Back leg expiry {back_expiry} is {days_to_back} days away (expected 31-65). SKIPPING.")
                        continue

                    # Create SuggestedEntry
                    suggested_entry = SuggestedEntry(
                        strike=float(rec_data["strike"]),
                        option_type=OptionType[rec_data["option_type"]],
                        front_expiry=front_expiry,
                        back_expiry=back_expiry,
                        position_size_lots=int(rec_data["position_size_lots"]),
                        expected_risk_reward=float(rec_data["expected_risk_reward"])
                    )

                    # Create Recommendation
                    recommendation = Recommendation(
                        rec_type=RecommendationType.ENTRY,
                        priority=Priority.INFO,  # Entry signals are INFO
                        symbol=symbol,
                        action="ENTER",
                        rationale=rec_data["rationale"],
                        suggested_entry=suggested_entry
                    )

                    recommendations.append(recommendation)

                except (KeyError, ValueError) as e:
                    self.log_error(f"Failed to parse individual recommendation", e)
                    continue

            return recommendations, strike_evaluations

        except (json.JSONDecodeError, KeyError) as e:
            self.log_error(f"Failed to parse entry response", e)
            return [], []

    def generate_adjustments(
        self,
        positions: List[Any],  # CalendarSpreadPosition
        triggers: Dict[str, List[str]],
        market_data: Dict[str, MarketDataSnapshot],
        regime: MarketRegime
    ) -> List[Recommendation]:
        """
        Generate adjustment recommendations for triggered positions.

        Args:
            positions: List of calendar spread positions
            triggers: Dict of position_id -> list of triggered conditions
            market_data: Current market data by symbol
            regime: Market regime analysis

        Returns:
            List of adjustment recommendations
        """
        self.log_info(f"Generating adjustment recommendations for {len(positions)} positions")

        recommendations = []

        for position in positions:
            position_triggers = triggers.get(position.position_id, [])

            if not position_triggers:
                continue

            # Get market data for this symbol
            symbol_data = market_data.get(position.symbol)
            if not symbol_data:
                self.log_error(f"No market data for {position.symbol}")
                continue

            # Build prompt
            prompt = self._build_adjustment_prompt(
                position,
                position_triggers,
                symbol_data,
                regime
            )

            # Call LLM
            with self.usage_tracker.track("adjustment_recommendation", self.agent_name) as session:
                response = self._call_llm(prompt, max_tokens=2000)
                session.log(
                    response.usage.input_tokens,
                    response.usage.output_tokens,
                    metadata={
                        "position_id": position.position_id,
                        "triggers": position_triggers
                    }
                )

            # Parse response
            recommendation = self._parse_adjustment_response(response, position)
            if recommendation:
                recommendations.append(recommendation)

        self.log_info(f"Generated {len(recommendations)} adjustment recommendations")
        return recommendations

    def _build_adjustment_prompt(
        self,
        position: Any,  # CalendarSpreadPosition
        triggers: List[str],
        market_data: MarketDataSnapshot,
        regime: MarketRegime
    ) -> str:
        """Build LLM prompt for adjustment recommendation."""
        trigger_descriptions = {
            "profit_target": f"Position has reached {position.pnl_percentage:.1f}% profit (target: 30%)",
            "stop_loss": f"Position has loss of {position.pnl_percentage:.1f}% (stop: -50%)",
            "spot_movement": f"Spot moved from ₹{position.entry_spot:,.0f} to ₹{market_data.spot_price:,.0f}",
            "iv_spike": "IV has spiked significantly"
        }

        triggered_conditions = "\n".join([
            f"- {trigger_descriptions.get(t, t)}"
            for t in triggers
        ])

        return f"""You are advising on a calendar spread position requiring adjustment.

Position Details:
- Symbol: {position.symbol}
- Strike: ₹{position.front_leg.strike} {position.front_leg.option_type.value}
- Entry Date: {position.entry_date}
- Days Held: {position.days_held}
- Current P&L: {position.pnl_percentage:.1f}% (₹{position.total_pnl:,.0f})

Leg Details:
- Front Leg: Expires {position.front_leg.expiry_date} ({position.front_leg.days_to_expiry} days)
  Entry: ₹{position.front_leg.entry_price}, Current: ₹{position.front_leg.current_price}
- Back Leg: Expires {position.back_leg.expiry_date} ({position.back_leg.days_to_expiry} days)
  Entry: ₹{position.back_leg.entry_price}, Current: ₹{position.back_leg.current_price}

Net Greeks:
- Delta: {position.net_greeks['delta']:.2f}
- Theta: ₹{position.net_greeks['theta']:.0f}/day
- Vega: {position.net_greeks['vega']:.2f}

Market Context:
- Current Spot: ₹{market_data.spot_price:,.0f} (Entry: ₹{position.entry_spot:,.0f})
- Current Regime: {regime.classification.value}
- {regime.llm_rationale}

Triggered Conditions:
{triggered_conditions}

Recommend ONE specific action:
- take_profit: Close position and lock in gains
- exit_position: Close due to stop loss or risk
- roll_strikes: Adjust strikes to new ATM
- close_early: Exit before expiry due to risk
- hold_and_monitor: Continue monitoring without action

Provide:
1. Recommended action
2. Priority (CRITICAL for stop loss, WARNING for profit target, INFO otherwise)
3. Detailed rationale (minimum 50 characters explaining why this action now)

Respond with JSON:
{{
  "action": "take_profit|exit_position|roll_strikes|close_early|hold_and_monitor",
  "priority": "CRITICAL|WARNING|INFO",
  "rationale": "Detailed explanation (minimum 50 characters)"
}}

Respond only with valid JSON."""

    def _parse_adjustment_response(
        self,
        response,
        position: Any  # CalendarSpreadPosition
    ) -> Optional[Recommendation]:
        """Parse LLM response into adjustment Recommendation."""
        try:
            text = next((b.text for b in response.content if hasattr(b, "text")), None)
            if not text:
                raise ValueError("No text content in response")
            data = json.loads(text)

            # Map priority string to enum
            priority_map = {
                "CRITICAL": Priority.CRITICAL,
                "WARNING": Priority.WARNING,
                "INFO": Priority.INFO
            }
            priority = priority_map.get(data["priority"], Priority.INFO)

            recommendation = Recommendation(
                rec_type=RecommendationType.ADJUSTMENT,
                priority=priority,
                symbol=position.symbol,
                action=data["action"].upper(),
                rationale=data["rationale"],
                position_ref=position.position_id
            )

            return recommendation

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.log_error(f"Failed to parse adjustment response", e)
            return None
