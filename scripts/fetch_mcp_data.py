"""
MCP Data Fetcher - Called by Claude Code to fetch fresh market data via MCP.

This script is invoked by Claude Code when Python detects stale cache.
It calls the MCP tools and updates the cache files.
"""

import json
import sys
from pathlib import Path
from datetime import datetime


def fetch_positions():
    """Fetch positions via MCP and cache."""
    # This is a placeholder - Claude Code will call the actual MCP tool
    # and write the results to the cache
    print("Fetching positions via mcp__kite__portfolio...")

    # Return instruction for Claude Code
    return {
        "action": "call_mcp",
        "tool": "mcp__kite__portfolio",
        "arguments": {"mode": "positions"},
        "cache_file": "data/mcp_cache/positions.json",
        "cache_key": "positions"
    }


def fetch_market_data(symbols):
    """Fetch market data via MCP and cache."""
    print(f"Fetching market data for {symbols} via mcp__kite__market...")

    return {
        "action": "call_mcp",
        "tool": "mcp__kite__market",
        "arguments": {
            "mode": "quote",
            "instruments": symbols
        },
        "cache_file": "data/mcp_cache/market_data.json",
        "cache_key": "data"
    }


def fetch_quotes(instruments):
    """Fetch quotes via MCP and cache."""
    print(f"Fetching quotes for {len(instruments)} instruments via mcp__kite__market...")

    return {
        "action": "call_mcp",
        "tool": "mcp__kite__market",
        "arguments": {
            "mode": "quote",
            "instruments": instruments
        },
        "cache_file": "data/mcp_cache/quotes.json",
        "cache_key": "quotes"
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: fetch_mcp_data.py <command> [args...]")
        print("Commands: positions | market_data <symbols> | quotes <instruments>")
        sys.exit(1)

    command = sys.argv[1]

    if command == "positions":
        instruction = fetch_positions()
    elif command == "market_data":
        symbols = sys.argv[2:]
        instruction = fetch_market_data(symbols)
    elif command == "quotes":
        instruments = sys.argv[2:]
        instruction = fetch_quotes(instruments)
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

    # Write instruction for Claude Code
    output_file = Path("data/mcp_cache/fetch_instruction.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w') as f:
        json.dump(instruction, f, indent=2)

    print(f"\n✓ Instruction written to {output_file}")
    print("Claude Code should now execute the MCP call and update the cache.")
