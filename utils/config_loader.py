"""Configuration loader with PyYAML and Pydantic validation."""

import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv


class MarketHoursConfig(BaseModel):
    """Market hours configuration."""
    start_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    trading_days: list[int] = Field(min_length=1, max_length=7)


class AgentConfig(BaseModel):
    """Individual agent configuration."""
    llm_model: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=1.0)


class SystemConfig(BaseModel):
    """Complete system configuration."""
    name: str
    version: str
    timezone: str
    market_hours: MarketHoursConfig
    agents: Dict[str, Any]


class TradingRulesConfig(BaseModel):
    """Trading rules configuration."""
    entry_criteria: Dict[str, Any]
    adjustment_triggers: Dict[str, Any]
    position_management: Optional[Dict[str, Any]] = None
    symbols: Dict[str, list[str]]


class ConfigLoader:
    """Centralized configuration loader."""

    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize config loader.

        Args:
            config_dir: Path to config directory (defaults to ./config)
        """
        self.config_dir = config_dir or Path(__file__).parent.parent / "config"

        # Load environment variables from .env
        env_path = self.config_dir / ".env"
        if env_path.exists():
            load_dotenv(env_path)

        self._system_config: Optional[SystemConfig] = None
        self._trading_rules: Optional[TradingRulesConfig] = None
        self._holidays: Optional[Dict[int, list]] = None

    def _load_yaml(self, filename: str) -> Dict[str, Any]:
        """Load and parse YAML file."""
        filepath = self.config_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Config file not found: {filepath}")

        with open(filepath, 'r') as f:
            return yaml.safe_load(f)

    def get_system_config(self) -> SystemConfig:
        """Get validated system configuration."""
        if self._system_config is None:
            data = self._load_yaml("settings.yaml")
            self._system_config = SystemConfig(
                name=data["system"]["name"],
                version=data["system"]["version"],
                timezone=data["system"]["timezone"],
                market_hours=MarketHoursConfig(**data["market_hours"]),
                agents=data["agents"]
            )
        return self._system_config

    def get_trading_rules(self) -> TradingRulesConfig:
        """Get validated trading rules."""
        if self._trading_rules is None:
            data = self._load_yaml("trading_rules.yaml")
            self._trading_rules = TradingRulesConfig(**data)
        return self._trading_rules

    def get_holidays(self) -> Dict[int, list]:
        """Get NSE holiday calendar."""
        if self._holidays is None:
            data = self._load_yaml("nse_holidays.yaml")
            self._holidays = data["holidays"]
        return self._holidays

    def get_env(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get environment variable."""
        return os.getenv(key, default)

    def get_required_env(self, key: str) -> str:
        """Get required environment variable (raises if missing)."""
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"Required environment variable not set: {key}")
        return value

    def get_kite_credentials(self) -> Dict[str, str]:
        """Get Kite Connect API credentials."""
        return {
            "api_key": self.get_required_env("KITE_API_KEY"),
            "api_secret": self.get_required_env("KITE_API_SECRET"),
            "access_token": self.get_required_env("KITE_ACCESS_TOKEN")
        }

    def get_smtp_config(self) -> Dict[str, str]:
        """Get SMTP configuration."""
        return {
            "host": self.get_env("SMTP_HOST", "smtp.gmail.com"),
            "port": int(self.get_env("SMTP_PORT", "587")),
            "username": self.get_required_env("SMTP_USER"),
            "password": self.get_required_env("SMTP_PASSWORD"),
            "from_address": self.get_required_env("SMTP_USER"),
            "to_addresses": [self.get_required_env("ALERT_RECIPIENT")]
        }

    def get_anthropic_api_key(self) -> str:
        """Get Anthropic API key."""
        return self.get_required_env("ANTHROPIC_API_KEY")


# Global instance
_config_loader: Optional[ConfigLoader] = None


def get_config() -> ConfigLoader:
    """Get global config loader instance."""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader
