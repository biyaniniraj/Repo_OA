"""Position and leg models."""

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Dict, Optional


class OptionType(Enum):
    """Option type."""
    CE = "CE"  # Call European
    PE = "PE"  # Put European


class LegType(Enum):
    """Calendar spread leg type."""
    FRONT = "FRONT"  # Near-term expiry (1-30 days)
    BACK = "BACK"    # Far-term expiry (31-65 days)


@dataclass
class PositionLeg:
    """
    Single option leg in a calendar spread.

    Validation:
        - strike > 0
        - quantity > 0
        - entry_price > 0
        - current_price > 0
    """
    option_type: OptionType
    strike: float
    expiry_date: date
    quantity: int
    entry_price: float
    current_price: float
    greeks: Dict[str, float]
    leg_type: LegType

    def __post_init__(self):
        """Validate field constraints."""
        if self.strike <= 0:
            raise ValueError(f"strike must be > 0, got {self.strike}")

        if self.quantity <= 0:
            raise ValueError(f"quantity must be > 0, got {self.quantity}")

        if self.entry_price <= 0:
            raise ValueError(f"entry_price must be > 0, got {self.entry_price}")

        if self.current_price <= 0:
            raise ValueError(f"current_price must be > 0, got {self.current_price}")

    @property
    def pnl(self) -> float:
        """Calculate P&L for this leg."""
        if self.leg_type == LegType.FRONT:
            # Sold front leg - profit when price decreases
            return (self.entry_price - self.current_price) * self.quantity
        else:
            # Bought back leg - profit when price increases
            return (self.current_price - self.entry_price) * self.quantity

    @property
    def days_to_expiry(self) -> int:
        """Days remaining until expiry."""
        return (self.expiry_date - date.today()).days


@dataclass
class CalendarSpreadPosition:
    """
    Complete calendar spread position with both legs.

    Invariants (validated):
        - front_leg.strike == back_leg.strike (same strike required)
        - front_leg.option_type == back_leg.option_type (same type required)
        - front_leg.expiry_date < back_leg.expiry_date (front expires first)
        - front_leg.leg_type == FRONT
        - back_leg.leg_type == BACK
    """
    position_id: str
    symbol: str
    front_leg: PositionLeg
    back_leg: PositionLeg
    entry_date: date
    entry_spot: float

    def __post_init__(self):
        """Validate calendar spread invariants."""
        # Same strike
        if self.front_leg.strike != self.back_leg.strike:
            raise ValueError(
                f"Calendar spread requires same strike: "
                f"front={self.front_leg.strike}, back={self.back_leg.strike}"
            )

        # Same option type
        if self.front_leg.option_type != self.back_leg.option_type:
            raise ValueError(
                f"Calendar spread requires same option type: "
                f"front={self.front_leg.option_type}, back={self.back_leg.option_type}"
            )

        # Front expires before back
        if self.front_leg.expiry_date >= self.back_leg.expiry_date:
            raise ValueError(
                f"Front leg must expire before back leg: "
                f"front={self.front_leg.expiry_date}, back={self.back_leg.expiry_date}"
            )

        # Correct leg types
        if self.front_leg.leg_type != LegType.FRONT:
            raise ValueError(f"front_leg must have leg_type=FRONT")

        if self.back_leg.leg_type != LegType.BACK:
            raise ValueError(f"back_leg must have leg_type=BACK")

    @property
    def total_pnl(self) -> float:
        """Total P&L across both legs."""
        return self.front_leg.pnl + self.back_leg.pnl

    @property
    def pnl_percentage(self) -> float:
        """P&L as percentage of initial investment."""
        initial_investment = abs(
            self.front_leg.entry_price * self.front_leg.quantity -
            self.back_leg.entry_price * self.back_leg.quantity
        )

        if initial_investment == 0:
            return 0.0

        return (self.total_pnl / initial_investment) * 100

    @property
    def net_greeks(self) -> Dict[str, float]:
        """Net Greeks across both legs."""
        return {
            'delta': self.front_leg.greeks.get('delta', 0) + self.back_leg.greeks.get('delta', 0),
            'theta': self.front_leg.greeks.get('theta', 0) + self.back_leg.greeks.get('theta', 0),
            'vega': self.front_leg.greeks.get('vega', 0) + self.back_leg.greeks.get('vega', 0),
            'gamma': self.front_leg.greeks.get('gamma', 0) + self.back_leg.greeks.get('gamma', 0)
        }

    @property
    def days_held(self) -> int:
        """Days since position entry."""
        return (date.today() - self.entry_date).days
