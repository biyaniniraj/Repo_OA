# Email Alert Setup Guide

**Last Updated**: 2026-11-28  
**Status**: Ready to Configure

---

## Overview

The Calendar Spread Advisor sends email alerts for:
- 📊 Entry recommendations (when no positions exist)
- ⚠️ Adjustment triggers (profit target, stop loss, spot movement, IV spike)
- 🚨 System errors and critical events

---

## Quick Setup (5 Minutes)

### Step 1: Get Gmail App Password

1. Go to https://myaccount.google.com/apppasswords
2. Sign in to your Gmail account
3. App name: `Calendar Spread Advisor`
4. Click "Create"
5. Copy the 16-character password (e.g., `xxxx xxxx xxxx xxxx`)

**Note**: Remove spaces when using it: `xxxxxxxxxxxxxxxx`

### Step 2: Configure Environment Variables

Edit `config/.env`:

```bash
# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password_here  # 16-character password from Step 1
ALERT_RECIPIENT=your_trading_email@gmail.com  # Where to receive alerts
```

### Step 3: Test Connection

```bash
# In Claude Code conversation:
"Test email connection and send a test alert"

# Or via Python:
python3 -c "from utils.email_sender import test_connection; test_connection()"
```

Expected output:
```
✅ SMTP connection successful
```

---

## Configuration Options

### Using Gmail (Recommended)

```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yourname@gmail.com
SMTP_PASSWORD=your_16_char_app_password
ALERT_RECIPIENT=yourname@gmail.com
```

**Pros**:
- Free
- Reliable
- Easy setup
- 500 emails/day limit

**Setup**:
1. Enable 2-factor authentication in Gmail
2. Generate app password
3. Use app password (not regular password)

### Using SendGrid

```bash
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey  # Literally "apikey"
SMTP_PASSWORD=your_sendgrid_api_key
ALERT_RECIPIENT=yourname@gmail.com
```

**Pros**:
- 100 emails/day free
- Better deliverability
- Detailed analytics

**Setup**:
1. Sign up at https://sendgrid.com
2. Create API key
3. Use "apikey" as username
4. Use API key as password

### Using Custom SMTP

```bash
SMTP_HOST=mail.yourdomain.com
SMTP_PORT=587
SMTP_USER=alerts@yourdomain.com
SMTP_PASSWORD=your_smtp_password
ALERT_RECIPIENT=yourname@gmail.com
```

---

## Alert Types

### 1. Entry Recommendations (INFO Priority)

**Triggered**: When no positions exist and market conditions favorable

**Subject**: `[INFO] 📊 NIFTY Calendar Spread Opportunities`

**Content**:
```
CALENDAR SPREAD ADVISORY
========================

Date: 2026-11-28 10:30 IST
NIFTY Spot: 25,607.20

RECOMMENDED SPREADS
-------------------

1. 25600 CALL Calendar Spread
   Near: SELL NIFTY26D0125600CE (expires 2026-12-01)
   Far:  BUY  NIFTY27J2525600CE (expires 2027-01-25)
   
   Entry: ₹5,500 net debit
   Max Profit: ₹3,500 (64% ROI)
   Max Loss: ₹5,500 (net debit)
   
   Rationale: ATM spread with favorable time decay...

---
This is an advisory only. Manual review required.
```

### 2. Adjustment Alerts (WARNING Priority)

**Triggered**: When position hits trigger (profit/loss/spot/IV)

**Subject**: `[WARNING] ⚠️ Position Adjustment Required - 25600 CE`

**Content**:
```
POSITION ADJUSTMENT ALERT
=========================

Position: 25600 CALL Calendar Spread
Current P&L: +₹2,275 (+41%)
Trigger: Profit Target (30% threshold)

RECOMMENDATION: Consider closing position
- Near month expires in 2 days
- Captured 41% of max profit
- Further upside limited

---
Review and execute manually if appropriate.
```

### 3. Critical Alerts (CRITICAL Priority)

**Triggered**: Stop loss hit, system errors, authentication failures

**Subject**: `[CRITICAL] 🚨 Stop Loss Triggered - 25800 CE`

**Content**:
```
CRITICAL: STOP LOSS HIT
========================

Position: 25800 CALL Calendar Spread
Current P&L: -₹2,750 (-50%)
Trigger: Stop Loss Threshold

ACTION REQUIRED: Exit position immediately
- Loss has reached maximum tolerance
- Further losses possible
- Close both legs ASAP

---
This requires immediate attention!
```

---

## Email Features

### Priority Levels

| Priority | Prefix | Icon | Use Case |
|----------|--------|------|----------|
| INFO | `[INFO]` | 📊 | Entry recommendations, daily summaries |
| WARNING | `[WARNING]` | ⚠️ | Adjustment triggers, profit targets |
| CRITICAL | `[CRITICAL]` | 🚨 | Stop losses, system errors |

### Retry Logic

- Automatic retries: 3 attempts
- Delay between retries: 5 seconds
- Exponential backoff on failures
- Skips retry on authentication errors

### Deduplication

Prevents spam by tracking:
- Last alert sent for each position
- Material changes (5% profit, 10% loss, 1% spot)
- Max 5 alerts per position per day

---

## Testing

### Test 1: Connection Test

