"""Orchestrator - Coordinates all agents for complete workflow."""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

from agents.market_research import MarketResearchAgent
from agents.strategy_advisor import StrategyAdvisorAgent
from agents.position_monitor import PositionMonitorAgent
from agents.alert_engine import AlertEngineAgent
from utils.market_hours import get_market_hours_checker
from utils.kite_client import get_kite_client
from models.market_data import MarketDataSnapshot


class Orchestrator:
    """Coordinate agents for end-to-end workflow."""

    def __init__(self):
        """Initialize orchestrator."""
        self.logger = logging.getLogger(__name__)

        # Initialize agents
        self.market_research_agent = MarketResearchAgent()
        self.strategy_advisor_agent = StrategyAdvisorAgent()
        self.position_monitor_agent = PositionMonitorAgent()
        self.alert_engine_agent = AlertEngineAgent()

        # Initialize utilities
        self.market_hours_checker = get_market_hours_checker()
        self.kite_client = get_kite_client()

    def run(self) -> Dict[str, Any]:
        """
        Execute complete advisor workflow.

        Returns:
            Execution summary
        """
        start_time = datetime.now()
        self.logger.info("=" * 80)
        self.logger.info("🚀 Starting Calendar Spread Advisor System...")
        self.logger.info("=" * 80)

        # Check market hours
        should_run, reason = self.market_hours_checker.should_run_now()
        if not should_run:
            self.logger.info(f"⏸️  {reason}")
            return {
                "status": "skipped",
                "reason": reason,
                "timestamp": start_time.isoformat()
            }

        self.logger.info(f"✅ {reason}")

        try:
            # Step 1: Fetch market data
            self.logger.info("\n📊 Fetching market data...")
            market_data = self._fetch_market_data()
            self.logger.info(f"✅ Market data fetched for {len(market_data)} symbols")

            # Step 2: Fetch historical data for regime analysis
            self.logger.info("\n📈 Fetching historical data...")
            historical_data = self._fetch_historical_data(list(market_data.keys())[0])

            # Step 3: Analyze market regime
            self.logger.info("\n🔍 Analyzing market regime...")
            primary_symbol = list(market_data.keys())[0]
            regime = self.market_research_agent.analyze_regime(
                market_data[primary_symbol],
                historical_data
            )
            self.logger.info(
                f"✅ Market regime identified: {regime.classification.value} "
                f"(confidence: {regime.confidence:.2f})"
            )

            # Step 4: Check for active positions
            self.logger.info("\n📈 Fetching current positions...")
            positions = self.kite_client.get_positions()

            # Filter for calendar spreads
            calendar_positions = self._identify_calendar_spreads(positions)
            self.logger.info(f"✅ Found {len(calendar_positions)} calendar spread positions")

            # Step 5: Generate recommendations
            if len(calendar_positions) == 0:
                # No positions - generate entry signals
                self.logger.info("\n📭 No active positions found")
                self.logger.info("🎯 Generating entry signals...")

                recommendations = []
                for symbol, data in market_data.items():
                    # Fetch options chain
                    options_chain = self._fetch_options_chain(symbol)

                    # Generate entry signals
                    symbol_recs = self.strategy_advisor_agent.generate_entry_signals(
                        data,
                        regime,
                        options_chain
                    )
                    recommendations.extend(symbol_recs)

                self.logger.info(f"✅ {len(recommendations)} entry recommendations generated")
            else:
                # Has positions - check for adjustment triggers
                self.logger.info("\n⚠️  Position monitoring not yet implemented (Phase 4)")
                recommendations = []

            # Step 6: Send alerts
            if recommendations:
                self.logger.info(f"\n📧 Sending {len(recommendations)} alerts...")
                alert_result = self.alert_engine_agent.process_and_send_alerts(
                    recommendations
                )
                self.logger.info(
                    f"✅ Alerts sent: {alert_result['alerts_sent']}, "
                    f"Failed: {alert_result['send_failures']}"
                )
            else:
                self.logger.info("\n📧 No alerts to send")
                alert_result = {"alerts_sent": 0}

            # Complete
            elapsed = (datetime.now() - start_time).total_seconds()
            self.logger.info("\n" + "=" * 80)
            self.logger.info(f"✅ System execution completed in {elapsed:.0f} seconds")
            self.logger.info("=" * 80)

            return {
                "status": "success",
                "timestamp": start_time.isoformat(),
                "elapsed_seconds": elapsed,
                "regime": regime.classification.value,
                "recommendations_generated": len(recommendations),
                "alerts_sent": alert_result['alerts_sent']
            }

        except Exception as e:
            self.logger.error(f"❌ System execution failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "timestamp": start_time.isoformat(),
                "error": str(e)
            }

    def _fetch_market_data(self) -> Dict[str, MarketDataSnapshot]:
        """Fetch current market data for configured symbols."""
        # TODO: Implement actual Kite API calls
        # For now, return mock data for primary symbols
        symbols = ["NIFTY", "BANKNIFTY"]
        market_data = {}

        for symbol in symbols:
            try:
                snapshot = self.kite_client.get_market_snapshot(symbol)

                market_data[symbol] = MarketDataSnapshot(
                    symbol=symbol,
                    spot_price=snapshot.get("last_price", 22000.0),
                    iv_percentile=35.0,  # TODO: Calculate from historical IV
                    volume=snapshot.get("volume", 0),
                    open_interest=snapshot.get("oi", 0),
                    timestamp=datetime.now()
                )
            except Exception as e:
                self.logger.warning(f"Failed to fetch {symbol} data: {e}")

        return market_data

    def _fetch_historical_data(self, symbol: str) -> List[Dict[str, Any]]:
        """Fetch historical OHLC data."""
        # TODO: Implement actual historical data fetch
        # For now, return mock data
        return [
            {"date": "2026-11-20", "close": 21900, "high": 22100, "low": 21850},
            {"date": "2026-11-21", "close": 21950, "high": 22000, "low": 21900},
            {"date": "2026-11-22", "close": 22000, "high": 22050, "low": 21950},
            {"date": "2026-11-25", "close": 21980, "high": 22020, "low": 21950},
            {"date": "2026-11-26", "close": 22000, "high": 22030, "low": 21970},
        ]

    def _identify_calendar_spreads(
        self,
        positions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify calendar spread positions from raw positions."""
        # TODO: Implement calendar spread identification logic
        # For now, return empty (no positions)
        return []

    def _fetch_options_chain(self, symbol: str) -> Dict[float, Dict[str, Any]]:
        """Fetch options chain for symbol."""
        # TODO: Implement actual options chain fetch
        # For now, return mock options chain
        return {
            21500.0: {"oi": 5000, "volume": 2000, "iv": 0.18, "ltp": 250},
            22000.0: {"oi": 12000, "volume": 5000, "iv": 0.20, "ltp": 180},
            22500.0: {"oi": 8000, "volume": 3000, "iv": 0.19, "ltp": 120},
        }
