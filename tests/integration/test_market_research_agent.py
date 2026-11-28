"""Integration tests for Market Research Agent."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch
from models.market_data import MarketDataSnapshot, MarketRegime, RegimeClassification


class TestMarketResearchAgent:
    """Test Market Research Agent with mocked LLM responses."""

    @pytest.fixture
    def sample_market_data(self):
        """Create sample market data."""
        return MarketDataSnapshot(
            symbol="NIFTY",
            spot_price=22000.0,
            iv_percentile=35.0,
            volume=1500000,
            open_interest=8000000,
            timestamp=datetime.now()
        )

    @pytest.fixture
    def sample_historical_data(self):
        """Create sample historical data."""
        return [
            {"date": "2026-11-20", "close": 21900, "high": 22100, "low": 21850},
            {"date": "2026-11-21", "close": 21950, "high": 22000, "low": 21900},
            {"date": "2026-11-22", "close": 22000, "high": 22050, "low": 21950},
            {"date": "2026-11-25", "close": 21980, "high": 22020, "low": 21950},
            {"date": "2026-11-26", "close": 22000, "high": 22030, "low": 21970},
        ]

    @pytest.mark.asyncio
    async def test_analyze_sideways_regime(self, sample_market_data, sample_historical_data):
        """Test identification of SIDEWAYS regime."""
        from agents.market_research import MarketResearchAgent

        agent = MarketResearchAgent()

        # Mock LLM response for sideways market
        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "classification": "SIDEWAYS",
            "confidence": 0.85,
            "indicators": {
                "trend_strength": "weak",
                "volatility": "low",
                "price_range_days": 5,
                "direction": "neutral"
            },
            "rationale": "Market trading in tight range around 22000. Low volatility with IV percentile at 35. Weak trend strength indicates consolidation phase."
        }''')]
        mock_response.usage = Mock(input_tokens=2000, output_tokens=500)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            regime = agent.analyze_regime(sample_market_data, sample_historical_data)

        assert isinstance(regime, MarketRegime)
        assert regime.classification == RegimeClassification.SIDEWAYS
        assert regime.confidence == 0.85
        assert "consolidation" in regime.llm_rationale.lower()

    @pytest.mark.asyncio
    async def test_analyze_trending_bull_regime(self, sample_market_data, sample_historical_data):
        """Test identification of TRENDING_BULL regime."""
        from agents.market_research import MarketResearchAgent

        agent = MarketResearchAgent()

        # Mock LLM response for bullish trend
        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "classification": "TRENDING_BULL",
            "confidence": 0.78,
            "indicators": {
                "trend_strength": "strong",
                "volatility": "medium",
                "direction": "up",
                "momentum": "positive"
            },
            "rationale": "Strong upward momentum with higher highs and higher lows. Positive price action suggests bullish trend."
        }''')]
        mock_response.usage = Mock(input_tokens=2000, output_tokens=500)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            regime = agent.analyze_regime(sample_market_data, sample_historical_data)

        assert regime.classification == RegimeClassification.TRENDING_BULL
        assert regime.confidence > 0.7
        assert "bullish" in regime.llm_rationale.lower() or "upward" in regime.llm_rationale.lower()

    @pytest.mark.asyncio
    async def test_analyze_high_volatility_regime(self, sample_market_data, sample_historical_data):
        """Test identification of HIGH_VOLATILITY regime."""
        from agents.market_research import MarketResearchAgent

        # Modify market data for high volatility
        sample_market_data.iv_percentile = 85.0

        agent = MarketResearchAgent()

        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "classification": "HIGH_VOLATILITY",
            "confidence": 0.92,
            "indicators": {
                "volatility": "high",
                "iv_percentile": 85,
                "price_swings": "large",
                "direction": "erratic"
            },
            "rationale": "IV percentile at 85 indicates elevated volatility. Large intraday swings and unpredictable movement."
        }''')]
        mock_response.usage = Mock(input_tokens=2000, output_tokens=500)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            regime = agent.analyze_regime(sample_market_data, sample_historical_data)

        assert regime.classification == RegimeClassification.HIGH_VOLATILITY
        assert regime.confidence > 0.9

    @pytest.mark.asyncio
    async def test_cache_behavior(self, sample_market_data, sample_historical_data):
        """Test that regime analysis results are cached."""
        from agents.market_research import MarketResearchAgent

        agent = MarketResearchAgent()

        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "classification": "SIDEWAYS",
            "confidence": 0.85,
            "indicators": {"trend": "neutral"},
            "rationale": "Consolidation phase"
        }''')]
        mock_response.usage = Mock(input_tokens=2000, output_tokens=500)

        with patch.object(agent, '_call_llm', return_value=mock_response) as mock_call:
            # First call
            regime1 = agent.analyze_regime(sample_market_data, sample_historical_data)

            # Second call within cache window (should use cached result)
            regime2 = agent.analyze_regime(sample_market_data, sample_historical_data)

            # LLM should only be called once
            assert mock_call.call_count == 1
            assert regime1.classification == regime2.classification

    def test_agent_initialization(self):
        """Test that agent initializes correctly."""
        from agents.market_research import MarketResearchAgent

        agent = MarketResearchAgent()
        assert agent.agent_name == "MarketResearchAgent"
        assert hasattr(agent, 'logger')
        assert hasattr(agent, 'usage_tracker')
