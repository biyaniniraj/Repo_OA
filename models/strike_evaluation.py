"""Strike evaluation model for detailed analysis."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class StrikeEvaluation:
    """Evaluation metrics for a single strike."""
    strike: float
    option_type: str  # CE or PE
    moneyness: str  # ATM, OTM, ITM
    open_interest: int  # Actual OI
    volume: int  # Actual volume
    iv: float  # Actual IV (e.g., 0.18 for 18%)
    risk_reward: float  # Expected R:R ratio (e.g., 2.8)
    overall_score: float  # 0-10 (weighted average for ranking)
    rank: Optional[int] = None  # 1, 2, 3 for top recommendations
    notes: str = ""  # Brief notes on key strengths/weaknesses
