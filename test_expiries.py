"""Test fetching expiries from Kite MCP."""
from datetime import date
from agents.orchestrator import Orchestrator

# Initialize orchestrator
orchestrator = Orchestrator()

# Test getting available expiries
print("Testing expiry fetching from Kite MCP...")
print("=" * 80)

available_expiries = orchestrator._get_available_expiries("NIFTY")

if available_expiries:
    print(f"\n✅ Found {len(available_expiries)} expiries:")
    for exp in available_expiries[:10]:
        print(f"  - {exp} ({exp.strftime('%A')})")

    # Filter for monthly expiries
    print("\n" + "=" * 80)
    monthly_expiries = orchestrator._filter_monthly_expiries(available_expiries)

    if monthly_expiries:
        print(f"\n✅ Identified {len(monthly_expiries)} monthly expiries:")
        for exp in monthly_expiries:
            days_to_exp = (exp - date.today()).days
            print(f"  - {exp} ({exp.strftime('%A')}) - {days_to_exp} days out")

        # Test selection
        print("\n" + "=" * 80)
        today = date.today()
        front = orchestrator._select_front_leg_expiry(monthly_expiries, today)
        back = orchestrator._select_back_leg_expiry(monthly_expiries, today)

        if front:
            print(f"\n✅ Front leg selected: {front} ({(front - today).days} days)")
        else:
            print("\n❌ No suitable front leg found (need 15-30 days)")

        if back:
            print(f"✅ Back leg selected: {back} ({(back - today).days} days)")
        else:
            print("❌ No suitable back leg found (need 31-65 days)")
    else:
        print("\n❌ No monthly expiries identified")
else:
    print("\n❌ No expiries available - check if Kite MCP is running and cache is populated")
