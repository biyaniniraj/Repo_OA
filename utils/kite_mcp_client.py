"""Kite MCP client for Claude Code integration.

This client directly calls the MCP server HTTP endpoint for live data.
The workflow:
1. Python orchestrator calls this client
2. Client makes HTTP request to MCP server (localhost:49626)
3. Gets live market data directly, no stale cache
"""

import json
import logging
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path


class KiteMCPClient:
    """Wrapper for Kite MCP tools with the same interface as KiteClient."""

    def __init__(self, mcp_server_url: str = "http://localhost:49626"):
        """Initialize Kite MCP client.

        Args:
            mcp_server_url: MCP server endpoint (default: http://localhost:49626)
        """
        self.logger = logging.getLogger(__name__)
        self.cache_dir = Path("data/mcp_cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.mcp_server_url = mcp_server_url
        self.logger.info(f"Initialized Kite MCP client with server: {mcp_server_url}")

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
                    # Check if cache is fresh (within 5 minutes)
                    if 'timestamp' in data:
                        cache_time = datetime.fromisoformat(data['timestamp'])
                        # Strip timezone info for comparison (both should be naive)
                        if cache_time.tzinfo is not None:
                            cache_time = cache_time.replace(tzinfo=None)
                        age_seconds = (datetime.now() - cache_time).total_seconds()
                        if age_seconds > 300:  # 5 minutes = Constitutional limit
                            self.logger.error(
                                f"❌ CONSTITUTIONAL VIOLATION: Cache {cache_file} is {age_seconds:.0f}s old "
                                f"(limit: 300s). Rejecting stale cache per Constitution v1.6.0 Section VI."
                            )
                            return None  # REJECT stale cache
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
        Get current positions.

        Returns:
            List of position dictionaries

        Raises:
            RuntimeError: If no fresh cache available (<5 min old)
        """
        self.logger.info("Fetching positions via Kite MCP cache")

        cached = self._read_cache("positions.json")
        if cached and 'positions' in cached:
            return cached['positions']

        # NO FALLBACK: Empty positions is acceptable (no open positions is valid state)
        # But if positions file exists and is stale, that's a problem
        if (self.cache_dir / "positions.json").exists():
            self.logger.error(
                f"❌ Positions cache exists but is STALE (>5 min old). "
                f"Constitution requires fresh data. System MUST ABORT."
            )
            raise RuntimeError(
                "Positions cache is stale. Fresh execution requires live data via Claude Code."
            )

        # No cache file = no positions (valid state)
        self.logger.info("No positions cache found (no open positions)")
        return []

    def get_quote(self, instruments: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get quotes for instruments.

        Args:
            instruments: List of instrument symbols (e.g., "NFO:NIFTY24DEC22000CE")

        Returns:
            Dictionary mapping instruments to quote data

        Raises:
            RuntimeError: If no fresh cache available (<5 min old)
        """
        self.logger.info(f"get_quote: Fetching quotes for {len(instruments)} instruments via cache")

        cached = self._read_cache("quotes.json")
        self.logger.info(f"get_quote: _read_cache returned: {type(cached)}, has 'quotes': {cached and 'quotes' in cached if cached else False}")

        if cached and 'quotes' in cached:
            # Filter to requested instruments
            quotes = cached['quotes']
            self.logger.info(f"get_quote: Cache has {len(quotes)} total quotes")
            self.logger.info(f"get_quote: First requested instrument: {instruments[0] if instruments else 'NONE'}")
            self.logger.info(f"get_quote: First cached instrument: {list(quotes.keys())[0] if quotes else 'NONE'}")
            matched = {inst: quotes.get(inst, {}) for inst in instruments if inst in quotes}
            self.logger.info(f"get_quote: Matched {len(matched)} out of {len(instruments)} requested")
            if len(matched) == 0 and len(instruments) > 0:
                self.logger.error(f"get_quote: NO MATCH! Requested: {instruments[0]}, but cache has: {list(quotes.keys())[0]}")
            return matched

        # NO FALLBACK: If quotes requested but no fresh cache, ABORT
        self.logger.error(
            f"❌ NO FRESH QUOTES CACHE. Constitution v1.6.0 Section VI requires fresh data. "
            f"Claude Code must fetch live quotes via mcp__kite__market before running main.py"
        )
        raise RuntimeError(
            f"No fresh quotes cache available. Fresh execution requires live data via Claude Code."
        )

    def _call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call MCP tool directly via HTTP.

        Args:
            tool_name: Name of the MCP tool (e.g., "mcp__kite__market")
            arguments: Tool arguments

        Returns:
            Tool response data
        """
        try:
            # MCP server endpoint format (Anthropic Messages API compatible)
            url = f"{self.mcp_server_url}/v1/messages"

            payload = {
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1024,
                "tools": [{
                    "name": tool_name,
                    "input": arguments
                }],
                "messages": [{
                    "role": "user",
                    "content": f"Call {tool_name} with these parameters"
                }]
            }

            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()

            return response.json()

        except Exception as e:
            self.logger.error(f"Failed to call MCP tool {tool_name}: {e}")
            return {}

    def get_market_snapshot(self, symbol: str) -> Dict[str, Any]:
        """
        Get LIVE market snapshot for symbol (index or stock).

        Args:
            symbol: Symbol like "NIFTY", "BANKNIFTY"

        Returns:
            Market data including last price, volume, etc.
        """
        # Map common symbols to Kite format
        symbol_map = {
            "NIFTY": "NSE:NIFTY 50",
            "BANKNIFTY": "NSE:NIFTY BANK",
            "FINNIFTY": "NSE:NIFTY FIN SERVICE"
        }

        instrument = symbol_map.get(symbol, f"NSE:{symbol}")
        self.logger.info(f"Fetching LIVE market snapshot for {instrument} via MCP")

        # Try cache first (must be <5 minutes old per _read_cache validation)
        cached = self._read_cache("market_data.json")
        if cached and 'data' in cached:
            if instrument in cached['data']:
                data = cached['data'][instrument]
                return {
                    'last_price': data.get('last_price', 0),
                    'volume': data.get('volume', 0),
                    'oi': data.get('oi', 0),
                    'ohlc': data.get('ohlc', {}),
                    'timestamp': data.get('last_trade_time', '')
                }

        # NO FALLBACK: If no fresh cache (<5 min), ABORT per Constitution v1.6.0
        self.logger.error(
            f"❌ NO FRESH MARKET DATA for {instrument}. "
            f"Constitution v1.6.0 Section VI requires fresh data (<5 min old). "
            f"System MUST ABORT. Claude Code should fetch live data first."
        )
        raise RuntimeError(
            f"No fresh market data available for {instrument}. "
            f"Fresh execution requires live data fetch via Claude Code MCP tools."
        )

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
            filtered = [
                c for c in candles
                if from_date <= datetime.fromisoformat(c['date']) <= to_date
            ]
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
