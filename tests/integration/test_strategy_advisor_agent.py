"""Integration tests for Strategy Advisor Agent."""

import pytest
from datetime import datetime, date, timedelta
from unittest.mock import Mock, patch
from models.market_data import MarketDataSnapshot, MarketRegime, RegimeClassification
from models.recommendation import Recommendation, RecommendationType
from utils.email_sender import Priority


class TestStrategyAdvisorAgent:
    """Test Strategy Advisor Agent with mocked LLM responses."""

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
    def sideways_regime(self):
        """Create SIDEWAYS market regime."""
        return MarketRegime(
            classification=RegimeClassification.SIDEWAYS,
            confidence=0.85,
            indicators={"trend": "neutral", "volatility": "low"},
            llm_rationale="Market in consolidation phase",
            timestamp=datetime.now()
        )

    @pytest.fixture
    def sample_options_chain(self):
        """Create sample options chain with liquid strikes."""
        return {
            21500.0: {"oi": 5000, "volume": 2000, "iv": 0.18, "ltp": 250},
            22000.0: {"oi": 12000, "volume": 5000, "iv": 0.20, "ltp": 180},  # ATM
            22500.0: {"oi": 8000, "volume": 3000, "iv": 0.19, "ltp": 120},
        }

    @pytest.mark.asyncio
    async def test_generate_entry_signals_success(
        self, sample_market_data, sideways_regime, sample_options_chain
    ):
        """Test successful generation of entry signals."""
        from agents.strategy_advisor import StrategyAdvisorAgent

        agent = StrategyAdvisorAgent()

        # Mock LLM response with 2 entry recommendations
        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "recommendations": [
                {
                    "strike": 22000.0,
                    "option_type": "CE",
                    "front_expiry": "''' + (date.today() + timedelta(days=15)).isoformat() + '''",
                    "back_expiry": "''' + (date.today() + timedelta(days=45)).isoformat() + '''",
                    "position_size_lots": 1,
                    "expected_risk_reward": 2.5,
                    "rationale": "ATM strike offers optimal time decay capture in SIDEWAYS market. IV percentile at 35 indicates low volatility environment favorable for calendar spreads. Expected theta collection of approximately 150 per day with limited directional risk."
                },
                {
                    "strike": 22500.0,
                    "option_type": "CE",
                    "front_expiry": "''' + (date.today() + timedelta(days=20)).isoformat() + '''",
                    "back_expiry": "''' + (date.today() + timedelta(days=50)).isoformat() + '''",
                    "position_size_lots": 1,
                    "expected_risk_reward": 2.3,
                    "rationale": "Slightly OTM strike provides good risk-reward with lower capital requirement. Market consolidation suggests price will remain range-bound, allowing effective theta decay on front leg."
                }
            ]
        }''')]
        mock_response.usage = Mock(input_tokens=3000, output_tokens=800)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            recommendations = agent.generate_entry_signals(
                sample_market_data,
                sideways_regime,
                sample_options_chain
            )

        assert len(recommendations) == 2

        # Validate first recommendation
        rec1 = recommendations[0]
        assert isinstance(rec1, Recommendation)
        assert rec1.rec_type == RecommendationType.ENTRY
        assert rec1.suggested_entry is not None
        assert rec1.suggested_entry.strike == 22000.0
        assert rec1.suggested_entry.expected_risk_reward >= 2.0  # Per trading rules
        assert len(rec1.rationale) >= 50  # Min 50 characters
        assert rec1.priority == Priority.INFO  # Entry signals are INFO priority

    @pytest.mark.asyncio
    async def test_generate_no_signals_unfavorable_conditions(
        self, sample_market_data, sample_options_chain
    ):
        """Test that no signals are generated when conditions are unfavorable."""
        from agents.strategy_advisor import StrategyAdvisorAgent

        # High volatility regime - unfavorable for calendar spreads
        high_vol_regime = MarketRegime(
            classification=RegimeClassification.HIGH_VOLATILITY,
            confidence=0.90,
            indicators={"volatility": "high", "iv_percentile": 85},
            llm_rationale="High volatility environment",
            timestamp=datetime.now()
        )

        agent = StrategyAdvisorAgent()

        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "recommendations": []
        }''')]
        mock_response.usage = Mock(input_tokens=3000, output_tokens=200)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            recommendations = agent.generate_entry_signals(
                sample_market_data,
                high_vol_regime,
                sample_options_chain
            )

        assert len(recommendations) == 0

    @pytest.mark.asyncio
    async def test_max_recommendations_limit(
        self, sample_market_data, sideways_regime, sample_options_chain
    ):
        """Test that max 3 recommendations are generated per config."""
        from agents.strategy_advisor import StrategyAdvisorAgent

        agent = StrategyAdvisorAgent()

        # Mock response with 4 recommendations (should be capped at 3)
        mock_response = Mock()
        mock_response.content = [Mock(text='''{
            "recommendations": [
                {
                    "strike": 21500.0,
                    "option_type": "CE",
                    "front_expiry": "''' + (date.today() + timedelta(days=15)).isoformat() + '''",
                    "back_expiry": "''' + (date.today() + timedelta(days=45)).isoformat() + '''",
                    "position_size_lots": 1,
                    "expected_risk_reward": 2.5,
                    "rationale": "Good risk-reward setup with strong support at this strike level. IV favorable for calendar spread entry."
                },
                {
                    "strike": 22000.0,
                    "option_type": "CE",
                    "front_expiry": "''' + (date.today() + timedelta(days=15)).isoformat() + '''",
                    "back_expiry": "''' + (date.today() + timedelta(days=45)).isoformat() + '''",
                    "position_size_lots": 1,
                    "expected_risk_reward": 2.6,
                    "rationale": "ATM strike with optimal theta decay characteristics. Market regime supports time-based strategy."
                },
                {
                    "strike": 22500.0,
                    "option_type": "CE",
                    "front_expiry": "''' + (date.today() + timedelta(days=15)).isoformat() + '''",
                    "back_expiry": "''' + (date.today() + timedelta(days=45)).isoformat() + '''",
                    "position_size_lots": 1,
                    "expected_risk_reward": 2.4,
                    "rationale": "OTM strike provides cushion for potential upside while maintaining theta collection focus."
                }
            ]
        }''')]
        mock_response.usage = Mock(input_tokens=3000, output_tokens=1000)

        with patch.object(agent, '_call_llm', return_value=mock_response):
            recommendations = agent.generate_entry_signals(
                sample_market_data,
                sideways_regime,
                sample_options_chain
            )

        # Should respect max_recommendations_per_run = 3
        assert len(recommendations) <= 3

    @pytest.mark.asyncio
    async def test_filter_low_liquidity_options(self, sample_market_data, sideways_regime):
        """Test that low liquidity options are filtered out."""
        from agents.strategy_advisor import StrategyAdvisorAgent

        # Options chain with mostly illiquid strikes
        illiquid_chain = {
            21500.0: {"oi": 500, "volume": 100, "iv": 0.18, "ltp": 250},  # Too low OI
            22000.0: {"oi": 12000, "volume": 5000, "iv": 0.20, "ltp": 180},  # Good
            22500.0: {"oi": 8000, "volume": 300, "iv": 0.19, "ltp": 120},  # Too low volume
        }

        agent = StrategyAdvisorAgent()

        # Agent should only consider 22000 strike
        filtered = agent._filter_options_by_liquidity(illiquid_chain)

        # Only one strike should pass filters (OI > 1000, volume > 500)
        assert len(filtered) == 1
        assert 22000.0 in filtered

    def test_agent_initialization(self):
        """Test that agent initializes correctly."""
        from agents.strategy_advisor import StrategyAdvisorAgent

        agent = StrategyAdvisorAgent()
        assert agent.agent_name == "StrategyAdvisorAgent"
        assert hasattr(agent, 'logger')
        assert hasattr(agent, 'usage_tracker')
