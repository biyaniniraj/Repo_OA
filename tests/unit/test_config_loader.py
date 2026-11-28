"""Unit tests for configuration loader."""

import pytest
from pathlib import Path
from utils.config_loader import ConfigLoader, SystemConfig, TradingRulesConfig


class TestConfigLoader:
    """Test configuration loading and validation."""

    @pytest.fixture
    def config_loader(self):
        """Create config loader with project config directory."""
        config_dir = Path(__file__).parent.parent.parent / "config"
        return ConfigLoader(config_dir=config_dir)

    def test_load_system_config(self, config_loader):
        """Test loading system configuration."""
        config = config_loader.get_system_config()

        assert isinstance(config, SystemConfig)
        assert config.name == "Calendar Spread Advisor"
        assert config.version == "1.0.0"
        assert config.timezone == "Asia/Kolkata"

    def test_market_hours_config(self, config_loader):
        """Test market hours configuration."""
        config = config_loader.get_system_config()

        assert config.market_hours.start_time == "09:15"
        assert config.market_hours.end_time == "15:30"
        assert 0 in config.market_hours.trading_days  # Monday
        assert 4 in config.market_hours.trading_days  # Friday

    def test_agent_config(self, config_loader):
        """Test agent-specific configuration."""
        config = config_loader.get_system_config()

        # Market research agent
        market_research = config.agents.get("market_research")
        assert market_research is not None
        assert market_research.get("llm_model") == "claude-sonnet-4"
        assert market_research.get("temperature") == 0.3
        assert market_research.get("cache_duration_minutes") == 30

        # Strategy advisor agent
        strategy_advisor = config.agents.get("strategy_advisor")
        assert strategy_advisor is not None
        entry_filters = strategy_advisor.get("entry_filters", {})
        assert entry_filters.get("min_open_interest") == 1000
        assert entry_filters.get("min_volume") == 500

    def test_load_trading_rules(self, config_loader):
        """Test loading trading rules."""
        rules = config_loader.get_trading_rules()

        assert isinstance(rules, TradingRulesConfig)

        # Entry criteria
        entry = rules.entry_criteria
        assert entry["front_leg"]["min_days_to_expiry"] == 1
        assert entry["front_leg"]["max_days_to_expiry"] == 30
        assert entry["back_leg"]["min_days_to_expiry"] == 31
        assert entry["back_leg"]["max_days_to_expiry"] == 65

        # Adjustment triggers
        triggers = rules.adjustment_triggers
        assert triggers["profit_target"]["threshold_pct"] == 30.0
        assert triggers["stop_loss"]["threshold_pct"] == -50.0

    def test_load_holidays(self, config_loader):
        """Test loading NSE holiday calendar."""
        holidays = config_loader.get_holidays()

        assert 2026 in holidays
        assert 2027 in holidays

        # Check 2026 has holidays
        holidays_2026 = holidays[2026]
        assert len(holidays_2026) > 0

        # Check Republic Day 2026
        republic_day = next(
            (h for h in holidays_2026 if h["name"] == "Republic Day"),
            None
        )
        assert republic_day is not None
        assert republic_day["date"] == "2026-01-26"

    def test_config_caching(self, config_loader):
        """Test that configs are cached after first load."""
        config1 = config_loader.get_system_config()
        config2 = config_loader.get_system_config()

        # Should return same instance (cached)
        assert config1 is config2

    def test_invalid_config_path(self):
        """Test error handling for invalid config path."""
        invalid_loader = ConfigLoader(config_dir=Path("/nonexistent"))

        with pytest.raises(FileNotFoundError):
            invalid_loader.get_system_config()
