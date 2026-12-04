#!/usr/bin/env python3
"""Validate assistant-fetched Kite data and run with isolated cache and output."""

import argparse
import json
import logging
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.orchestrator import Orchestrator
from utils.config_loader import get_config
from utils.kite_mcp_client import KiteMCPClient, require_fresh_timestamp


def positive_number(value):
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value > 0
    )


def prepare_cache(bundle, cache_dir):
    """Validate a complete fetch bundle and populate a new per-run cache."""
    require_fresh_timestamp(bundle.get("fetched_at"), "Fetch")
    if bundle.get("positions_complete") is not True:
        raise ValueError("Positions pagination must be complete")
    positions = bundle.get("positions")
    if not isinstance(positions, list) or any(
        not isinstance(p, dict) or p.get("view") not in (None, "net") for p in positions
    ):
        raise ValueError("Positions must contain only net position rows")

    market_data = bundle.get("market_data")
    historical = bundle.get("historical")
    chains = bundle.get("option_chains")
    quotes = bundle.get("quotes")
    if not all(isinstance(item, dict) for item in (market_data, historical, chains, quotes)):
        raise ValueError("market_data, historical, option_chains and quotes must be objects")

    config = get_config()
    symbols = config.get_trading_rules().symbols["primary"]
    instrument_map = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK"}
    for symbol in symbols:
        if symbol not in instrument_map:
            raise ValueError(f"No supported market instrument mapping for {symbol}")
        instrument = instrument_map[symbol]
        spot = market_data.get(instrument)
        if not isinstance(spot, dict) or not positive_number(spot.get("last_price")):
            raise ValueError(f"Missing live spot price for {instrument}")
        require_fresh_timestamp(spot.get("timestamp"), instrument)
        candles = historical.get(instrument)
        if not isinstance(candles, list) or not candles:
            raise ValueError(f"Missing historical candles for {instrument}")
        chain = chains.get(symbol)
        if not isinstance(chain, dict) or not chain.get("expiries"):
            raise ValueError(f"Missing available expiries for {symbol}")

    for instrument, quote in quotes.items():
        if not isinstance(quote, dict):
            raise ValueError(f"Invalid quote for {instrument}")
        require_fresh_timestamp(quote.get("timestamp"), instrument)
        require_fresh_timestamp(quote.get("last_trade_time"), f"{instrument} last trade")
        for field in ("last_price", "oi", "volume"):
            if not positive_number(quote.get(field)):
                raise ValueError(f"Missing or invalid {field} in live option quote for {instrument}")

    timestamp = bundle["fetched_at"]

    def write_cache(name, key, value):
        (cache_dir / name).write_text(
            json.dumps({"timestamp": timestamp, key: value}, allow_nan=False),
            encoding="utf-8",
        )

    write_cache("market_data.json", "data", market_data)
    write_cache("positions.json", "positions", positions)
    write_cache("quotes.json", "quotes", quotes)
    for symbol in symbols:
        instrument = instrument_map[symbol]
        write_cache(f"historical_{instrument}_day.json", "candles", historical[instrument])
        write_cache(f"option_chain_{symbol}_nearest.json", "data", chains[symbol])

    client = KiteMCPClient()
    client.cache_dir = cache_dir
    orchestrator = Orchestrator.__new__(Orchestrator)
    orchestrator.logger = logging.getLogger(__name__)
    orchestrator.config = config
    orchestrator.kite_client = client
    for symbol in symbols:
        if not orchestrator._fetch_historical_data(symbol):
            raise ValueError(f"No usable historical candles for {symbol}")
        option_chain, _, _, _ = orchestrator._fetch_options_chain(symbol)
        if not option_chain:
            raise ValueError(f"Missing complete live option chain for {symbol}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON bundle fetched in this execution")
    parser.add_argument("--output-dir", required=True, help="New directory for generated outputs")
    args = parser.parse_args()
    output_dir = Path(args.output_dir).resolve()
    if output_dir.exists():
        parser.error("output directory must not already exist")
    try:
        with open(args.input, encoding="utf-8") as source:
            bundle = json.load(source)
        if not isinstance(bundle, dict):
            raise ValueError("Input bundle must be an object")
        with tempfile.TemporaryDirectory(prefix="advisor-cache-") as directory:
            cache_dir = Path(directory)
            prepare_cache(bundle, cache_dir)
            output_dir.mkdir(parents=True, exist_ok=False)
            env = os.environ.copy()
            env["KITE_MCP_CACHE_DIR"] = str(cache_dir)
            env["ADVISOR_OUTPUT_DIR"] = str(output_dir)
            return subprocess.run(
                [sys.executable, str(ROOT / "main.py")], cwd=ROOT, env=env, check=False
            ).returncode
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        print(f"Data preparation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
