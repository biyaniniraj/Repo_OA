"""Alert record model."""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional


@dataclass
class AlertRecord:
    """
    Record of sent alert for deduplication.

    Fields:
        alert_id: Unique identifier (UUID)
        content_hash: SHA256 hash of alert content
        timestamp: When alert was sent
        sent: Whether alert was successfully sent
        position_id: Position this alert relates to (if any)
        alert_type: Type of alert (e.g., "profit_target", "stop_loss")
        trigger_value: Numeric value that triggered alert (for material change detection)
        purge_date: Date when this record should be purged (typically same day)
    """
    alert_id: str
    content_hash: str
    timestamp: datetime
    sent: bool
    position_id: Optional[str]
    alert_type: str
    trigger_value: float
    purge_date: date

    def __post_init__(self):
        """Validate field constraints."""
        if len(self.content_hash) != 64:
            raise ValueError(
                f"content_hash must be 64-character SHA256 hex, got {len(self.content_hash)}"
            )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "alert_id": self.alert_id,
            "content_hash": self.content_hash,
            "timestamp": self.timestamp.isoformat(),
            "sent": self.sent,
            "position_id": self.position_id,
            "alert_type": self.alert_type,
            "trigger_value": self.trigger_value,
            "purge_date": self.purge_date.isoformat()
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'AlertRecord':
        """Create from dictionary (JSON deserialization)."""
        return cls(
            alert_id=data["alert_id"],
            content_hash=data["content_hash"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            sent=data["sent"],
            position_id=data.get("position_id"),
            alert_type=data["alert_type"],
            trigger_value=data["trigger_value"],
            purge_date=date.fromisoformat(data["purge_date"])
        )
