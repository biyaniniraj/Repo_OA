# Email Alerts - Quick Start (5 Minutes)

**Goal**: Set up email alerts to receive calendar spread recommendations and position alerts.

---

## Step 1: Get Gmail App Password (2 minutes)

1. Go to: https://myaccount.google.com/apppasswords
2. Sign in to Gmail
3. Create app password for "Calendar Spread Advisor"
4. Copy the 16-character password
5. Remove spaces: `xxxx xxxx xxxx xxxx` → `xxxxxxxxxxxxxxxx`

**Note**: You need 2-factor authentication enabled first.

---

## Step 2: Configure Email (1 minute)

Edit `config/.env`:

```bash
# Email Configuration  
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yourname@gmail.com
SMTP_PASSWORD=xxxxxxxxxxxxxxxx  # Your 16-char app password
ALERT_RECIPIENT=yourname@gmail.com  # Where to receive alerts
```

---

## Step 3: Test (2 minutes)

```bash
# Test connection
python3 test_email.py

# Send test email
python3 test_email.py --send

# Send sample advisory
python3 test_email.py --advisory
```

Expected:
```
✅ SMTP connection successful
✅ Test email sent successfully!
📬 Check your inbox: yourname@gmail.com
```

---

## Done! ✅

You'll now receive:
- 📊 Entry recommendations (when opportunities arise)
- ⚠️ Adjustment alerts (when positions hit triggers)
- 🚨 Critical notifications (stop losses, errors)

---

## What You'll Receive

### Entry Recommendations
```
Subject: [INFO] 📊 NIFTY Calendar Spread Opportunities

CALENDAR SPREAD ADVISORY
========================
Date: 2026-11-28 10:30 IST
NIFTY Spot: 25,607.20

RECOMMENDED SPREADS
-------------------
1. 25600 CALL Calendar Spread
   Near: SELL NIFTY26D0125600CE
   Far:  BUY  NIFTY27J2525600CE
   ...
```

### Adjustment Alerts
```
Subject: [WARNING] ⚠️ Position Adjustment Required

POSITION ADJUSTMENT ALERT
=========================
Position: 25600 CALL Calendar
Current P&L: +₹2,275 (+41%)
Trigger: Profit Target (30%)

RECOMMENDATION: Consider closing
...
```

### Critical Alerts
```
Subject: [CRITICAL] 🚨 Stop Loss Triggered

CRITICAL: STOP LOSS HIT
========================
Position: 25800 CALL Calendar
Current P&L: -₹2,750 (-50%)

ACTION REQUIRED: Exit immediately
...
```

---

## Troubleshooting

**❌ SMTP Authentication Failed**
- Enable 2-factor authentication in Gmail
- Generate new app password
- Use app password (not regular password)

**❌ Connection Timeout**
- Check internet connection
- Verify SMTP_HOST and SMTP_PORT
- Try different network

**📧 No Email Received**
- Check spam folder
- Verify ALERT_RECIPIENT email
- Wait a few minutes
- Run `python3 test_email.py` again

---

## Need More Help?

See `EMAIL_SETUP_GUIDE.md` for:
- Alternative SMTP providers (SendGrid, etc.)
- HTML email templates
- Multiple recipients
- Advanced configuration
- Security best practices

---

**Status**: Ready in 5 minutes! ✅
