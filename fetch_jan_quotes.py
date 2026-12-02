"""Fetch quotes for January 2027 monthly expiry and add to cache."""
import json
from datetime import date
from utils.kite_mcp_client import KiteMCPClient

# Initialize client
client = KiteMCPClient()

# Calculate strikes around ATM
spot = 25886.85
atm_strike = round(spot / 50) * 50

# Generate strikes (ATM ± 500 in 100-point steps)
strikes = []
for offset in range(-500, 501, 100):
    strike = int(atm_strike + offset)
    strikes.append(strike)

# Build instrument symbols for Jan 28 monthly expiry
jan_28_symbols = []
for strike in strikes:
    for opt_type in ['CE', 'PE']:
        symbol = f"NFO:NIFTY27JAN{strike}{opt_type}"
        jan_28_symbols.append(symbol)

print(f"Fetching {len(jan_28_symbols)} quotes for Jan 28 monthly expiry...")
print(f"Strikes: {strikes}")
print(f"Sample symbols: {jan_28_symbols[:5]}")

# Fetch quotes
result = client.get_quote(jan_28_symbols)

if result:
    print(f"\n✅ Successfully fetched {len(result)} quotes")

    # Read existing cache
    cache_file = "data/mcp_cache/quotes.json"
    with open(cache_file, 'r') as f:
        cache_data = json.load(f)

    # Add new quotes
    cache_data['quotes'].update(result)
    cache_data['timestamp'] = date.today().isoformat() + "T" + "06:00:00"

    # Save back
    with open(cache_file, 'w') as f:
        json.dump(cache_data, f, indent=2)

    print(f"✅ Updated cache with {len(result)} new quotes")
    print(f"   Total quotes in cache: {len(cache_data['quotes'])}")
else:
    print("❌ Failed to fetch quotes")
