"""Orchestrator - Coordinates all agents for complete workflow."""

import logging
import math
import os
from datetime import datetime, timedelta, date
from typing import Dict, List, Any, Optional

from agents.market_research import MarketResearchAgent
from agents.strategy_advisor import StrategyAdvisorAgent
from agents.position_monitor import PositionMonitorAgent
from agents.alert_engine import AlertEngineAgent
from utils.market_hours import get_market_hours_checker
from utils.kite_mcp_client import get_kite_mcp_client, require_fresh_timestamp
from utils.greeks_calculator import estimate_iv_from_price
from utils.config_loader import get_config
from models.market_data import MarketDataSnapshot
import json
from pathlib import Path


class Orchestrator:
    """Coordinate agents for end-to-end workflow."""

    def __init__(self):
        """Initialize orchestrator."""
        self.logger = logging.getLogger(__name__)

        # Initialize config
        self.config = get_config()

        # Initialize agents
        self.market_research_agent = MarketResearchAgent()
        self.strategy_advisor_agent = StrategyAdvisorAgent()
        self.position_monitor_agent = PositionMonitorAgent()
        self.alert_engine_agent = AlertEngineAgent()

        # Initialize utilities
        self.market_hours_checker = get_market_hours_checker()
        self.kite_client = get_kite_mcp_client()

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

        # Check market hours (Constitution Principle V: MUST run only during NSE market hours)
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

            # Validate market data received
            if not market_data:
                raise RuntimeError(
                    "No market data available. Constitution v1.6.0 Section VI requires fresh data. "
                    "Claude Code must fetch live data via mcp__kite__market before running main.py."
                )

            self.logger.info(f"✅ Market data fetched for {len(market_data)} symbols")

            # Step 2: Fetch historical data for regime analysis
            self.logger.info("\n📈 Fetching historical data...")
            historical_data = self._fetch_historical_data(list(market_data.keys())[0])
            if not historical_data:
                raise RuntimeError("No fresh historical market data available")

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

            # Use PositionMonitorAgent to identify and analyze calendar spreads
            calendar_positions = self.position_monitor_agent.fetch_and_analyze_positions(market_data)
            self.logger.info(f"✅ Found {len(calendar_positions)} calendar spread positions")

            # Step 5: Generate recommendations
            if len(calendar_positions) == 0:
                # No positions - generate entry signals
                self.logger.info("\n📭 No active positions found")
                self.logger.info("🎯 Generating entry signals...")

                recommendations = []
                all_strike_evaluations = []
                all_option_quotes = {}  # Store all quotes for email generation

                for symbol, data in market_data.items():
                    # Fetch options chain (returns options_chain, quotes, and expiry dates)
                    options_chain, raw_quotes, front_expiry_date, back_expiry_date = self._fetch_options_chain(symbol)

                    # Store quotes for email generation
                    all_option_quotes.update(raw_quotes)

                    # CONSTITUTIONAL CHECK: Abort if no real market data
                    if not options_chain:
                        raise RuntimeError(f"Cannot generate recommendations without complete real market data for {symbol}")

                    # Generate entry signals (returns recommendations + evaluations)
                    symbol_recs, strike_evals = self.strategy_advisor_agent.generate_entry_signals(
                        data,
                        regime,
                        options_chain,
                        front_expiry_date,
                        back_expiry_date
                    )
                    recommendations.extend(symbol_recs)
                    all_strike_evaluations.extend(strike_evals)

                self.logger.info(f"✅ {len(recommendations)} entry recommendations generated")
            else:
                # Has positions - check for adjustment triggers
                self.logger.info("\n⚠️  Position monitoring not yet implemented (Phase 4)")
                recommendations = []
                all_strike_evaluations = []
                all_option_quotes = {}

            # Step 6: Save comprehensive recommendations
            self._save_comprehensive_output(recommendations, market_data, regime, start_time)

            # Step 7: Send emails (always send daily summary if configured)
            daily_summary_config = self.config.get_system_config().agents.get(
                "alert_engine", {}
            ).get("email", {}).get("daily_summary", {})
            daily_summary_enabled = daily_summary_config.get("enabled", False)

            if daily_summary_enabled:
                # Always send daily summary email
                self.logger.info("\n📧 Sending daily summary email...")
                alert_result = self.alert_engine_agent.send_daily_summary(
                    positions=calendar_positions,
                    market_data=market_data,
                    regime=regime,
                    recommendations=recommendations,
                    strike_evaluations=all_strike_evaluations,
                    option_quotes=all_option_quotes
                )
                if not alert_result.get("email_sent"):
                    raise RuntimeError(f"Daily summary email failed: {alert_result.get('error', 'unknown error')}")
                self.logger.info(
                    f"✅ Email sent: {alert_result.get('email_sent', False)}, "
                    f"Alerts included: {alert_result.get('alerts_count', 0)}"
                )
            elif recommendations:
                # Legacy behavior: only send when triggers met
                self.logger.info(f"\n📧 Sending {len(recommendations)} alerts...")
                alert_result = self.alert_engine_agent.process_and_send_alerts(
                    recommendations,
                    all_strike_evaluations,
                    all_option_quotes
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
                "alerts_sent": alert_result.get('alerts_sent', alert_result.get('alerts_count', 0))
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
        # Read symbols from trading rules config
        trading_rules = self.config.get_trading_rules()
        symbols = trading_rules.symbols.get('primary', ["NIFTY"])
        market_data = {}

        for symbol in symbols:
            try:
                snapshot = self.kite_client.get_market_snapshot(symbol)
                require_fresh_timestamp(snapshot.get("timestamp"), f"{symbol} spot")
                spot = snapshot["last_price"]
                if isinstance(spot, bool) or not isinstance(spot, (int, float)) or not math.isfinite(spot) or spot <= 0:
                    raise ValueError(f"Invalid live spot price for {symbol}")

                # Note: IV percentile calculation requires historical IV data (not yet implemented)
                # Using None to indicate unavailable - strategy advisor must handle gracefully
                # Constitution Section VI: No fallback values permitted
                market_data[symbol] = MarketDataSnapshot(
                    symbol=symbol,
                    spot_price=spot,
                    iv_percentile=None,  # Will be calculated when historical IV tracking implemented
                    volume=snapshot.get("volume", 0),
                    open_interest=snapshot.get("oi", 0),
                    timestamp=datetime.now()
                )
            except Exception as e:
                raise RuntimeError(f"Failed to fetch fresh {symbol} data: {e}") from e

        return market_data

    def _fetch_historical_data(self, symbol: str) -> List[Dict[str, Any]]:
        """Fetch historical OHLC data from Kite MCP cache."""
        try:
            # Map symbol to instrument
            instrument = "NSE:NIFTY 50" if symbol == "NIFTY" else "NSE:NIFTY BANK"

            # Fetch from MCP client cache
            from datetime import datetime, timedelta
            to_date = datetime.now()
            from_date = to_date - timedelta(days=30)

            historical = self.kite_client.get_historical_data(
                instrument,
                from_date,
                to_date,
                interval="day"
            )

            if historical:
                return [
                    {
                        "date": candle["date"][:10] if isinstance(candle["date"], str) else candle["date"].strftime("%Y-%m-%d"),
                        "close": candle["close"],
                        "high": candle["high"],
                        "low": candle["low"]
                    }
                    for candle in historical[-20:]  # Last 20 days
                ]

        except Exception as e:
            self.logger.error(f"Failed to fetch historical data from cache: {e}")

        # No fallback data - return empty list to force abort if real data unavailable
        self.logger.error(f"❌ NO HISTORICAL DATA AVAILABLE - Cannot analyze regime without real data")
        return []

    def _identify_calendar_spreads(
        self,
        positions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify calendar spread positions from raw positions."""
        # TODO: Implement calendar spread identification logic
        # For now, return empty (no positions)
        return []

    def _fetch_options_chain(self, symbol: str) -> Dict[float, Dict[str, Any]]:
        """Fetch options chain for symbol with REAL data from Kite MCP."""
        from datetime import date, timedelta

        # Get current spot price - MUST be real, no fallbacks
        market_data = self.kite_client.get_market_snapshot(symbol)
        spot = market_data.get('last_price', 0)
        require_fresh_timestamp(market_data.get("timestamp"), f"{symbol} spot")

        # CONSTITUTIONAL CHECK: Abort if no real spot price
        if spot == 0 or spot is None:
            self.logger.error(f"❌ NO REAL SPOT PRICE AVAILABLE for {symbol}")
            self.logger.error(f"❌ CONSTITUTIONAL REQUIREMENT: Real spot price is MANDATORY")
            self.logger.error(f"❌ Cannot determine ATM strikes without actual market price")
            return {}, {}, None, None

        self.logger.info(f"✅ Real spot price for {symbol}: ₹{spot:.2f}")

        # Fetch available expiries from Kite MCP option chain
        today = date.today()
        self.logger.info(f"📅 Fetching available expiries from Kite MCP for {symbol}...")

        available_expiries = self._get_available_expiries(symbol)

        if not available_expiries:
            self.logger.error(f"❌ No expiries available from Kite MCP for {symbol}")
            return {}, {}, None, None

        self.logger.info(f"✅ Found {len(available_expiries)} available expiries from Kite")

        # Filter for monthly expiries only (last Thursday of month)
        monthly_expiries = self._filter_monthly_expiries(available_expiries)

        if not monthly_expiries:
            self.logger.error(f"❌ No monthly expiries found for {symbol}")
            return {}, {}, None, None

        self.logger.info(f"✅ Identified {len(monthly_expiries)} monthly expiries")

        # Select front and back leg expiries from monthly options
        front_expiry_date = self._select_front_leg_expiry(monthly_expiries, today)
        back_expiry_date = self._select_back_leg_expiry(monthly_expiries, today)

        if not front_expiry_date or not back_expiry_date:
            self.logger.error(f"❌ Could not find suitable monthly expiries in required ranges")
            return {}, {}, None, None

        self.logger.info(f"📅 Front expiry: {front_expiry_date} ({(front_expiry_date - today).days} days, MONTHLY)")
        self.logger.info(f"📅 Back expiry: {back_expiry_date} ({(back_expiry_date - today).days} days, MONTHLY)")
        self.logger.info(f"Fetching option chain for {symbol}, front={front_expiry_date}, back={back_expiry_date}")

        # Read strike range from config
        trading_rules = self.config.get_trading_rules()
        option_chain_config = trading_rules.model_dump().get("option_chain_analysis", {})
        strike_range = option_chain_config.get("strike_range_points", 500)
        strike_step = option_chain_config.get("strike_step", 100)

        # Generate list of strikes to fetch around ATM
        offsets = list(range(-strike_range, strike_range + 1, strike_step))
        strikes_to_fetch = []
        for offset in offsets:
            strike = round((spot + offset) / 100) * 100  # Round to nearest 100 (NIFTY strikes are at 100-point intervals)
            strikes_to_fetch.append(strike)

        # Back expiry already set above - no need to recalculate
        # (Keeping this comment for reference: monthly expiry is last Thursday of month)

        # Build instrument list for quote fetch (CE options for BOTH legs)
        # Weekly format: NFO:NIFTY26D2226150CE (exchange:symbol+YYMDD+strike+type)
        # Monthly format: NFO:NIFTY27JAN26000CE (exchange:symbol+YYMONTH+strike+type)
        month_map_weekly = {12: 'D', 1: 'N', 2: 'F'}
        month_map_monthly = {1: 'JAN', 2: 'FEB', 3: 'MAR', 4: 'APR', 5: 'MAY', 6: 'JUN',
                            7: 'JUL', 8: 'AUG', 9: 'SEP', 10: 'OCT', 11: 'NOV', 12: 'DEC'}

        instruments = []

        # Front leg instruments (monthly format)
        month_name_front = month_map_monthly[front_expiry_date.month]
        exp_formatted_front = f"{front_expiry_date.strftime('%y')}{month_name_front}"
        for strike in strikes_to_fetch:
            inst_symbol = f"NFO:{symbol}{exp_formatted_front}{int(strike)}CE"
            instruments.append(inst_symbol)

        # Back leg instruments (monthly format)
        month_name_back = month_map_monthly[back_expiry_date.month]
        exp_formatted_back = f"{back_expiry_date.strftime('%y')}{month_name_back}"
        for strike in strikes_to_fetch:
            inst_symbol = f"NFO:{symbol}{exp_formatted_back}{int(strike)}CE"
            instruments.append(inst_symbol)

        self.logger.info(f"Fetching quotes for {len(instruments)} option instruments (front + back legs)")

        # Fetch quotes via Kite MCP
        # Note: This will read from cache or return empty if not populated
        quotes = self.kite_client.get_quote(instruments)

        # DEBUG: Log what we got
        self.logger.info(f"DEBUG: Got {len(quotes)} quotes from cache")
        if quotes:
            sample_inst = list(quotes.keys())[0] if quotes else None
            if sample_inst:
                self.logger.info(f"DEBUG: Sample quote {sample_inst}: {quotes[sample_inst]}")

        # Derive IV from fresh traded prices for both legs; never substitute a default.
        rate = self.config.get_system_config().agents.get("position_monitor", {}).get(
            "greeks_risk_free_rate", 0.07
        )
        num_strikes = len(strikes_to_fetch)
        for index, instrument in enumerate(instruments):
            quote = quotes.get(instrument, {})
            require_fresh_timestamp(quote.get("timestamp"), instrument)
            require_fresh_timestamp(quote.get("last_trade_time"), f"{instrument} last trade")
            for field in ("oi", "volume", "last_price"):
                value = quote.get(field)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                    raise RuntimeError(f"Missing or invalid {field} in live option quote for {instrument}")
            expiry = front_expiry_date if index < num_strikes else back_expiry_date
            strike = strikes_to_fetch[index % num_strikes]
            try:
                quote["iv"] = estimate_iv_from_price(
                    quote["last_price"], spot, strike, (expiry - today).days,
                    option_type="CE", risk_free_rate=rate
                )
            except ValueError as exc:
                raise RuntimeError(f"Cannot calculate IV for {instrument}: {exc}") from exc
            quote["iv_source"] = "black_scholes_live_ltp"

        # Build options chain from quotes (using front leg quotes only for chain analysis)
        options_chain = {}
        for i, strike in enumerate(strikes_to_fetch):
            # Front leg instruments are first half of instruments list
            inst_symbol_front = instruments[i]
            quote = quotes.get(inst_symbol_front, {})

            # Extract OI, Volume, IV, LTP from quote
            # If quote is empty/not found, fall back to reasonable defaults
            has_real_data = bool(quote and quote.get("oi"))

            if has_real_data:
                options_chain[float(strike)] = {
                    "oi": quote.get("oi", 0),
                    "volume": quote.get("volume", 0),
                    "iv": quote["iv"],
                    "ltp": quote.get("last_price", 0)
                }
            else:
                # NO FALLBACK - Missing strike means incomplete data
                self.logger.warning(f"Missing quote for strike {strike}, instrument: {inst_symbol_front}")
                options_chain[float(strike)] = None  # Mark as missing

        # Count real data - REQUIRE ALL strikes to have real data
        real_data_count = sum(1 for data in options_chain.values() if data is not None and data.get("oi"))
        missing_count = sum(1 for data in options_chain.values() if data is None)

        if missing_count > 0:
            self.logger.error(f"❌ INCOMPLETE DATA: {missing_count}/{len(options_chain)} strikes missing quotes")
            self.logger.error(f"❌ CONSTITUTIONAL REQUIREMENT: Real OI, Volume, IV data is MANDATORY for ALL strikes")
            self.logger.error(f"❌ To get real data: Run during market hours when MCP cache is populated")
            return {}, {}, None, None

        if real_data_count == 0:
            self.logger.error(f"❌ NO REAL MARKET DATA AVAILABLE - Cannot generate recommendations with fake data")
            self.logger.error(f"❌ CONSTITUTIONAL REQUIREMENT: Real OI, Volume, IV data is MANDATORY for recommendations")
            self.logger.error(f"❌ To get real data: Run during market hours when MCP cache is populated")
            return {}, {}, None, None
        else:
            self.logger.info(f"✅ Using real market data for {real_data_count}/{len(options_chain)} strikes")

        return options_chain, quotes, front_expiry_date, back_expiry_date

    def _save_comprehensive_output(
        self,
        recommendations: List[Any],
        market_data: Dict[str, MarketDataSnapshot],
        regime: Any,
        analysis_time: datetime
    ):
        """Save comprehensive recommendations to files."""
        from pathlib import Path

        self.logger.info("\n💾 Saving comprehensive recommendations...")

        data_dir = Path(os.environ.get("ADVISOR_OUTPUT_DIR", "data"))
        data_dir.mkdir(parents=True, exist_ok=True)

        # Prepare JSON data
        output_data = {
            "analysis_time": analysis_time.isoformat(),
            "iv_method": "Black-Scholes, derived from live last traded prices; zero dividend yield",
            "market_regime": {
                "classification": regime.classification.value,
                "confidence": regime.confidence,
                "indicators": regime.indicators,
                "rationale": regime.llm_rationale
            },
            "market_data": {
                symbol: {
                    "spot_price": data.spot_price,
                    "iv_percentile": data.iv_percentile,
                    "volume": data.volume
                }
                for symbol, data in market_data.items()
            },
            "recommendations": []
        }

        # Format each recommendation
        for rec in recommendations:
            rec_data = {
                "symbol": rec.symbol,
                "priority": rec.priority.value,
                "rec_type": rec.rec_type.value,
                "action": rec.action,
                "rationale": rec.rationale
            }

            # Add suggested entry if present
            if rec.suggested_entry:
                rec_data["suggested_entry"] = {
                    "strike": rec.suggested_entry.strike,
                    "option_type": rec.suggested_entry.option_type.value,
                    "front_expiry": rec.suggested_entry.front_expiry.isoformat(),
                    "back_expiry": rec.suggested_entry.back_expiry.isoformat(),
                    "position_size_lots": rec.suggested_entry.position_size_lots,
                    "expected_risk_reward": rec.suggested_entry.expected_risk_reward
                }

            # Add scoring if present (from strategy advisor)
            if hasattr(rec, 'scoring'):
                rec_data["scoring"] = rec.scoring

            output_data["recommendations"].append(rec_data)

        # Save JSON
        json_file = data_dir / "calendar_spread_recommendations.json"
        with open(json_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        self.logger.info(f"   ✅ Saved to {json_file}")

        # Generate and save advisory email
        advisory_text = self._format_advisory_email(
            recommendations, market_data, regime, analysis_time
        )

        txt_file = data_dir / "advisory_email.txt"
        with open(txt_file, 'w') as f:
            f.write(advisory_text)
        self.logger.info(f"   ✅ Saved to {txt_file}")

    def _format_advisory_email(
        self,
        recommendations: List[Any],
        market_data: Dict[str, MarketDataSnapshot],
        regime: Any,
        analysis_time: datetime
    ) -> str:
        """Format comprehensive advisory email."""
        lines = []

        lines.append("=" * 80)
        lines.append("CALENDAR SPREAD ADVISORY - COMPREHENSIVE ANALYSIS")
        lines.append("=" * 80)
        lines.append("")
        lines.append(f"📅 Analysis Time: {analysis_time.strftime('%Y-%m-%d %H:%M:%S IST')}")
        lines.append(f"📊 Market Regime: {regime.classification.value.upper()} (Confidence: {regime.confidence:.0%})")
        lines.append("IV: Black-Scholes calculated from live last traded prices (zero dividend yield).")
        lines.append("")

        # Market overview
        lines.append("MARKET OVERVIEW")
        lines.append("-" * 80)
        for symbol, data in market_data.items():
            iv_text = f"{data.iv_percentile:.0f}" if data.iv_percentile is not None else "N/A"
            lines.append(f"{symbol}: ₹{data.spot_price:,.2f} | IV Percentile: {iv_text} | Volume: {data.volume:,}")
        lines.append("")

        # Regime rationale
        lines.append("MARKET REGIME ANALYSIS")
        lines.append("-" * 80)
        lines.append(regime.llm_rationale)
        lines.append("")

        if not recommendations:
            lines.append("No recommendations generated at this time.")
            lines.append("")
        else:
            lines.append(f"TOP {len(recommendations)} CALENDAR SPREAD OPPORTUNITIES")
            lines.append("=" * 80)
            lines.append("")

            for i, rec in enumerate(recommendations, 1):
                entry = rec.suggested_entry

                lines.append(f"#{i} - {rec.symbol} {entry.strike} {entry.option_type.value}")
                lines.append("-" * 80)
                lines.append("")

                lines.append("📋 STRUCTURE:")
                lines.append(f"   SELL  {entry.front_expiry} {entry.strike} {entry.option_type.value} ")
                lines.append(f"   BUY   {entry.back_expiry} {entry.strike} {entry.option_type.value} ")
                lines.append("")

                lines.append("📊 METRICS:")
                lines.append(f"   Position Size:  {entry.position_size_lots} lot(s)")
                lines.append(f"   Risk/Reward:    {entry.expected_risk_reward:.2f}:1")
                lines.append("")

                # Scoring breakdown (if available)
                if hasattr(rec, 'scoring') and rec.scoring:
                    lines.append("🎯 SCORING BREAKDOWN:")
                    for category, score in rec.scoring.items():
                        if isinstance(score, dict) and 'score' in score:
                            lines.append(f"   {category.replace('_', ' ').title()}: {score['score']:.1f}/100")
                    lines.append("")

                lines.append("💡 ANALYSIS:")
                lines.append(f"   {rec.rationale}")
                lines.append("")

                lines.append("✅ ENTRY CONDITIONS:")
                lines.append(f"   • {rec.symbol} trading near ₹{entry.strike:,.0f}")
                lines.append("   • Sideways to range-bound market expected")
                lines.append("   • Good liquidity in both legs")
                lines.append("   • IV not elevated")
                lines.append("")

                lines.append("⚠️  RISK MANAGEMENT:")
                lines.append("   • Max loss limited to net debit paid")
                lines.append(f"   • Exit if spot moves >5% from strike (₹{entry.strike*0.05:,.0f})")
                lines.append("   • Monitor position daily near front expiry")
                lines.append("   • Consider rolling if adjustment needed")
                lines.append("")
                lines.append("")

        lines.append("=" * 80)
        lines.append("DISCLAIMER")
        lines.append("=" * 80)
        lines.append("This is an advisory analysis only. Not a recommendation to trade.")
        lines.append("Conduct your own due diligence before entering any position.")
        lines.append("Options trading carries significant risk of loss.")
        lines.append("=" * 80)

        return "\n".join(lines)

    def _get_available_expiries(self, symbol: str) -> List[date]:
        """
        Get all available expiries from Kite MCP option chain.

        Args:
            symbol: Underlying symbol (e.g., "NIFTY")

        Returns:
            List of expiry dates
        """
        try:
            # Call Kite MCP to get option chain without specifying expiry
            option_chain = self.kite_client.get_option_chain(symbol)

            if not option_chain or 'expiries' not in option_chain:
                self.logger.warning(f"No expiries found in option chain for {symbol}")
                return []

            # Parse expiry strings to date objects
            expiries = []
            for expiry_str in option_chain['expiries']:
                try:
                    expiry_date = date.fromisoformat(expiry_str)
                    expiries.append(expiry_date)
                except ValueError as e:
                    self.logger.warning(f"Could not parse expiry date: {expiry_str}, error: {e}")
                    continue

            return sorted(expiries)

        except Exception as e:
            self.logger.error(f"Failed to fetch expiries from Kite MCP: {e}")
            return []

    def _filter_monthly_expiries(self, expiries: List[date]) -> List[date]:
        """
        Filter expiries to only monthly expiries.

        Simple rule: The LAST expiry of each month is the monthly expiry.
        This works because NSE's monthly expiries are the last Thursday of the month
        (or adjusted for holidays), so the last expiry date in each month is monthly.

        Args:
            expiries: List of all expiry dates (sorted)

        Returns:
            List of monthly expiry dates
        """
        if not expiries:
            return []

        monthly_expiries = []

        # Group by year-month and pick last expiry of each month
        from collections import defaultdict
        by_month = defaultdict(list)

        for exp in expiries:
            month_key = (exp.year, exp.month)
            by_month[month_key].append(exp)

        # Last expiry of each month is the monthly expiry
        for month_key in sorted(by_month.keys()):
            last_expiry = max(by_month[month_key])
            monthly_expiries.append(last_expiry)
            self.logger.debug(f"  Monthly expiry: {last_expiry} (last of {month_key[0]}-{month_key[1]:02d})")

        return sorted(monthly_expiries)

    def _select_front_leg_expiry(self, monthly_expiries: List[date], today: date) -> Optional[date]:
        """
        Select front leg expiry from monthly expiries in 15-30 day range.

        Args:
            monthly_expiries: List of monthly expiry dates
            today: Current date

        Returns:
            Selected front leg expiry or None
        """
        for expiry_date in monthly_expiries:
            days_to_expiry = (expiry_date - today).days
            if 15 <= days_to_expiry <= 30:
                self.logger.info(f"  Front leg candidate: {expiry_date} ({days_to_expiry} days)")
                return expiry_date

        return None

    def _select_back_leg_expiry(self, monthly_expiries: List[date], today: date) -> Optional[date]:
        """
        Select back leg expiry from monthly expiries in 31-65 day range.

        Args:
            monthly_expiries: List of monthly expiry dates
            today: Current date

        Returns:
            Selected back leg expiry or None
        """
        for expiry_date in monthly_expiries:
            days_to_expiry = (expiry_date - today).days
            if 31 <= days_to_expiry <= 65:
                self.logger.info(f"  Back leg candidate: {expiry_date} ({days_to_expiry} days)")
                return expiry_date

        return None
