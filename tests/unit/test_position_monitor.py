"""Unit tests for Position Monitor Agent."""

import pytest
from datetime import date, timedelta
from unittest.mock import Mock, patch
from models.position import PositionLeg, CalendarSpreadPosition, OptionType, LegType


class TestPositionMonitor:
    """Test position monitoring and trigger detection."""

    @pytest.fixture
    def sample_calendar_position(self):
        """Create sample calendar spread position."""
        entry_date = date.today() - timedelta(days=7)

        front_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=8),  # 15 days at entry
            quantity=50,
            entry_price=180.0,
            current_price=120.0,  # Decayed
            greeks={'delta': 0.45, 'theta': -15.0, 'vega': 60.0, 'gamma': 0.0001},
            leg_type=LegType.FRONT
        )

        back_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=38),  # 45 days at entry
            quantity=50,
            entry_price=320.0,
            current_price=360.0,  # Increased
            greeks={'delta': 0.52, 'theta': -8.0, 'vega': 85.0, 'gamma': 0.00008},
            leg_type=LegType.BACK
        )

        return CalendarSpreadPosition(
            position_id="NIFTY-22000CE-CAL",
            symbol="NIFTY",
            front_leg=front_leg,
            back_leg=back_leg,
            entry_date=entry_date,
            entry_spot=22000.0
        )

    def test_position_pnl_calculation(self, sample_calendar_position):
        """Test P&L calculation for calendar spread."""
        position = sample_calendar_position

        # Front leg: sold at 180, now 120 -> profit 60 * 50 = 3000
        assert position.front_leg.pnl == 3000.0

        # Back leg: bought at 320, now 360 -> profit 40 * 50 = 2000
        assert position.back_leg.pnl == 2000.0

        # Total P&L
        assert position.total_pnl == 5000.0

        # P&L percentage
        # Initial investment = |180*50 - 320*50| = 7000
        # P&L% = 5000/7000 * 100 = 71.4%
        assert position.pnl_percentage > 70
        assert position.pnl_percentage < 72

    def test_net_greeks_calculation(self, sample_calendar_position):
        """Test net Greeks calculation."""
        position = sample_calendar_position
        net_greeks = position.net_greeks

        # Net delta = 0.45 + 0.52 = 0.97
        assert abs(net_greeks['delta'] - 0.97) < 0.01

        # Net theta = -15.0 + (-8.0) = -23.0
        assert abs(net_greeks['theta'] - (-23.0)) < 0.1

        # All Greeks should be present
        assert 'delta' in net_greeks
        assert 'theta' in net_greeks
        assert 'vega' in net_greeks
        assert 'gamma' in net_greeks

    def test_detect_profit_target_trigger(self, sample_calendar_position):
        """Test profit target trigger detection."""
        from agents.position_monitor import PositionMonitorAgent

        agent = PositionMonitorAgent()
        triggers = agent.detect_triggers(sample_calendar_position, current_spot=22000.0)

        # Position has >70% profit, should trigger profit_target (threshold 30%)
        assert "profit_target" in triggers

    def test_detect_stop_loss_trigger(self):
        """Test stop loss trigger detection."""
        from agents.position_monitor import PositionMonitorAgent

        # Create losing position
        entry_date = date.today() - timedelta(days=5)

        front_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=10),
            quantity=50,
            entry_price=180.0,
            current_price=250.0,  # Increased (bad for sold leg)
            greeks={'delta': 0.5, 'theta': -15.0, 'vega': 60.0, 'gamma': 0.0001},
            leg_type=LegType.FRONT
        )

        back_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=40),
            quantity=50,
            entry_price=320.0,
            current_price=280.0,  # Decreased (bad for bought leg)
            greeks={'delta': 0.52, 'theta': -8.0, 'vega': 85.0, 'gamma': 0.00008},
            leg_type=LegType.BACK
        )

        losing_position = CalendarSpreadPosition(
            position_id="NIFTY-22000CE-CAL-LOSS",
            symbol="NIFTY",
            front_leg=front_leg,
            back_leg=back_leg,
            entry_date=entry_date,
            entry_spot=22000.0
        )

        # P&L = (180-250)*50 + (280-320)*50 = -3500 - 2000 = -5500
        # Initial = 7000, P&L% = -78.5%
        assert losing_position.pnl_percentage < -50

        agent = PositionMonitorAgent()
        triggers = agent.detect_triggers(losing_position, current_spot=22000.0)

        assert "stop_loss" in triggers

    def test_detect_spot_movement_trigger(self, sample_calendar_position):
        """Test spot movement trigger detection."""
        from agents.position_monitor import PositionMonitorAgent

        agent = PositionMonitorAgent()

        # Entry spot was 22000, current 22600 = +2.7% move
        triggers = agent.detect_triggers(sample_calendar_position, current_spot=22600.0)

        # Should trigger spot_movement (threshold 2.5%)
        assert "spot_movement" in triggers

    def test_no_triggers_on_healthy_position(self):
        """Test that healthy position within thresholds has no triggers."""
        from agents.position_monitor import PositionMonitorAgent

        # Create position with moderate profit (20%)
        entry_date = date.today() - timedelta(days=3)

        front_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=12),
            quantity=50,
            entry_price=180.0,
            current_price=160.0,  # Small decay
            greeks={'delta': 0.48, 'theta': -15.0, 'vega': 60.0, 'gamma': 0.0001},
            leg_type=LegType.FRONT
        )

        back_leg = PositionLeg(
            option_type=OptionType.CE,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=42),
            quantity=50,
            entry_price=320.0,
            current_price=330.0,  # Small increase
            greeks={'delta': 0.52, 'theta': -8.0, 'vega': 85.0, 'gamma': 0.00008},
            leg_type=LegType.BACK
        )

        healthy_position = CalendarSpreadPosition(
            position_id="NIFTY-22000CE-CAL-HEALTHY",
            symbol="NIFTY",
            front_leg=front_leg,
            back_leg=back_leg,
            entry_date=entry_date,
            entry_spot=22000.0
        )

        # P&L = (180-160)*50 + (330-320)*50 = 1000 + 500 = 1500
        # Initial = 7000, P&L% = 21.4% (below 30% threshold)
        assert 20 < healthy_position.pnl_percentage < 25

        agent = PositionMonitorAgent()
        triggers = agent.detect_triggers(healthy_position, current_spot=22050.0)

        # No triggers should fire
        assert len(triggers) == 0
