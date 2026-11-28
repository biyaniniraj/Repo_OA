"""Kite Connect API client with retry logic and circuit breaker."""

import time
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from kiteconnect import KiteConnect
from kiteconnect.exceptions import KiteException

from utils.config_loader import get_config


class CircuitBreaker:
    """Circuit breaker for API failure handling."""

    def __init__(self, failure_threshold: int = 5, timeout_seconds: int = 60):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            timeout_seconds: How long to wait before trying again
        """
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.is_open = False

    def record_success(self):
        """Record successful API call."""
        self.failure_count = 0
        self.is_open = False

    def record_failure(self):
        """Record failed API call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.is_open = True

    def can_attempt(self) -> bool:
        """Check if we can attempt an API call."""
        if not self.is_open:
            return True

        # Check if timeout has elapsed
        if self.last_failure_time:
            elapsed = (datetime.now() - self.last_failure_time).total_seconds()
            if elapsed >= self.timeout_seconds:
                # Try again
                self.is_open = False
                self.failure_count = 0
                return True

        return False


class KiteClient:
    """Wrapper for Kite Connect API with error handling."""

    def __init__(self):
        """Initialize Kite client with credentials from config."""
        config = get_config()
        credentials = config.get_kite_credentials()
        system_config = config.get_system_config()

        self.api_key = credentials["api_key"]
        self.access_token = credentials["access_token"]

        self.kite = KiteConnect(api_key=self.api_key)
        self.kite.set_access_token(self.access_token)

        # Get retry configuration
        kite_config = system_config.agents.get("position_monitor", {})
        self.timeout = kite_config.get("api_timeout_seconds", 10)
        self.max_retries = kite_config.get("max_retries", 3)

        # Circuit breaker
        cb_config = {}
        if hasattr(system_config, 'kite_api'):
            cb_config = getattr(system_config, 'kite_api', {}).get('circuit_breaker', {})

        self.circuit_breaker = CircuitBreaker(
            failure_threshold=cb_config.get('failure_threshold', 5),
            timeout_seconds=cb_config.get('timeout_seconds', 60)
        )

        self.logger = logging.getLogger(__name__)

    def _retry_with_backoff(self, func, *args, **kwargs):
        """Execute function with exponential backoff retry."""
        for attempt in range(self.max_retries):
            if not self.circuit_breaker.can_attempt():
                raise Exception("Circuit breaker is open - API calls suspended")

            try:
                result = func(*args, **kwargs)
                self.circuit_breaker.record_success()
                return result

            except KiteException as e:
                # Rate limiting
                if e.code == 429:
                    delay = 2 ** attempt  # Exponential backoff
                    self.logger.warning(
                        f"Rate limited, retrying in {delay}s (attempt {attempt + 1}/{self.max_retries})"
                    )
                    time.sleep(delay)
                    continue

                # Authentication errors - don't retry
                elif e.code in [401, 403]:
                    self.logger.critical(f"Kite authentication failed: {e}")
                    self.circuit_breaker.record_failure()
                    raise

                # Other errors
                else:
                    self.logger.error(f"Kite API error: {e}")
                    if attempt == self.max_retries - 1:
                        self.circuit_breaker.record_failure()
                        raise

                    delay = 2 ** attempt
                    time.sleep(delay)

            except Exception as e:
                self.logger.error(f"Unexpected error in Kite API call: {e}")
                if attempt == self.max_retries - 1:
                    self.circuit_breaker.record_failure()
                    raise

                delay = 2 ** attempt
                time.sleep(delay)

        raise Exception(f"Max retries ({self.max_retries}) exceeded")

    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions.

        Returns:
            List of position dictionaries
        """
        self.logger.info("Fetching positions from Kite")
        positions = self._retry_with_backoff(self.kite.positions)

        # Kite returns dict with 'net' and 'day' keys
        net_positions = positions.get('net', [])
        self.logger.info(f"Fetched {len(net_positions)} positions")

        return net_positions

    def get_quote(self, instruments: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get quotes for instruments.

        Args:
            instruments: List of instrument tokens or symbols (e.g., "NFO:NIFTY24DEC22000CE")

        Returns:
            Dictionary mapping instruments to quote data
        """
        self.logger.debug(f"Fetching quotes for {len(instruments)} instruments")
        quotes = self._retry_with_backoff(self.kite.quote, instruments)
        return quotes

    def get_market_snapshot(self, symbol: str) -> Dict[str, Any]:
        """
        Get market snapshot for symbol (index or stock).

        Args:
            symbol: Symbol like "NIFTY 50", "NIFTY BANK"

        Returns:
            Market data including last price, volume, etc.
        """
        # Map common symbols to Kite instrument tokens
        symbol_map = {
            "NIFTY": "NSE:NIFTY 50",
            "BANKNIFTY": "NSE:NIFTY BANK",
            "FINNIFTY": "NSE:NIFTY FIN SERVICE"
        }

        instrument = symbol_map.get(symbol, f"NSE:{symbol}")
        self.logger.debug(f"Fetching market snapshot for {instrument}")

        quote = self._retry_with_backoff(self.kite.quote, [instrument])
        return quote.get(instrument, {})

    def get_historical_data(
        self,
        instrument_token: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "day"
    ) -> List[Dict[str, Any]]:
        """
        Get historical OHLC data.

        Args:
            instrument_token: Instrument token
            from_date: Start date
            to_date: End date
            interval: Candle interval (minute, day, etc.)

        Returns:
            List of OHLC candles
        """
        self.logger.debug(
            f"Fetching historical data for {instrument_token} "
            f"from {from_date} to {to_date}"
        )

        data = self._retry_with_backoff(
            self.kite.historical_data,
            instrument_token,
            from_date,
            to_date,
            interval
        )

        return data

    def test_connection(self) -> tuple[bool, Optional[str]]:
        """
        Test Kite API connection.

        Returns:
            (success, error_message) tuple
        """
        try:
            profile = self._retry_with_backoff(self.kite.profile)
            self.logger.info(f"Kite connection successful. User: {profile.get('user_name')}")
            return (True, None)
        except Exception as e:
            error_msg = f"Kite connection failed: {e}"
            self.logger.error(error_msg)
            return (False, error_msg)


# Global instance
_kite_client: Optional[KiteClient] = None


def get_kite_client() -> KiteClient:
    """Get global Kite client instance."""
    global _kite_client
    if _kite_client is None:
        _kite_client = KiteClient()
    return _kite_client


def test_connection() -> bool:
    """Test Kite connection (for CLI usage)."""
    client = get_kite_client()
    success, error = client.test_connection()

    if success:
        print("✅ Kite Connect API connection successful")
    else:
        print(f"❌ Kite Connect API connection failed: {error}")

    return success
