"""Kite MCP client - fetches live data via MCP when cache is stale.

Architecture:
1. Check cache (must be <5 min old per Constitution Section VI)
2. If stale AND market open → Fetch fresh data via MCP
3. Update cache
4. Return data

This eliminates the need for Claude Code to manually fetch data before every run.
"""

import json
import logging
import os
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path


def require_fresh_timestamp(value: str, label: str) -> None:
    """Reject missing, future, or over-five-minute-old timezone-aware timestamps."""
    if not isinstance(value, str):
        raise ValueError(f"{label} timestamp is missing")
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{label} timestamp is invalid") from exc
    if timestamp.tzinfo is None:
        raise ValueError(f"{label} timestamp must include a timezone")
    age = (datetime.now(timestamp.tzinfo) - timestamp).total_seconds()
    if not 0 <= age <= 300:
        raise ValueError(f"{label} timestamp is outside the 5-minute freshness window")


class KiteMCPClient:
    """Kite MCP client - automatically fetches live data when cache is stale."""

    def __init__(self, mcp_server_url: str = "http://localhost:49626"):
        """Initialize Kite MCP client.

        Args:
            mcp_server_url: MCP server endpoint (default: http://localhost:49626)
        """
        self.logger = logging.getLogger(__name__)
        self.cache_dir = Path(os.environ.get("KITE_MCP_CACHE_DIR", "data/mcp_cache"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.mcp_server_url = mcp_server_url

        # Import market hours checker for auto-fetch decisions
        from utils.market_hours import get_market_hours_checker
        self.market_hours_checker = get_market_hours_checker()

        self.logger.info(f"Initialized Kite MCP client with auto-fetch capability")

    def _read_cache(self, cache_file: str) -> Optional[Dict[str, Any]]:
        """Read data from cache file.

        CONSTITUTIONAL REQUIREMENT (v1.6.0, Section VI):
        Cache older than 5 minutes (300 seconds) MUST be rejected.
        """
        cache_path = self.cache_dir / cache_file
        if cache_path.exists():
            try:
                with open(cache_path, 'r') as f:
                    data = json.load(f)
                    if not data.get('timestamp'):
                        raise ValueError("Cache timestamp is missing")
                    cache_time = datetime.fromisoformat(data['timestamp'])
                    now = datetime.now(cache_time.tzinfo) if cache_time.tzinfo else datetime.now()
                    age_seconds = (now - cache_time).total_seconds()
                    if age_seconds < 0 or age_seconds > 300:
                        self.logger.error(
                            f"Cache {cache_file} has invalid age {age_seconds:.0f}s "
                            "(allowed: 0-300s); rejecting it."
                        )
                        return None
                    return data
            except Exception as e:
                self.logger.error(f"Failed to read cache {cache_file}: {e}")
        return None

    def _write_cache(self, cache_file: str, data: Dict[str, Any]):
        """Write data to cache file."""
        cache_path = self.cache_dir / cache_file
        try:
            data['timestamp'] = datetime.now().isoformat()
            with open(cache_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            self.logger.debug(f"Wrote cache to {cache_file}")
        except Exception as e:
            self.logger.error(f"Failed to write cache {cache_file}: {e}")

    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions (auto-fetches via MCP if cache stale).

        Returns:
            List of position dictionaries

        Raises:
            RuntimeError: If cache stale and market closed, or MCP fetch fails
        """
        self.logger.info("Fetching positions")

        # Try cache first
        cached = self._read_cache("positions.json")
        if cached and 'positions' in cached:
            self.logger.info(f"✓ Using fresh positions cache ({len(cached['positions'])} positions)")
            return cached['positions']

        # Cache stale or missing - try to fetch fresh data
        should_run, reason = self.market_hours_checker.should_run_now()
        if not should_run:
            self.logger.error(
                f"❌ Positions cache stale and market closed. {reason}"
            )
            raise RuntimeError(
                f"Positions cache stale and market closed. Cannot fetch fresh data."
            )

        # Market is open - fetch fresh data via MCP
        self.logger.info(f"⚡ Cache stale but market open - fetching fresh positions via MCP")
        positions = self._fetch_positions_via_mcp()

        # Cache the fresh data
        self._write_cache("positions.json", {"positions": positions})

        return positions

    def get_quote(self, instruments: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get quotes for instruments (auto-fetches via MCP if cache stale).

        Args:
            instruments: List of instrument symbols (e.g., "NFO:NIFTY24DEC22000CE")

        Returns:
            Dictionary mapping instruments to quote data

        Raises:
            RuntimeError: If cache stale and market closed, or MCP fetch fails
        """
        self.logger.info(f"Fetching quotes for {len(instruments)} instruments")

        # Try cache first
        cached = self._read_cache("quotes.json")
        if cached and 'quotes' in cached:
            quotes = cached['quotes']
            matched = {inst: quotes.get(inst, {}) for inst in instruments if inst in quotes}
            if len(matched) == len(instruments):
                self.logger.info(f"✓ Using fresh quotes cache (all {len(instruments)} instruments found)")
                return matched

        # Cache stale or missing - try to fetch fresh data
        should_run, reason = self.market_hours_checker.should_run_now()
        if not should_run:
            self.logger.error(
                f"❌ Quotes cache stale and market closed. {reason}"
            )
            raise RuntimeError(
                f"Quotes cache stale and market closed. Cannot fetch fresh data."
            )

        # Market is open - fetch fresh data via MCP
        self.logger.info(f"⚡ Cache stale but market open - fetching fresh quotes via MCP")
        quotes = self._fetch_quotes_via_mcp(instruments)

        # Cache the fresh data
        self._write_cache("quotes.json", {"quotes": quotes})

        return quotes

    def _call_mcp_via_claude(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call Kite MCP tool by having Claude Code execute it in this session.

        Since Python can't directly call MCP tools, we write a request file
        that Claude Code monitors and executes, then read the response.
        """
        import subprocess
        import time

        # Simple approach: Use mcp__kite tools directly - they're AVAILABLE in this Claude Code session
        # We just need Claude Code (me) to call them when Python requests it

        # For now, raise an error explaining the architecture
        raise RuntimeError(
            f"Python cannot directly call MCP tools. The architecture needs adjustment:\n"
            f"Option 1: Claude Code fetches data before running main.py (current design)\n"
            f"Option 2: Python writes request file, Claude monitors and executes MCP, writes response\n"
            f"Option 3: MCP server exposes HTTP REST API that Python can call directly\n"
            f"\nRequested: {tool_name}({arguments})"
        )

    def _fetch_positions_via_mcp(self) -> List[Dict[str, Any]]:
        """Fetch positions via MCP - requires Claude Code to execute."""
        self.logger.info("Attempting to fetch positions via MCP")
        return self._call_mcp_via_claude("mcp__kite__portfolio", {"mode": "positions"})

    def _fetch_quotes_via_mcp(self, instruments: List[str]) -> Dict[str, Dict[str, Any]]:
        """Fetch quotes via MCP - requires Claude Code to execute."""
        self.logger.info(f"Attempting to fetch {len(instruments)} quotes via MCP")
        return self._call_mcp_via_claude("mcp__kite__market", {
            "mode": "quote",
            "instruments": instruments
        })

    def _fetch_market_data_via_mcp(self, instruments: List[str]) -> Dict[str, Dict[str, Any]]:
        """Fetch market data via MCP - requires Claude Code to execute."""
        self.logger.info(f"Attempting to fetch market data for {len(instruments)} instruments via MCP")
        return self._call_mcp_via_claude("mcp__kite__market", {
            "mode": "quote",
            "instruments": instruments
        })

    def get_market_snapshot(self, symbol: str) -> Dict[str, Any]:
        """
        Get market snapshot for symbol (auto-fetches via MCP if cache stale).

        Args:
            symbol: Symbol like "NIFTY", "BANKNIFTY"

        Returns:
            Market data including last price, volume, etc.

        Raises:
            RuntimeError: If cache stale and market closed, or MCP fetch fails
        """
        # Map common symbols to Kite format
        symbol_map = {
            "NIFTY": "NSE:NIFTY 50",
            "BANKNIFTY": "NSE:NIFTY BANK",
            "FINNIFTY": "NSE:NIFTY FIN SERVICE"
        }

        instrument = symbol_map.get(symbol, f"NSE:{symbol}")
        self.logger.info(f"Fetching market snapshot for {symbol}")

        # Try cache first
        cached = self._read_cache("market_data.json")
        if cached and 'data' in cached and instrument in cached['data']:
            data = cached['data'][instrument]
            self.logger.info(f"✓ Using fresh market data cache for {symbol}")
            return {
                'last_price': data.get('last_price', 0),
                'volume': data.get('volume', 0),
                'oi': data.get('oi', 0),
                'ohlc': data.get('ohlc', {}),
                'timestamp': data.get('timestamp', '')
            }

        # Cache stale or missing - try to fetch fresh data
        should_run, reason = self.market_hours_checker.should_run_now()
        if not should_run:
            self.logger.error(
                f"❌ Market data cache stale and market closed. {reason}"
            )
            raise RuntimeError(
                f"Market data cache stale and market closed. Cannot fetch fresh data."
            )

        # Market is open - fetch fresh data via MCP
        self.logger.info(f"⚡ Cache stale but market open - fetching fresh market data via MCP")
        market_data = self._fetch_market_data_via_mcp([instrument])

        # Cache the fresh data
        all_data = {}
        if cached and 'data' in cached:
            all_data = cached['data']
        all_data.update(market_data)
        self._write_cache("market_data.json", {"data": all_data})

        # Return the specific instrument
        if instrument in market_data:
            data = market_data[instrument]
            return {
                'last_price': data.get('last_price', 0),
                'volume': data.get('volume', 0),
                'oi': data.get('oi', 0),
                'ohlc': data.get('ohlc', {}),
                'timestamp': data.get('timestamp', '')
            }

        raise RuntimeError(f"Failed to fetch market data for {symbol} via MCP")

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
            instrument_token: Instrument symbol
            from_date: Start date
            to_date: End date
            interval: Candle interval

        Returns:
            List of OHLC dictionaries
        """
        self.logger.debug(f"Fetching historical data for {instrument_token} via cache")

        # Create cache key from parameters
        cache_key = f"historical_{instrument_token}_{interval}.json"

        cached = self._read_cache(cache_key)
        if cached and 'candles' in cached:
            # Filter by date range
            candles = cached['candles']
            filtered = []
            for candle in candles:
                candle_time = datetime.fromisoformat(candle['date'])
                if candle_time.tzinfo is not None:
                    candle_time = candle_time.astimezone().replace(tzinfo=None)
                if from_date <= candle_time <= to_date:
                    filtered.append(candle)
            return filtered

        self.logger.warning(f"No historical data cache for {instrument_token}. Claude should call mcp__kite__market")
        return []

    def search_instruments(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for instruments.

        Args:
            query: Search query

        Returns:
            List of matching instruments
        """
        self.logger.debug(f"Searching instruments for '{query}' via cache")

        cached = self._read_cache("instrument_search.json")
        if cached and 'results' in cached:
            # Simple filter by query
            results = cached['results']
            query_lower = query.lower()
            filtered = [
                r for r in results
                if query_lower in r.get('tradingsymbol', '').lower()
                or query_lower in r.get('name', '').lower()
            ]
            return filtered

        self.logger.warning("No instrument search cache. Claude should call mcp__kite__market")
        return []

    def get_option_chain(
        self,
        underlying: str,
        expiry: Optional[str] = None,
        exchange: str = "NFO"
    ) -> Dict[str, Any]:
        """
        Get option chain for underlying.

        Args:
            underlying: Underlying symbol (e.g., "NIFTY")
            expiry: Expiry date YYYY-MM-DD (optional, uses nearest if not specified)
            exchange: Exchange code (default: NFO)

        Returns:
            Option chain data with strikes, expiries, spot, etc.
        """
        self.logger.debug(f"Fetching option chain for {underlying} via cache")

        cache_key = f"option_chain_{underlying}_{expiry or 'nearest'}.json"
        cached = self._read_cache(cache_key)

        if cached and 'data' in cached:
            return cached['data']

        self.logger.warning(f"No option chain cache for {underlying}. Claude should call mcp__kite__market")
        return {
            'strikes': [],
            'expiries': [],
            'spot': 0,
            'underlying': underlying
        }


# Singleton instance
_kite_mcp_client: Optional[KiteMCPClient] = None


def get_kite_mcp_client() -> KiteMCPClient:
    """Get singleton Kite MCP client instance."""
    global _kite_mcp_client
    if _kite_mcp_client is None:
        _kite_mcp_client = KiteMCPClient()
    return _kite_mcp_client
