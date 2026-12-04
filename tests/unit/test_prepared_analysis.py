"""Tests for the isolated, fail-closed analysis workflow."""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

import main
from agents.orchestrator import Orchestrator
from agents.position_monitor import PositionMonitorAgent
from agents.strategy_advisor import StrategyAdvisorAgent
from scripts import run_prepared_analysis
from utils.greeks_calculator import GreeksCalculator, estimate_iv_from_price
from utils.config_loader import get_config
from utils.kite_mcp_client import KiteMCPClient


def bundle_with_quotes():
    now = datetime.now().astimezone()
    front = (now + timedelta(days=20)).date()
    back = (now + timedelta(days=55)).date()
    spot = 25000
    quotes = {}
    calculator = GreeksCalculator(risk_free_rate=0.07)
    for expiry in (front, back):
        prefix = f"NFO:NIFTY{expiry.strftime('%y%b').upper()}"
        for offset in range(-500, 501, 100):
            strike = spot + offset
            price = calculator.calculate_all(
                spot, strike, (expiry - now.date()).days, 0.2
            )["price"]
            quotes[f"{prefix}{spot + offset}CE"] = {
                "timestamp": now.isoformat(),
                "last_trade_time": now.isoformat(),
                "last_price": price,
                "oi": 1000,
                "volume": 500,
            }
    return {
        "fetched_at": now.isoformat(),
        "positions_complete": True,
        "positions": [],
        "market_data": {
            "NSE:NIFTY 50": {"timestamp": now.isoformat(), "last_price": spot}
        },
        "historical": {
            "NSE:NIFTY 50": [
                {"date": now.isoformat(), "close": spot, "high": spot, "low": spot}
            ]
        },
        "option_chains": {
            "NIFTY": {"expiries": [front.isoformat(), back.isoformat()]}
        },
        "quotes": quotes,
    }


def test_preparation_writes_isolated_cache(tmp_path):
    bundle = bundle_with_quotes()
    run_prepared_analysis.prepare_cache(bundle, tmp_path)
    positions = json.loads((tmp_path / "positions.json").read_text())
    assert positions["positions"] == []
    assert positions["timestamp"] == bundle["fetched_at"]
    orchestrator = Orchestrator.__new__(Orchestrator)
    orchestrator.logger = logging.getLogger(__name__)
    orchestrator.config = get_config()
    orchestrator.kite_client = KiteMCPClient()
    orchestrator.kite_client.cache_dir = tmp_path
    chain, quotes, _, _ = orchestrator._fetch_options_chain("NIFTY")
    assert chain[25000.0]["iv"] == pytest.approx(0.2, abs=1e-4)
    assert all(quote["iv_source"] == "black_scholes_live_ltp" for quote in quotes.values())


@pytest.mark.parametrize("field", ["oi", "volume", "last_price", "last_trade_time"])
def test_missing_option_data_stops_preparation(tmp_path, field):
    bundle = bundle_with_quotes()
    del next(iter(bundle["quotes"].values()))[field]
    with pytest.raises(ValueError, match="last trade" if field == "last_trade_time" else field):
        run_prepared_analysis.prepare_cache(bundle, tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "option_type,price",
    [("CE", 10.450583572), ("PE", 5.573526022)],
)
def test_implied_volatility_matches_known_black_scholes_prices(option_type, price):
    iv = estimate_iv_from_price(price, 100, 100, 365, option_type, 0.05)
    assert iv == pytest.approx(0.20, abs=1e-8)


@pytest.mark.parametrize("price,days", [(0, 30), (200, 30), (5, 0)])
def test_iv_calculation_rejects_invalid_inputs(price, days):
    with pytest.raises(ValueError):
        estimate_iv_from_price(price, 100, 100, days)


def test_preparation_rejects_stale_or_incomplete_data(tmp_path):
    bundle = bundle_with_quotes()
    bundle["fetched_at"] = (datetime.now().astimezone() - timedelta(minutes=6)).isoformat()
    with pytest.raises(ValueError, match="freshness"):
        run_prepared_analysis.prepare_cache(bundle, tmp_path)
    bundle["fetched_at"] = datetime.now().astimezone().isoformat()
    bundle["positions_complete"] = False
    with pytest.raises(ValueError, match="pagination"):
        run_prepared_analysis.prepare_cache(bundle, tmp_path)


def test_position_fetch_failure_is_not_an_empty_portfolio():
    agent = PositionMonitorAgent.__new__(PositionMonitorAgent)
    agent.log_info = Mock()
    agent.log_error = Mock()
    agent.kite_client = Mock()
    agent.kite_client.get_positions.side_effect = RuntimeError("positions unavailable")
    with pytest.raises(RuntimeError, match="positions unavailable"):
        agent.fetch_and_analyze_positions({})


def test_active_index_option_positions_fail_closed():
    agent = PositionMonitorAgent.__new__(PositionMonitorAgent)
    agent.log_info = Mock()
    agent.log_error = Mock()
    agent.kite_client = Mock()
    agent.kite_client.get_positions.return_value = [{
        "exchange": "NFO", "tradingsymbol": "NIFTY26DEC25000CE", "quantity": -65
    }]
    with pytest.raises(RuntimeError, match="active NIFTY/BANKNIFTY option positions"):
        agent.fetch_and_analyze_positions({})


