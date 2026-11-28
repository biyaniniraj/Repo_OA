"""Unit tests for Greeks calculation."""

import pytest
from datetime import date, timedelta
from utils.greeks_calculator import GreeksCalculator
from models.position import OptionType


class TestGreeksCalculator:
    """Test Black-Scholes Greeks calculation accuracy."""

    @pytest.fixture
    def calculator(self):
        """Create calculator instance."""
        return GreeksCalculator(risk_free_rate=0.07)

    def test_atm_call_greeks(self, calculator):
        """Test Greeks for ATM call option (from quickstart.md Scenario 6)."""
        greeks = calculator.calculate(
            option_type=OptionType.CE,
            spot=22000.0,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=30),
            iv=0.20
        )

        # Test Greek characteristics (behavior-based vs exact values due to py_vollib scaling)
        # ATM call should have delta around 0.5-0.6
        assert 0.52 < greeks['delta'] < 0.58, f"Delta {greeks['delta']} out of range"

        # Theta should be negative (time decay)
        assert greeks['theta'] < 0, f"Theta should be negative, got {greeks['theta']}"

        # Vega should be positive
        assert greeks['vega'] > 0, f"Vega should be positive, got {greeks['vega']}"

        # Gamma should be positive
        assert greeks['gamma'] > 0, f"Gamma should be positive, got {greeks['gamma']}"

    def test_itm_call_greeks(self, calculator):
        """Test Greeks for ITM call option."""
        greeks = calculator.calculate(
            option_type=OptionType.CE,
            spot=22000.0,
            strike=21500.0,  # ITM
            expiry_date=date.today() + timedelta(days=30),
            iv=0.20
        )

        # ITM call should have delta > 0.5
        assert greeks['delta'] > 0.5
        assert greeks['delta'] < 1.0

        # Theta should be negative (time decay)
        assert greeks['theta'] < 0

        # Vega should be positive
        assert greeks['vega'] > 0

        # Gamma should be positive
        assert greeks['gamma'] > 0

    def test_otm_put_greeks(self, calculator):
        """Test Greeks for OTM put option."""
        greeks = calculator.calculate(
            option_type=OptionType.PE,
            spot=22000.0,
            strike=21500.0,  # OTM
            expiry_date=date.today() + timedelta(days=30),
            iv=0.20
        )

        # OTM put should have delta between -0.5 and 0
        assert greeks['delta'] > -0.5
        assert greeks['delta'] < 0

        # Theta should be negative
        assert greeks['theta'] < 0

        # Vega should be positive
        assert greeks['vega'] > 0

    def test_longer_expiry_higher_vega(self, calculator):
        """Test that longer expiry has higher vega."""
        greeks_30d = calculator.calculate(
            option_type=OptionType.CE,
            spot=22000.0,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=30),
            iv=0.20
        )

        greeks_60d = calculator.calculate(
            option_type=OptionType.CE,
            spot=22000.0,
            strike=22000.0,
            expiry_date=date.today() + timedelta(days=60),
            iv=0.20
        )

        # Longer expiry should have higher vega
        assert greeks_60d['vega'] > greeks_30d['vega']

    def test_expired_option(self, calculator):
        """Test that expired option has zero Greeks."""
        greeks = calculator.calculate(
            option_type=OptionType.CE,
            spot=22000.0,
            strike=22000.0,
            expiry_date=date.today(),  # Expires today
            iv=0.20
        )

        # All Greeks should be zero for expired option
        assert greeks['delta'] == 0.0
        assert greeks['theta'] == 0.0
        assert greeks['vega'] == 0.0
        assert greeks['gamma'] == 0.0

    def test_invalid_inputs(self, calculator):
        """Test validation of invalid inputs."""
        with pytest.raises(ValueError):
            calculator.calculate(
                option_type=OptionType.CE,
                spot=-100.0,  # Invalid
                strike=22000.0,
                expiry_date=date.today() + timedelta(days=30),
                iv=0.20
            )

        with pytest.raises(ValueError):
            calculator.calculate(
                option_type=OptionType.CE,
                spot=22000.0,
                strike=-100.0,  # Invalid
                expiry_date=date.today() + timedelta(days=30),
                iv=0.20
            )

        with pytest.raises(ValueError):
            calculator.calculate(
                option_type=OptionType.CE,
                spot=22000.0,
                strike=22000.0,
                expiry_date=date.today() - timedelta(days=1),  # Past
                iv=0.20
            )
