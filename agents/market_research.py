"""Market Research Agent - LLM-based market regime analysis."""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from anthropic import Anthropic

from agents.base_agent import BaseAgent
from models.market_data import MarketDataSnapshot, MarketRegime, RegimeClassification
from utils.config_loader import get_config


class MarketResearchAgent(BaseAgent):
    """Analyze market regime using LLM reasoning."""

    def __init__(self):
        """Initialize Market Research Agent."""
        super().__init__("MarketResearchAgent")

        # Initialize Anthropic client
        api_key = self.config.get_anthropic_api_key()
        self.client = Anthropic(api_key=api_key)

        # Cache for regime analysis (30 minutes per config)
        self.cache_duration = timedelta(
            minutes=self.agent_config.get("cache_duration_minutes", 30)
        )
        self._cached_regime: Optional[MarketRegime] = None
        self._cache_timestamp: Optional[datetime] = None

    def analyze_regime(
        self,
        market_data: MarketDataSnapshot,
        historical_data: List[Dict[str, Any]]
    ) -> MarketRegime:
        """
        Analyze market regime using LLM.

        Args:
            market_data: Current market snapshot
            historical_data: Recent historical OHLC data

        Returns:
            MarketRegime with classification and analysis
        """
        # Check cache
        if self._is_cache_valid():
            self.log_info("Using cached regime analysis")
            return self._cached_regime

        self.log_info(
            f"Analyzing market regime for {market_data.symbol}",
            spot_price=market_data.spot_price,
            iv_percentile=market_data.iv_percentile
        )

        # Build prompt
        prompt = self._build_regime_prompt(market_data, historical_data)

        # Call LLM
        with self.usage_tracker.track("market_regime", self.agent_name) as session:
            response = self._call_llm(prompt)
            session.log(
                response.usage.input_tokens,
                response.usage.output_tokens,
                metadata={"symbol": market_data.symbol}
            )

        # Parse response
        regime = self._parse_regime_response(response)

        # Cache result
        self._cached_regime = regime
        self._cache_timestamp = datetime.now()

        self.log_info(
            f"Regime identified: {regime.classification.value}",
            confidence=regime.confidence
        )

        return regime

    def _is_cache_valid(self) -> bool:
        """Check if cached regime is still valid."""
        if self._cached_regime is None or self._cache_timestamp is None:
            return False

        elapsed = datetime.now() - self._cache_timestamp
        return elapsed < self.cache_duration

    def _build_regime_prompt(
        self,
        market_data: MarketDataSnapshot,
        historical_data: List[Dict[str, Any]]
    ) -> str:
        """Build LLM prompt for regime analysis."""
        # Format historical data
        hist_str = "\n".join([
            f"{d['date']}: Close={d['close']}, High={d['high']}, Low={d['low']}"
            for d in historical_data[-10:]  # Last 10 days
        ])

        return f"""Analyze the current market regime for {market_data.symbol} options trading.

Current Market Data:
- Spot Price: ₹{market_data.spot_price:,.2f}
- IV Percentile: {market_data.iv_percentile}
- Volume: {market_data.volume:,}
- Open Interest: {market_data.open_interest:,}
- Timestamp: {market_data.timestamp}

Recent Price History:
{hist_str}

Your task is to classify the market regime into ONE of these categories:
1. TRENDING_BULL - Strong upward trend with momentum
2. TRENDING_BEAR - Strong downward trend with momentum
3. SIDEWAYS - Range-bound, low directional movement
4. HIGH_VOLATILITY - Elevated IV with unpredictable swings

Provide your analysis as JSON with this structure:
{{
  "classification": "TRENDING_BULL|TRENDING_BEAR|SIDEWAYS|HIGH_VOLATILITY",
  "confidence": 0.0-1.0,
  "indicators": {{
    "trend_strength": "strong|medium|weak",
    "volatility": "high|medium|low",
    "direction": "up|down|neutral|erratic"
  }},
  "rationale": "Detailed explanation (2-3 sentences)"
}}

Focus on:
- Price momentum and trend direction
- IV percentile (< 30 = low, 30-60 = medium, > 60 = high)
- Volume and OI trends
- Recent price range behavior

Respond only with valid JSON."""

    def _call_llm(self, prompt: str):
        """Call Anthropic API."""
        llm_config = self.get_llm_config()

        response = self.client.messages.create(
            model=llm_config['model'],
            max_tokens=llm_config['max_tokens'],
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response

    def _parse_regime_response(self, response) -> MarketRegime:
        """Parse LLM response into MarketRegime."""
        try:
            # Extract text from response (skip thinking blocks)
            text = None
            for block in response.content:
                if hasattr(block, 'text'):
                    text = block.text
                    break

            if not text:
                raise ValueError("No text content in response")

            # Parse JSON
            data = json.loads(text)

            # Map classification string to enum
            classification_str = data["classification"]
            classification = RegimeClassification[classification_str]

            regime = MarketRegime(
                classification=classification,
                confidence=float(data["confidence"]),
                indicators=data["indicators"],
                llm_rationale=data["rationale"],
                timestamp=datetime.now()
            )

            return regime

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.log_error(f"Failed to parse regime response", e)

            # Return default SIDEWAYS regime on parse failure
            return MarketRegime(
                classification=RegimeClassification.SIDEWAYS,
                confidence=0.5,
                indicators={"error": "parse_failed"},
                llm_rationale="Failed to parse LLM response, defaulting to SIDEWAYS",
                timestamp=datetime.now()
            )
