"""
Black-Scholes Greeks calculator for options.

Calculates: Delta, Gamma, Theta, Vega, Rho
"""

import math
from typing import Tuple
from scipy.optimize import brentq
from scipy.stats import norm


class GreeksCalculator:
    """Calculate option Greeks using Black-Scholes model."""

    def __init__(self, risk_free_rate: float = 0.07):
        """
        Initialize calculator.

        Args:
            risk_free_rate: Annual risk-free rate (default 7% for India)
        """
        self.risk_free_rate = risk_free_rate

    def calculate_all(
        self,
        spot_price: float,
        strike: float,
        days_to_expiry: int,
        volatility: float,
        option_type: str = "CE"
    ) -> dict:
        """
        Calculate all Greeks for an option.

        Args:
            spot_price: Current underlying price
            strike: Option strike price
            days_to_expiry: Days until expiration
            volatility: Implied volatility (annual, as decimal, e.g., 0.15 for 15%)
            option_type: "CE" for call, "PE" for put

        Returns:
            Dict with keys: delta, gamma, theta, vega, rho, price
        """
        # Convert days to years
        time_to_expiry = days_to_expiry / 365.0

        if time_to_expiry <= 0:
            # Option expired
            if option_type == "CE":
                intrinsic = max(0, spot_price - strike)
                delta = 1.0 if spot_price > strike else 0.0
            else:
                intrinsic = max(0, strike - spot_price)
                delta = -1.0 if spot_price < strike else 0.0

            return {
                'price': intrinsic,
                'delta': delta,
                'gamma': 0.0,
                'theta': 0.0,
                'vega': 0.0,
                'rho': 0.0
            }

        # Calculate d1 and d2
        d1, d2 = self._calculate_d1_d2(
            spot_price, strike, time_to_expiry, volatility
        )

        # Calculate Greeks
        if option_type == "CE":
            price = self._call_price(spot_price, strike, time_to_expiry, volatility, d1, d2)
            delta = self._call_delta(d1)
            theta = self._call_theta(spot_price, strike, time_to_expiry, volatility, d1, d2)
            rho = self._call_rho(strike, time_to_expiry, d2)
        else:  # PE
            price = self._put_price(spot_price, strike, time_to_expiry, volatility, d1, d2)
            delta = self._put_delta(d1)
            theta = self._put_theta(spot_price, strike, time_to_expiry, volatility, d1, d2)
            rho = self._put_rho(strike, time_to_expiry, d2)

        gamma = self._gamma(spot_price, time_to_expiry, volatility, d1)
        vega = self._vega(spot_price, time_to_expiry, d1)

        return {
            'price': round(price, 2),
            'delta': round(delta, 4),
            'gamma': round(gamma, 4),
            'theta': round(theta, 2),  # Daily theta
            'vega': round(vega, 2),
            'rho': round(rho, 2)
        }

    def _calculate_d1_d2(
        self,
        spot: float,
        strike: float,
        time: float,
        vol: float
    ) -> Tuple[float, float]:
        """Calculate d1 and d2 for Black-Scholes."""
        d1 = (math.log(spot / strike) +
              (self.risk_free_rate + 0.5 * vol ** 2) * time) / (vol * math.sqrt(time))
        d2 = d1 - vol * math.sqrt(time)
        return d1, d2

    def _call_price(self, spot, strike, time, vol, d1, d2):
        """Calculate call option price."""
        return (spot * norm.cdf(d1) -
                strike * math.exp(-self.risk_free_rate * time) * norm.cdf(d2))

    def _put_price(self, spot, strike, time, vol, d1, d2):
        """Calculate put option price."""
        return (strike * math.exp(-self.risk_free_rate * time) * norm.cdf(-d2) -
                spot * norm.cdf(-d1))

    def _call_delta(self, d1):
        """Calculate call delta."""
        return norm.cdf(d1)

    def _put_delta(self, d1):
        """Calculate put delta."""
        return norm.cdf(d1) - 1

    def _gamma(self, spot, time, vol, d1):
        """Calculate gamma (same for calls and puts)."""
        return norm.pdf(d1) / (spot * vol * math.sqrt(time))

    def _call_theta(self, spot, strike, time, vol, d1, d2):
        """Calculate call theta (daily)."""
        theta_annual = (
            -spot * norm.pdf(d1) * vol / (2 * math.sqrt(time)) -
            self.risk_free_rate * strike * math.exp(-self.risk_free_rate * time) * norm.cdf(d2)
        )
        return theta_annual / 365  # Convert to daily

    def _put_theta(self, spot, strike, time, vol, d1, d2):
        """Calculate put theta (daily)."""
        theta_annual = (
            -spot * norm.pdf(d1) * vol / (2 * math.sqrt(time)) +
            self.risk_free_rate * strike * math.exp(-self.risk_free_rate * time) * norm.cdf(-d2)
        )
        return theta_annual / 365  # Convert to daily

    def _vega(self, spot, time, d1):
        """Calculate vega (same for calls and puts)."""
        # Vega per 1% change in volatility
        return spot * norm.pdf(d1) * math.sqrt(time) / 100

    def _call_rho(self, strike, time, d2):
        """Calculate call rho."""
        return strike * time * math.exp(-self.risk_free_rate * time) * norm.cdf(d2) / 100

    def _put_rho(self, strike, time, d2):
        """Calculate put rho."""
        return -strike * time * math.exp(-self.risk_free_rate * time) * norm.cdf(-d2) / 100


