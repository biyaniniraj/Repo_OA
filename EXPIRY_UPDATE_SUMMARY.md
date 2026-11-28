# Expiry Constraint Update Summary

**Date**: 2026-11-28  
**Change**: Near expiry constraint updated from 1-30 days to 15-30 days

---

## What Changed

### Front Leg (Near Month) Expiry
- **Before**: 1-30 days to expiry
- **After**: 15-30 days to expiry
- **Reason**: Focus on options with 2-4 weeks until expiry for optimal time decay

### Back Leg (Far Month) Expiry
- **Unchanged**: 31-65 days to expiry

---

## Files Updated (3 files)

### 1. Configuration (Primary)
✅ **`config/trading_rules.yaml`**
```yaml
entry_criteria:
  front_leg:
    min_days_to_expiry: 15  # Changed from 1
    max_days_to_expiry: 30
```

### 2. Constitution
✅ **`.specify/memory/constitution.md`**
- Updated Position Management Rules section
- Changed from "1-30 days" to "15-30 days"

### 3. Specification
✅ **`specs/001-calendar-spread-advisor/spec.md`**
- Updated acceptance criteria
- Updated entry recommendation definition
- Updated assumptions section

---

## Impact

### System Behavior
- ✅ System will now only recommend calendar spreads with near month expiring in 15-30 days
- ✅ Options expiring in < 15 days will be ignored for new entries
- ✅ Existing code reads from `trading_rules.yaml` - no code changes needed

### Trading Strategy
**Benefits of 15-30 day range:**
- Better time decay profile (not too close, not too far)
- Avoids last week volatility and gamma risk
- Avoids very near expiries with unpredictable behavior
- Still captures meaningful theta decay
- More time to manage position if needed

**Trade-off:**
- Fewer entry opportunities (narrower window)
- May miss some very short-term spreads

---

## Configuration Source

All timing rules are centralized in **one place**:

```
config/trading_rules.yaml
```

To adjust in future, simply edit this file:
```yaml
entry_criteria:
  front_leg:
    min_days_to_expiry: 15  # Adjust this
    max_days_to_expiry: 30   # And/or this
  back_leg:
    min_days_to_expiry: 31
    max_days_to_expiry: 65
```

No code changes required - agents read from this config file.

---

## Verification

### Test the new constraint:

```python
# In Claude Code conversation:
"Analyze NIFTY calendar spreads and show me only options 
with front leg expiring in 15-30 days"
```

Expected behavior:
- System will filter option chains
- Only show expiries 15-30 days out for near month
- Far month remains 31-65 days out

---

## Example

**NIFTY Calendar Spread (Compliant):**
- Near month: Dec 26, 2026 (18 days) ✅
- Far month: Jan 25, 2027 (58 days) ✅

**NIFTY Calendar Spread (Non-compliant):**
- Near month: Dec 05, 2026 (7 days) ❌ Too close
- Far month: Jan 25, 2027 (58 days) ✅

---

## Rollback

If needed, revert to 1-30 days by editing `config/trading_rules.yaml`:

```yaml
front_leg:
  min_days_to_expiry: 1  # Back to original
  max_days_to_expiry: 30
```

---

**Status**: ✅ Complete  
**Effective**: Immediately  
**Code Changes**: None required (config-driven)
