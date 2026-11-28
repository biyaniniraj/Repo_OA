#!/usr/bin/env python3
"""
Test email configuration for Calendar Spread Advisor.

Usage:
    python3 test_email.py                    # Test connection only
    python3 test_email.py --send            # Test connection and send test email
    python3 test_email.py --advisory        # Send sample advisory email
"""

import sys
import argparse
from datetime import datetime
from utils.email_sender import get_email_sender, test_connection, Priority


def test_connection_only():
    """Test SMTP connection without sending email."""
    print("\n🔧 Testing SMTP Connection...\n")

    if test_connection():
        print("\n✅ Success! Email configuration is working.")
        print("   Ready to send alerts.")
        return True
    else:
        print("\n❌ Failed! Please check your configuration.")
        print("\n📋 Troubleshooting:")
        print("   1. Check config/.env file")
        print("   2. Verify SMTP credentials")
        print("   3. Enable 2FA and generate app password (Gmail)")
        print("   4. See EMAIL_SETUP_GUIDE.md for detailed help")
        return False


def send_test_email():
    """Send a simple test email."""
    print("\n📧 Sending Test Email...\n")

    sender = get_email_sender()

    subject = "Test Alert - Calendar Spread System"
    body = f"""
Calendar Spread Advisor - Test Email
=====================================

This is a test email from your Calendar Spread Advisor system.

If you received this, your email alerts are configured correctly!

Test Details:
-------------
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}
System: Calendar Spread Advisor v1.0.0
Status: Operational
Priority: INFO

Next Steps:
-----------
1. ✅ Email configuration verified
2. 📊 Ready to receive entry recommendations
3. ⚠️ Ready to receive adjustment alerts
4. 🚨 Ready to receive critical notifications

---
You can safely ignore or delete this test message.

For more information, see EMAIL_SETUP_GUIDE.md
"""

    success, error = sender.send(subject, body, Priority.INFO)

    if success:
        print("✅ Test email sent successfully!")
        print(f"\n📬 Check your inbox: {', '.join(sender.to_addresses)}")
        print("\nIf you don't see it:")
        print("   - Check spam folder")
        print("   - Wait a few minutes")
        print("   - Verify ALERT_RECIPIENT in config/.env")
        return True
    else:
        print(f"❌ Failed to send: {error}")
        print("\nSee EMAIL_SETUP_GUIDE.md for troubleshooting")
        return False


def send_advisory_sample():
    """Send a sample calendar spread advisory email."""
    print("\n📊 Sending Sample Advisory Email...\n")

    sender = get_email_sender()

    subject = "NIFTY Calendar Spread Opportunities"
    body = f"""
CALENDAR SPREAD ADVISORY
========================

Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}
NIFTY Spot: 25,607.20
Market Regime: Sideways/Neutral

RECOMMENDED CALENDAR SPREADS (Sample)
--------------------------------------

1. 25600 CALL Calendar Spread (ATM)
   ----------------------------------
   Structure:
   • SELL NIFTY26D0125600CE (expires 2026-12-01)  @ ₹180
   • BUY  NIFTY27J2525600CE (expires 2027-01-25)  @ ₹680

   Metrics:
   • Net Debit: ₹5,500 per lot
   • Max Profit: ₹3,500 (64% ROI)
   • Max Loss: ₹5,500 (net debit)
   • Risk/Reward: 1:0.64

   Rationale:
   ATM position benefits from time decay. Near month decays faster
   (3 days) than far month (58 days). Profit if NIFTY stays near 25,600.

   Entry Conditions:
   ✓ Market in sideways trend
   ✓ IV not elevated (VIX < 20)
   ✓ Good liquidity (OI > 1000)
   ✓ Time to near expiry: 3 days
   ✓ Time to far expiry: 58 days

2. 25800 CALL Calendar Spread (OTM)
   ----------------------------------
   Structure:
   • SELL NIFTY26D0125800CE (expires 2026-12-01)  @ ₹120
   • BUY  NIFTY27J2525800CE (expires 2027-01-25)  @ ₹520

   Metrics:
   • Net Debit: ₹4,200 per lot
   • Max Profit: ₹2,800 (67% ROI)
   • Max Loss: ₹4,200 (net debit)
   • Risk/Reward: 1:0.67

   Rationale:
   Slightly bullish bias (200 points OTM). Lower cost than ATM.
   Better risk/reward if NIFTY rises slightly to 25,800.

3. 25400 PUT Calendar Spread (OTM)
   ----------------------------------
   Structure:
   • SELL NIFTY26D0125400PE (expires 2026-12-01)  @ ₹100
   • BUY  NIFTY27J2525400PE (expires 2027-01-25)  @ ₹480

   Metrics:
   • Net Debit: ₹3,800 per lot
   • Max Profit: ₹2,500 (66% ROI)
   • Max Loss: ₹3,800 (net debit)
   • Risk/Reward: 1:0.66

   Rationale:
   Bearish protection (200 points below spot). Profits if NIFTY
   stays above 25,400. Hedge against downside.

IMPORTANT REMINDERS
-------------------
• This is an ADVISORY ONLY - not a recommendation to trade
• Conduct your own analysis before entering positions
• Verify liquidity (OI and volume) in both legs
• Check bid-ask spreads before placing orders
• Use limit orders (never market orders)
• Set appropriate stop losses
• Monitor positions daily during market hours

RISK DISCLOSURE
---------------
Options trading involves significant risk. Calendar spreads can
result in total loss of premium paid. Never risk more than you
can afford to lose. Trade at your own risk.

---
Calendar Spread Advisor v1.0.0
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}

This is a SAMPLE email to demonstrate the advisory format.
"""

    success, error = sender.send(subject, body, Priority.INFO)

    if success:
        print("✅ Sample advisory email sent successfully!")
        print(f"\n📬 Check your inbox: {', '.join(sender.to_addresses)}")
        print("\nThis demonstrates how real advisory emails will look.")
        return True
    else:
        print(f"❌ Failed to send: {error}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Test email configuration for Calendar Spread Advisor',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 test_email.py                # Test connection only
  python3 test_email.py --send         # Send test email
  python3 test_email.py --advisory     # Send sample advisory

For setup help, see: EMAIL_SETUP_GUIDE.md
        """
    )

    parser.add_argument(
        '--send',
        action='store_true',
        help='Send a test email after connection test'
    )

    parser.add_argument(
        '--advisory',
        action='store_true',
        help='Send a sample advisory email'
    )

    args = parser.parse_args()

    print("=" * 60)
    print("Calendar Spread Advisor - Email Configuration Test")
    print("=" * 60)

    # Always test connection first
    if not test_connection_only():
        return 1

    # Send test email if requested
    if args.send:
        print()
        if not send_test_email():
            return 1

    # Send advisory sample if requested
    if args.advisory:
        print()
        if not send_advisory_sample():
            return 1

    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)
    print("\n📚 Next steps:")
    print("   1. Check your inbox for test emails")
    print("   2. Add alerts@yourdomain.com to contacts (avoid spam)")
    print("   3. Review EMAIL_SETUP_GUIDE.md for more options")
    print("   4. Ready to receive real trading alerts!")
    print()

    return 0


if __name__ == '__main__':
    sys.exit(main())
