"""Market data models."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, Any


class RegimeClassification(Enum):
    """Market regime classifications."""
    TRENDING_BULL = "TRENDING_BULL"
    TRENDING_BEAR = "TRENDING_BEAR"
    SIDEWAYS = "SIDEWAYS"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"


@dataclass
class MarketDataSnapshot:
    """
    Real-time market data snapshot.

    Validation:
        - spot_price > 0
        - 0 <= iv_percentile <= 100
        - volume >= 0
        - open_interest >= 0
    """
    symbol: str
    spot_price: float
    iv_percentile: float
    volume: int
    open_interest: int
    timestamp: datetime

    def __post_init__(self):
        """Validate field constraints."""
        if self.spot_price <= 0:
            raise ValueError(f"spot_price must be > 0, got {self.spot_price}")

        if not (0 <= self.iv_percentile <= 100):
            raise ValueError(
                f"iv_percentile must be 0-100, got {self.iv_percentile}"
            )

        if self.volume < 0:
            raise ValueError(f"volume must be >= 0, got {self.volume}")

        if self.open_interest < 0:
            raise ValueError(
                f"open_interest must be >= 0, got {self.open_interest}"
            )


@dataclass
class MarketRegime:
    """
    Market regime analysis result.

    Validation:
        - 0 <= confidence <= 1
    """
    classification: RegimeClassification
    confidence: float
    indicators: Dict[str, Any]
    llm_rationale: str
    timestamp: datetime

    def __post_init__(self):
        """Validate field constraints."""
        if not (0 <= self.confidence <= 1):
            raise ValueError(
                f"confidence must be 0-1, got {self.confidence}"
            )
