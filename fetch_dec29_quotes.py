"""Fetch Dec 29 monthly expiry quotes and update cache."""
import json
from datetime import datetime

# Strikes around ATM (25886)
strikes = [25400, 25500, 25600, 25700, 25800, 25900, 26000, 26100, 26200, 26300, 26400]

# Build Dec 29 monthly symbol list
dec_29_symbols = [f"NFO:NIFTY26DEC{strike}CE" for strike in strikes]

print(f"Need to fetch {len(dec_29_symbols)} quotes for Dec 29 monthly expiry")
print("Sample symbols:", dec_29_symbols[:3])

# Manually add the quotes we just fetched from Kite
dec_29_quotes = {
    "NFO:NIFTY26DEC25800CE": {"last_price": 558.3, "volume": 0, "oi": 1927055, "instrument_token": 16401666, "timestamp": "2026-12-01T15:39:53+05:30"},
    "NFO:NIFTY26DEC25900CE": {"last_price": 499.3, "volume": 0, "oi": 804635, "instrument_token": 16409346, "timestamp": "2026-12-01T15:39:55+05:30"},
    "NFO:NIFTY26DEC26000CE": {"last_price": 439.1, "volume": 0, "oi": 6554680, "instrument_token": 18305282, "timestamp": "2026-12-01T15:39:59+05:30"}
}

# Read existing cache
with open("data/mcp_cache/quotes.json", "r") as f:
    cache_data = json.load(f)

# Add Dec 29 quotes
cache_data['quotes'].update(dec_29_quotes)
cache_data['timestamp'] = datetime.now().isoformat()

# Save back
with open("data/mcp_cache/quotes.json", "w") as f:
    json.dump(cache_data, f, indent=2)

print(f"\n✅ Added {len(dec_29_quotes)} Dec 29 quotes to cache")
print(f"   Total quotes in cache: {len(cache_data['quotes'])}")
