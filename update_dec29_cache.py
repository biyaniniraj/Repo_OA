"""Update cache with all Dec 29 quotes."""
import json
from datetime import datetime

# All Dec 29 quotes with live prices
dec_29_quotes = {
    "NFO:NIFTY26DEC25400CE": {"last_price": 587.6, "volume": 127205, "oi": 430105, "instrument_token": 16388866, "timestamp": "2026-12-02T11:46:29+05:30"},
    "NFO:NIFTY26DEC25500CE": {"last_price": 526.15, "volume": 1672190, "oi": 3858725, "instrument_token": 14163970, "timestamp": "2026-12-02T11:46:58+05:30"},
    "NFO:NIFTY26DEC25600CE": {"last_price": 466.75, "volume": 873015, "oi": 1165970, "instrument_token": 16394242, "timestamp": "2026-12-02T11:47:04+05:30"},
    "NFO:NIFTY26DEC25700CE": {"last_price": 409.65, "volume": 1818050, "oi": 1497405, "instrument_token": 16399874, "timestamp": "2026-12-02T11:46:56+05:30"},
    "NFO:NIFTY26DEC25800CE": {"last_price": 558.3, "volume": 0, "oi": 1927055, "instrument_token": 16401666, "timestamp": "2026-12-01T15:39:53+05:30"},
    "NFO:NIFTY26DEC25900CE": {"last_price": 499.3, "volume": 0, "oi": 804635, "instrument_token": 16409346, "timestamp": "2026-12-01T15:39:55+05:30"},
    "NFO:NIFTY26DEC26000CE": {"last_price": 439.1, "volume": 0, "oi": 6554680, "instrument_token": 18305282, "timestamp": "2026-12-01T15:39:59+05:30"},
    "NFO:NIFTY26DEC26100CE": {"last_price": 235.7, "volume": 526305, "oi": 1081795, "instrument_token": 16415490, "timestamp": "2026-12-02T11:46:56+05:30"},
    "NFO:NIFTY26DEC26200CE": {"last_price": 200.4, "volume": 771810, "oi": 1474330, "instrument_token": 16416514, "timestamp": "2026-12-02T11:46:26+05:30"},
    "NFO:NIFTY26DEC26300CE": {"last_price": 170.25, "volume": 1185600, "oi": 993980, "instrument_token": 16423170, "timestamp": "2026-12-02T11:46:59+05:30"},
    "NFO:NIFTY26DEC26400CE": {"last_price": 144.55, "volume": 771550, "oi": 635635, "instrument_token": 16424194, "timestamp": "2026-12-02T11:46:58+05:30"}
}

# Read existing cache
with open("data/mcp_cache/quotes.json", "r") as f:
    cache_data = json.load(f)

# Update with all Dec 29 quotes
cache_data['quotes'].update(dec_29_quotes)
cache_data['timestamp'] = datetime.now().isoformat()

# Save back
with open("data/mcp_cache/quotes.json", "w") as f:
    json.dump(cache_data, f, indent=2)

print(f"✅ Updated cache with {len(dec_29_quotes)} Dec 29 quotes")
print(f"   Total quotes in cache: {len(cache_data['quotes'])}")
print(f"\n📊 Dec 29 price range:")
prices = [(k.split('DEC')[1][:5], v['last_price']) for k, v in dec_29_quotes.items()]
for strike, price in sorted(prices):
    print(f"   {strike}: ₹{price}")
