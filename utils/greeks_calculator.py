"""
Black-Scholes Greeks calculator for options.

Calculates: Delta, Gamma, Theta, Vega, Rho
"""

import math
from typing import Tuple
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
    Estimate implied volatility from market price using Newton-Raphson.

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
    calc = GreeksCalculator(risk_free_rate)

    # Initial guess
    iv = 0.20  # Start with 20%

    # Newton-Raphson iteration
    max_iterations = 100
    tolerance = 0.0001

    for _ in range(max_iterations):
        greeks = calc.calculate_all(spot_price, strike, days_to_expiry, iv, option_type)

        price_diff = greeks['price'] - market_price

        if abs(price_diff) < tolerance:
            return iv

        # Adjust IV using vega
        vega = greeks['vega']
        if vega > 0:
            iv = iv - price_diff / (vega * 100)  # vega is per 1%, need per 100%
            iv = max(0.01, min(2.0, iv))  # Keep IV between 1% and 200%
        else:
            break

    # If convergence failed, return initial guess
    return 0.20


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
