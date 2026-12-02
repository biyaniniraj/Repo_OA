#!/usr/bin/env python3
"""
Run calendar spread analysis with fresh market data.

This script should be invoked BY CLAUDE CODE, not directly.
Claude Code will:
1. Fetch fresh market data via MCP tools
2. Cache it
3. Then run this script

This ensures Python always works with fresh data.
"""

import sys
import subprocess
from pathlib import Path

def main():
    print("=" * 80)
    print("⚠️  WARNING: This script should be run BY CLAUDE CODE")
    print("=" * 80)
    print()
    print("Proper workflow:")
    print("1. Claude Code fetches fresh market data via MCP")
    print("2. Claude Code caches the data")
    print("3. Claude Code runs main.py")
    print()
    print("If you're seeing this, you ran the script directly!")
    print("Instead, ask Claude Code to 'run the calendar spread analysis'")
    print()
    print("=" * 80)

    # For now, just run main.py with a warning
    print("\n⚠️  Proceeding anyway - but data may be stale!\n")

    result = subprocess.run([sys.executable, "main.py"], cwd=Path(__file__).parent)
    return result.returncode

if __name__ == "__main__":
    sys.exit(main())