```python
# test_email_connection.py
from utils.email_sender import test_connection

if test_connection():
    print("Email is configured correctly!")
else:
    print("Please check your SMTP settings")
```

### Test 2: Send Test Alert

```python
# test_send_alert.py
from utils.email_sender import get_email_sender, Priority

sender = get_email_sender()

subject = "Test Alert - Calendar Spread System"
body = """
This is a test email from your Calendar Spread Advisor system.

If you received this, your email alerts are working correctly!

Test Details:
- System: Calendar Spread Advisor
- Time: 2026-11-28 10:30 IST
- Status: Operational

---
You can safely ignore this test message.
"""

success, error = sender.send(subject, body, Priority.INFO)

if success:
    print("✅ Test alert sent successfully!")
    print("Check your inbox:", sender.to_addresses)
else:
    print(f"❌ Failed to send: {error}")
```

### Test 3: Full Advisory Email

Create this in Claude Code conversation:

```
"Generate a sample calendar spread advisory email and send it to me"
```

---

## Troubleshooting

### Error: "SMTP Authentication Failed"

**Cause**: Wrong password or 2FA not enabled

**Solution**:
1. Enable 2-factor authentication in Gmail
2. Generate new app password
3. Use app password (not regular password)
4. Remove spaces from app password

### Error: "Connection Timeout"

**Cause**: Firewall or network issue

**Solution**:
1. Check internet connection
2. Try port 465 (SSL) instead of 587 (TLS)
3. Check firewall settings
4. Try from different network

### Error: "Recipient Address Rejected"

**Cause**: Invalid recipient email

**Solution**:
1. Check ALERT_RECIPIENT spelling
2. Ensure email format is correct
3. Test with different email address

### No Emails Received

**Check**:
1. Spam folder
2. SMTP settings in `.env`
3. Email logs in `logs/` directory
4. Run connection test
5. Check Gmail daily limit (500/day)

---

## Security Best Practices

### DO ✅
- Use app passwords (not regular passwords)
- Enable 2-factor authentication
- Keep `.env` file in `.gitignore`
- Use environment variables
- Rotate passwords regularly

### DON'T ❌
- Hardcode passwords in code
- Commit `.env` to git
- Use regular Gmail password
- Share SMTP credentials
- Send credentials in emails

---

## Advanced Configuration

### Multiple Recipients

Edit `config/settings.yaml` or use comma-separated in `.env`:

```bash
ALERT_RECIPIENT=trader1@gmail.com,trader2@gmail.com,team@company.com
```

### HTML Emails

The system supports HTML emails:

```python
from utils.email_sender import get_email_sender, Priority

sender = get_email_sender()

html_body = """
<html>
<body>
  <h2>Calendar Spread Advisory</h2>
  <p>NIFTY Spot: <strong>25,607.20</strong></p>
  <table border="1">
    <tr><th>Strike</th><th>Type</th><th>ROI</th></tr>
    <tr><td>25600</td><td>CALL</td><td>64%</td></tr>
  </table>
</body>
</html>
"""

sender.send("Advisory", html_body, Priority.INFO, html=True)
```

### Custom Priority Subjects

Modify subject prefixes in `utils/email_sender.py`:

```python
prefix = {
    Priority.CRITICAL: "[URGENT] 🔴",
    Priority.WARNING: "[ALERT] 🟡",
    Priority.INFO: "[UPDATE] 🟢"
}[priority]
```

---

## Integration with System

### Entry Signals

When no positions exist, system generates entry recommendations and sends INFO priority email.

**Flow**:
1. Market research agent analyzes regime
2. Strategy advisor finds opportunities
3. Alert engine formats recommendations
4. Email sent with 0-3 suggestions

### Position Monitoring

System monitors positions every 15 minutes (or on-demand).

**Flow**:
1. Position monitor fetches positions
2. Calculates P&L and Greeks
3. Checks triggers (profit/loss/spot/IV)
4. If triggered, alert engine formats alert
5. Email sent with WARNING or CRITICAL priority

### Error Alerts

System errors trigger CRITICAL alerts to admin.

**Examples**:
- MCP session expired
- API rate limit exceeded
- Configuration errors
- Network failures

---

## Cost and Limits

### Gmail
- **Free tier**: 500 emails/day
- **Cost**: Free
- **Limits**: Enough for 24/7 monitoring

### SendGrid
- **Free tier**: 100 emails/day
- **Cost**: Free (paid plans available)
- **Limits**: Sufficient for intraday monitoring

### Expected Usage
- Entry checks: ~24/day (market hours, every 15 min)
- Position monitoring: ~24/day
- Adjustment alerts: ~2-5/day (when triggered)
- **Total**: ~50-55 emails/day

---

## Quick Reference

### Environment Variables
```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
ALERT_RECIPIENT=where_to_send@gmail.com
```

### Test Command
```bash
python3 -c "from utils.email_sender import test_connection; test_connection()"
```

### Send Test Email
```python
from utils.email_sender import get_email_sender, Priority
sender = get_email_sender()
sender.send("Test", "Test message", Priority.INFO)
```

---

## Next Steps

1. ✅ Get Gmail app password
2. ✅ Configure `.env` file
3. ✅ Run connection test
4. ✅ Send test alert
5. ✅ Monitor first real alert

**Status**: Ready to configure (5 minutes)

---

**For help**: See `utils/email_sender.py` or ask Claude Code
