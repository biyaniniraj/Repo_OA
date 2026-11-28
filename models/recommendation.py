"""Recommendation models."""

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional
from utils.email_sender import Priority
from models.position import OptionType


class RecommendationType(Enum):
    """Type of recommendation."""
    ENTRY = "ENTRY"
    ADJUSTMENT = "ADJUSTMENT"


@dataclass
class SuggestedEntry:
    """Entry recommendation details."""
    strike: float
    option_type: OptionType
    front_expiry: date
    back_expiry: date
    position_size_lots: int
    expected_risk_reward: float

    def __post_init__(self):
        """Validate entry details."""
        if self.strike <= 0:
            raise ValueError(f"strike must be > 0, got {self.strike}")

        if self.position_size_lots <= 0:
            raise ValueError(
                f"position_size_lots must be > 0, got {self.position_size_lots}"
            )

        if self.expected_risk_reward < 0:
            raise ValueError(
                f"expected_risk_reward must be >= 0, got {self.expected_risk_reward}"
            )

        if self.front_expiry >= self.back_expiry:
            raise ValueError(
                f"front_expiry must be before back_expiry: "
                f"front={self.front_expiry}, back={self.back_expiry}"
            )


@dataclass
class Recommendation:
    """
    Trading recommendation (entry or adjustment).

    Validation:
        - rationale min 50 characters
        - position_ref required if rec_type == ADJUSTMENT
        - suggested_entry required if rec_type == ENTRY
    """
    rec_type: RecommendationType
    priority: Priority
    symbol: str
    action: str
    rationale: str
    position_ref: Optional[str] = None
    suggested_entry: Optional[SuggestedEntry] = None
    trigger: Optional[str] = None  # For adjustments: what triggered this

    def __post_init__(self):
        """Validate field constraints."""
        if len(self.rationale) < 50:
            raise ValueError(
                f"rationale must be at least 50 characters, got {len(self.rationale)}"
            )

        if self.rec_type == RecommendationType.ADJUSTMENT:
            if self.position_ref is None:
                raise ValueError(
                    "position_ref required for ADJUSTMENT recommendations"
                )

        if self.rec_type == RecommendationType.ENTRY:
            if self.suggested_entry is None:
                raise ValueError(
                    "suggested_entry required for ENTRY recommendations"
                )
