"""Quick test to check if Gmail SMTP is accessible."""
import smtplib
from utils.config_loader import get_config

config = get_config()
smtp_config = config.get_smtp_config()

print(f"Testing connection to {smtp_config['host']}:{smtp_config['port']}...")

try:
    with smtplib.SMTP(smtp_config['host'], smtp_config['port'], timeout=30) as server:
        print("✅ Connected to SMTP server")
        server.starttls()
        print("✅ TLS started")
        server.login(smtp_config['username'], smtp_config['password'])
        print("✅ Authentication successful")
        print("\n🎉 Gmail SMTP is working! Rate limit has cleared.")
except smtplib.SMTPAuthenticationError as e:
    print(f"❌ Authentication failed: {e}")
    print("   Check your Gmail App Password")
except Exception as e:
    print(f"❌ Connection failed: {e}")
    print("   Gmail is still rate limiting or network issue")
