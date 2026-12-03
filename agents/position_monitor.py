"""Position Monitor Agent - Deterministic position analysis."""

from datetime import date
from typing import List, Dict, Any, Tuple
import logging

from agents.base_agent import BaseAgent
from models.position import CalendarSpreadPosition, PositionLeg, OptionType, LegType
from models.market_data import MarketDataSnapshot
from utils.kite_mcp_client import get_kite_mcp_client
from utils.greeks_calculator import get_greeks_calculator
from utils.config_loader import get_config


class PositionMonitorAgent(BaseAgent):
    """Monitor positions and detect adjustment triggers."""

    def __init__(self):
        """Initialize Position Monitor Agent."""
        super().__init__("PositionMonitorAgent")

        self.kite_client = get_kite_mcp_client()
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
        import re
        from datetime import datetime

        calendar_spreads = []

        # Group positions by (underlying, strike, option_type)
        from collections import defaultdict
        grouped = defaultdict(list)

        for pos in raw_positions:
            symbol = pos.get("tradingsymbol", "")

            # Parse NIFTY option symbols: NIFTY26DEC25600CE or NIFTY27JAN25600CE
            # Format: NIFTY + YY + (DEC/JAN/etc or D/N for weekly) + strike + CE/PE
            match = re.match(r'(NIFTY|BANKNIFTY)(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC|[DNFJMSAON])(\d{2})?(\d+)(CE|PE)', symbol)

            if not match:
                continue

            underlying = match.group(1)
            yy = match.group(2)
            month_code = match.group(3)
            day = match.group(4)  # For weekly
            strike = int(match.group(5))
            option_type = match.group(6)

            # Parse expiry date
            month_map = {
                'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
                'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
            }

            if month_code in month_map:
                # Monthly expiry format
                month = month_map[month_code]
                year = 2000 + int(yy)
                # Assume last Thursday of month (simplified - would need actual expiry lookup)
                from calendar import monthrange
                last_day = monthrange(year, month)[1]
                expiry_date = datetime(year, month, last_day).date()
            else:
                # Weekly format - skip for now
                continue

            key = (underlying, strike, option_type)
            grouped[key].append({
                'symbol': symbol,
                'expiry': expiry_date,
                'quantity': pos.get('quantity', 0),
                'avg_price': pos.get('average_price', 0),
                'last_price': pos.get('last_price', 0),
                'pnl': pos.get('pnl', 0)
            })

        # Find calendar spreads (same strike, same option type, different expiries, opposite quantities)
        for key, positions in grouped.items():
            if len(positions) < 2:
                continue

            underlying, strike, option_type = key

            # Sort by expiry
            positions.sort(key=lambda x: x['expiry'])

            # Look for calendar spread pattern: short front + long back
            for i in range(len(positions) - 1):
                front = positions[i]
                back = positions[i + 1]

                # Check if it's a calendar spread: opposite signs, similar absolute quantities
                if front['quantity'] < 0 and back['quantity'] > 0:
                    if abs(front['quantity']) == abs(back['quantity']):
                        # Found a calendar spread!
                        position_id = f"{underlying}_{strike}{option_type}_{front['expiry'].strftime('%Y%m%d')}_{back['expiry'].strftime('%Y%m%d')}"

                        from models.position import PositionLeg

                        front_leg = PositionLeg(
                            option_type=OptionType(option_type),
                            strike=strike,
                            expiry_date=front['expiry'],
                            quantity=abs(front['quantity']),
                            entry_price=front['avg_price'],
                            current_price=front['last_price'],
                            greeks={},  # Will be updated later
                            leg_type=LegType.FRONT
                        )

                        back_leg = PositionLeg(
                            option_type=OptionType(option_type),
                            strike=strike,
                            expiry_date=back['expiry'],
                            quantity=abs(back['quantity']),
                            entry_price=back['avg_price'],
                            current_price=back['last_price'],
                            greeks={},  # Will be updated later
                            leg_type=LegType.BACK
                        )

                        # Calculate net P&L
                        net_pnl = front['pnl'] + back['pnl']
                        entry_cost = back['avg_price'] - front['avg_price']  # Debit spread
                        current_value = back['last_price'] - front['last_price']
                        pnl_pct = (net_pnl / (entry_cost * abs(front['quantity']))) * 100 if entry_cost > 0 else 0

                        # Get spot price
                        spot_price = market_data.get(underlying, MarketDataSnapshot(
                            symbol=underlying, spot_price=25670.0, iv_percentile=35.0,
                            volume=0, open_interest=0, timestamp=datetime.now()
                        )).spot_price

                        # Note: Entry date/spot metadata approximation
                        # Kite positions API doesn't provide original entry date/spot
                        # Using current date as proxy - may cause P&L % calculation issues
                        # TODO: Store entry metadata in separate tracking file when user enters position
                        # For now, use entry prices to estimate entry date (approximate)

                        spread_position = CalendarSpreadPosition(
                            position_id=position_id,
                            symbol=underlying,
                            front_leg=front_leg,
                            back_leg=back_leg,
                            entry_date=datetime.now().date(),  # Approximation - actual entry date unknown
                            entry_spot=spot_price  # Approximation - should be spot at entry time
                        )

                        # Set current spot (total_pnl and pnl_percentage are calculated properties)
                        spread_position.current_spot = spot_price

                        calendar_spreads.append(spread_position)
                        self.log_info(f"Identified calendar spread: {position_id}, P&L: ₹{net_pnl:.2f} ({pnl_pct:.2f}%)")

        return calendar_spreads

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

        # Calculate days to expiry for each leg
        from datetime import date
        today = date.today()
        front_days = (position.front_leg.expiry_date - today).days
        back_days = (position.back_leg.expiry_date - today).days

        # Update front leg Greeks
        position.front_leg.greeks = self.greeks_calculator.calculate_all(
            spot_price=spot,
            strike=position.front_leg.strike,
            days_to_expiry=front_days,
            volatility=0.20,  # TODO: Get actual IV
            option_type=position.front_leg.option_type.value
        )

        # Update back leg Greeks
        position.back_leg.greeks = self.greeks_calculator.calculate_all(
            spot_price=spot,
            strike=position.back_leg.strike,
            days_to_expiry=back_days,
            volatility=0.20,  # TODO: Get actual IV
            option_type=position.back_leg.option_type.value
        )

        self.log_debug(
            f"Updated Greeks for {position.position_id}",
            net_delta=position.net_greeks['delta'],
            net_theta=position.net_greeks['theta']
        )