def estimate_iv_from_price(
    market_price: float,
    spot_price: float,
    strike: float,
    days_to_expiry: int,
    option_type: str = "CE",
    risk_free_rate: float = 0.07
) -> float:
    """
    Derive implied volatility from a European option's market price.

    Args:
        market_price: Observed market price of the option
        spot_price: Current underlying price
        strike: Option strike price
        days_to_expiry: Days until expiration
        option_type: "CE" for call, "PE" for put
        risk_free_rate: Annual risk-free rate

    Returns:
        Estimated IV as decimal (e.g., 0.15 for 15%)
    """
    inputs = (market_price, spot_price, strike, days_to_expiry, risk_free_rate)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in inputs):
        raise ValueError("IV inputs must be finite numbers")
    if market_price <= 0 or spot_price <= 0 or strike <= 0 or days_to_expiry <= 0:
        raise ValueError("IV requires positive price, spot, strike and time to expiry")
    if option_type not in ("CE", "PE"):
        raise ValueError("option_type must be CE or PE")

    time = days_to_expiry / 365.0
    discounted_strike = strike * math.exp(-risk_free_rate * time)
    lower = max(spot_price - discounted_strike, 0) if option_type == "CE" else max(discounted_strike - spot_price, 0)
    upper = spot_price if option_type == "CE" else discounted_strike
    if not lower < market_price < upper:
        raise ValueError("Option price is outside Black-Scholes no-arbitrage bounds")

    calc = GreeksCalculator(risk_free_rate)

    def price_difference(volatility):
        d1, d2 = calc._calculate_d1_d2(spot_price, strike, time, volatility)
        if option_type == "CE":
            price = calc._call_price(spot_price, strike, time, volatility, d1, d2)
        else:
            price = calc._put_price(spot_price, strike, time, volatility, d1, d2)
        return price - market_price

    try:
        return float(brentq(price_difference, 1e-6, 10.0, xtol=1e-10))
    except ValueError as exc:
        raise ValueError("Could not solve implied volatility from option price") from exc


# Global instance
_calculator = None


def get_calculator(risk_free_rate: float = 0.07) -> GreeksCalculator:
    """Get global calculator instance."""
    global _calculator
    if _calculator is None:
        _calculator = GreeksCalculator(risk_free_rate)
    return _calculator


# Alias for backward compatibility with __init__.py
def get_greeks_calculator(risk_free_rate: float = 0.07) -> GreeksCalculator:
    """Get global calculator instance (alias)."""
    return get_calculator(risk_free_rate)
