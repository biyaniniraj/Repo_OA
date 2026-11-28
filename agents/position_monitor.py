"""Position Monitor Agent - Deterministic position analysis."""

from datetime import date
from typing import List, Dict, Any, Tuple
import logging

from agents.base_agent import BaseAgent
from models.position import CalendarSpreadPosition, PositionLeg, OptionType, LegType
from models.market_data import MarketDataSnapshot
from utils.kite_client import get_kite_client
from utils.greeks_calculator import get_greeks_calculator
from utils.config_loader import get_config


class PositionMonitorAgent(BaseAgent):
    """Monitor positions and detect adjustment triggers."""

    def __init__(self):
        """Initialize Position Monitor Agent."""
        super().__init__("PositionMonitorAgent")

        self.kite_client = get_kite_client()
        self.greeks_calculator = get_greeks_calculator()

        # Get trigger thresholds from config
        config = get_config()
        trading_rules = config.get_trading_rules()
        self.triggers = trading_rules.adjustment_triggers

    def fetch_and_analyze_positions(
        self,
        market_data: Dict[str, MarketDataSnapshot]
    ) -> List[CalendarSpreadPosition]:
        """
        Fetch current positions and calculate Greeks/P&L.

        Args:
            market_data: Current market data by symbol

        Returns:
            List of calendar spread positions with updated metrics
        """
        self.log_info("Fetching positions from Kite Connect")

        try:
            # Fetch raw positions
            raw_positions = self.kite_client.get_positions()

            # Identify calendar spreads
            calendar_positions = self._identify_calendar_spreads(raw_positions, market_data)

            # Update Greeks and P&L for each position
            for position in calendar_positions:
                self._update_position_metrics(position, market_data)

            self.log_info(
                f"Analyzed {len(calendar_positions)} calendar spread positions"
            )

            return calendar_positions

        except Exception as e:
            self.log_error("Failed to fetch and analyze positions", e)
            return []

    def detect_triggers(
        self,
        position: CalendarSpreadPosition,
        current_spot: float
    ) -> List[str]:
        """
        Detect triggered adjustment conditions.

        Args:
            position: Calendar spread position
            current_spot: Current spot price

        Returns:
            List of triggered condition names
        """
        triggers = []

        # Profit target check
        profit_threshold = self.triggers["profit_target"]["threshold_pct"]
        if position.pnl_percentage >= profit_threshold:
            triggers.append("profit_target")
            self.log_info(
                f"Profit target triggered for {position.position_id}",
                pnl_pct=position.pnl_percentage,
                threshold=profit_threshold
            )

        # Stop loss check
        stop_loss_threshold = self.triggers["stop_loss"]["threshold_pct"]
        if position.pnl_percentage <= stop_loss_threshold:
            triggers.append("stop_loss")
            self.log_info(
                f"Stop loss triggered for {position.position_id}",
                pnl_pct=position.pnl_percentage,
                threshold=stop_loss_threshold
            )

        # Spot movement check
        spot_move_threshold = self.triggers["spot_movement"]["threshold_pct"]
        spot_move_pct = abs((current_spot - position.entry_spot) / position.entry_spot) * 100
        if spot_move_pct > spot_move_threshold:
            triggers.append("spot_movement")
            self.log_info(
                f"Spot movement triggered for {position.position_id}",
                move_pct=spot_move_pct,
                threshold=spot_move_threshold
            )

        # IV spike check (TODO: implement when IV tracking available)
        # For now, skip IV spike detection

        return triggers

    def _identify_calendar_spreads(
        self,
        raw_positions: List[Dict[str, Any]],
        market_data: Dict[str, MarketDataSnapshot]
    ) -> List[CalendarSpreadPosition]:
        """Identify calendar spread positions from raw Kite positions."""
        # TODO: Implement actual calendar spread identification logic
        # For now, return empty list (will be implemented when real Kite data available)

        self.log_debug("Calendar spread identification not yet implemented")
        return []

    def _update_position_metrics(
        self,
        position: CalendarSpreadPosition,
        market_data: Dict[str, MarketDataSnapshot]
    ):
        """Update Greeks and current prices for position."""
        symbol_data = market_data.get(position.symbol)
        if not symbol_data:
            self.log_error(f"No market data for {position.symbol}")
            return

        spot = symbol_data.spot_price

        # Update front leg Greeks
        position.front_leg.greeks = self.greeks_calculator.calculate(
            option_type=position.front_leg.option_type,
            spot=spot,
            strike=position.front_leg.strike,
            expiry_date=position.front_leg.expiry_date,
            iv=0.20  # TODO: Get actual IV
        )

        # Update back leg Greeks
        position.back_leg.greeks = self.greeks_calculator.calculate(
            option_type=position.back_leg.option_type,
            spot=spot,
            strike=position.back_leg.strike,
            expiry_date=position.back_leg.expiry_date,
            iv=0.20  # TODO: Get actual IV
        )

        self.log_debug(
            f"Updated Greeks for {position.position_id}",
            net_delta=position.net_greeks['delta'],
            net_theta=position.net_greeks['theta']
        )