def test_incomplete_position_row_does_not_become_empty_portfolio():
    agent = PositionMonitorAgent.__new__(PositionMonitorAgent)
    agent.log_info = Mock()
    agent.log_error = Mock()
    agent.kite_client = Mock()
    agent.kite_client.get_positions.return_value = [{"tradingsymbol": "NIFTY26DEC25000CE"}]
    with pytest.raises(RuntimeError, match="incomplete position rows"):
        agent.fetch_and_analyze_positions({})


def test_no_liquid_options_returns_two_empty_results():
    agent = StrategyAdvisorAgent.__new__(StrategyAdvisorAgent)
    agent.log_info = Mock()
    agent.entry_filters = {"min_open_interest": 1000, "min_volume": 500}
    market = Mock(symbol="NIFTY", iv_percentile=30)
    regime = Mock(classification=Mock(value="SIDEWAYS"), confidence=0.9)
    assert agent.generate_entry_signals(market, regime, {100: {"oi": 1, "volume": 1}}) == ([], [])


def test_missing_iv_percentile_does_not_generate_entry_signals():
    agent = StrategyAdvisorAgent.__new__(StrategyAdvisorAgent)
    agent.log_info = Mock()
    market = Mock(symbol="NIFTY", iv_percentile=None)
    regime = Mock(classification=Mock(value="SIDEWAYS"), confidence=0.9)
    with pytest.raises(RuntimeError, match="IV percentile is unavailable"):
        agent.generate_entry_signals(market, regime, {})


def test_missing_option_chain_fails_before_output():
    orchestrator = Orchestrator.__new__(Orchestrator)
    orchestrator.logger = logging.getLogger(__name__)
    orchestrator.market_hours_checker = Mock()
    orchestrator.market_hours_checker.should_run_now.return_value = (True, "open")
    orchestrator._fetch_market_data = Mock(return_value={"NIFTY": Mock()})
    orchestrator._fetch_historical_data = Mock(return_value=[{"close": 1}])
    orchestrator.market_research_agent = Mock()
    orchestrator.market_research_agent.analyze_regime.return_value = Mock(
        classification=Mock(value="SIDEWAYS"), confidence=0.9
    )
    orchestrator.position_monitor_agent = Mock()
    orchestrator.position_monitor_agent.fetch_and_analyze_positions.return_value = []
    orchestrator._fetch_options_chain = Mock(return_value=({}, {}, None, None))
    orchestrator._save_comprehensive_output = Mock()
    result = orchestrator.run()
    assert result["status"] == "failed"
    orchestrator._save_comprehensive_output.assert_not_called()


def test_daily_summary_result_is_accepted():
    orchestrator = Orchestrator.__new__(Orchestrator)
    orchestrator.logger = logging.getLogger(__name__)
    orchestrator.market_hours_checker = Mock()
    orchestrator.market_hours_checker.should_run_now.return_value = (True, "open")
    orchestrator._fetch_market_data = Mock(return_value={"NIFTY": Mock()})
    orchestrator._fetch_historical_data = Mock(return_value=[{"close": 1}])
    orchestrator.market_research_agent = Mock()
    orchestrator.market_research_agent.analyze_regime.return_value = Mock(
        classification=Mock(value="SIDEWAYS"), confidence=0.9
    )
    orchestrator.position_monitor_agent = Mock()
    orchestrator.position_monitor_agent.fetch_and_analyze_positions.return_value = []
    orchestrator._fetch_options_chain = Mock(return_value=({1: {}}, {}, None, None))
    orchestrator.strategy_advisor_agent = Mock()
    orchestrator.strategy_advisor_agent.generate_entry_signals.return_value = ([], [])
    orchestrator._save_comprehensive_output = Mock()
    orchestrator.config = Mock()
    orchestrator.config.get_system_config.return_value.agents = {
        "alert_engine": {"email": {"daily_summary": {"enabled": True}}}
    }
    orchestrator.alert_engine_agent = Mock()
    orchestrator.alert_engine_agent.send_daily_summary.return_value = {
        "email_sent": True, "alerts_count": 0
    }
    result = orchestrator.run()
    assert result["status"] == "success"
    assert result["alerts_sent"] == 0
    orchestrator.alert_engine_agent.send_daily_summary.assert_called_once()


def test_main_returns_advisor_exit_code(monkeypatch):
    monkeypatch.setattr(main, "run_advisor", lambda: 1)
    monkeypatch.setattr("sys.argv", ["main.py"])
    assert main.main() == 1


def test_prepared_run_uses_separate_cache_and_output(tmp_path, monkeypatch):
    bundle_file = tmp_path / "bundle.json"
    bundle_file.write_text(json.dumps(bundle_with_quotes()))
    output_dir = tmp_path / "output"
    monkeypatch.setattr("sys.argv", [
        "run_prepared_analysis.py", "--input", str(bundle_file),
        "--output-dir", str(output_dir),
    ])
    invoked = []

    def run(command, cwd, env, check):
        cache = json.loads((Path(env["KITE_MCP_CACHE_DIR"]) / "quotes.json").read_text())
        assert cache["quotes"]
        assert env["ADVISOR_OUTPUT_DIR"] == str(output_dir)
        invoked.append(command)
        return Mock(returncode=0)

    monkeypatch.setattr(run_prepared_analysis.subprocess, "run", run)
    assert run_prepared_analysis.main() == 0
    assert invoked
    assert output_dir.is_dir()
