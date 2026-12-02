"""Email sender with SMTP support and retry logic."""

import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List
from enum import Enum
import logging

from utils.config_loader import get_config


class Priority(Enum):
    """Alert priority levels."""
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"


class EmailSender:
    """Send email alerts via SMTP with retry logic."""

    def __init__(self):
        """Initialize email sender with SMTP configuration."""
        config = get_config()
        smtp_config = config.get_smtp_config()

        self.host = smtp_config["host"]
        self.port = smtp_config["port"]
        self.username = smtp_config["username"]
        self.password = smtp_config["password"]
        self.from_address = smtp_config["from_address"]
        self.to_addresses = smtp_config["to_addresses"]

        # Get system config for retry settings
        system_config = config.get_system_config()
        alert_config = system_config.agents.get("alert_engine", {})
        email_config = alert_config.get("email", {})

        self.max_retries = email_config.get("max_retries", 3)
        self.retry_delay = email_config.get("retry_delay_seconds", 5)

        # Track last send time to avoid Gmail rate limiting
        self._last_send_time = 0

        self.logger = logging.getLogger(__name__)

    def send(
        self,
        subject: str,
        body: str,
        priority: Priority = Priority.INFO,
        html: bool = False
    ) -> tuple[bool, Optional[str]]:
        """
        Send email with retry logic.

        Args:
            subject: Email subject (without priority prefix)
            body: Email body content
            priority: Alert priority level
            html: Whether body is HTML (default: plain text)

        Returns:
            (success, error_message) tuple
        """
        # Add priority prefix to subject
        prefix = {
            Priority.CRITICAL: "[CRITICAL] 🚨",
            Priority.WARNING: "[WARNING] ⚠️",
            Priority.INFO: "[INFO] 📊"
        }[priority]

        full_subject = f"{prefix} {subject}"

        # Rate limiting: Ensure at least 10 seconds between emails to avoid Gmail throttling
        import time
        current_time = time.time()
        time_since_last_send = current_time - self._last_send_time
        if time_since_last_send < 10:
            wait_time = 10 - time_since_last_send
            self.logger.info(f"Rate limiting: waiting {wait_time:.1f}s before sending email")
            time.sleep(wait_time)

        for attempt in range(self.max_retries):
            try:
                result = self._attempt_send(full_subject, body, html)
                self._last_send_time = time.time()  # Update last send time on success
                return result
            except smtplib.SMTPAuthenticationError as e:
                # Auth errors won't be fixed by retrying
                error_msg = f"SMTP authentication failed: {e}"
                self.logger.critical(error_msg)
                return (False, error_msg)
            except Exception as e:
                self.logger.warning(
                    f"Email send attempt {attempt + 1}/{self.max_retries} failed: {e}"
                )

                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    error_msg = f"Email send failed after {self.max_retries} attempts: {e}"
                    self.logger.error(error_msg)
                    return (False, error_msg)

        return (False, "Max retries exceeded")

    def _attempt_send(
        self,
        subject: str,
        body: str,
        html: bool
    ) -> tuple[bool, Optional[str]]:
        """Single email send attempt."""
        if html:
            # Create multipart message for HTML
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.from_address
            msg['To'] = ', '.join(self.to_addresses)

            # Attach HTML part
            html_part = MIMEText(body, 'html', 'utf-8')
            msg.attach(html_part)
        else:
            # Plain text message
            msg = MIMEText(body, 'plain')
            msg['Subject'] = subject
            msg['From'] = self.from_address
            msg['To'] = ', '.join(self.to_addresses)

        # Send via SMTP (increased timeout for Gmail rate limiting scenarios)
        with smtplib.SMTP(self.host, self.port, timeout=30) as server:
            server.starttls()
            server.login(self.username, self.password)
            server.send_message(msg)

        self.logger.info(f"Email sent successfully: {subject}")
        return (True, None)

    def test_connection(self) -> tuple[bool, Optional[str]]:
        """
        Test SMTP connection and authentication.

        Returns:
            (success, error_message) tuple
        """
        try:
            with smtplib.SMTP(self.host, self.port, timeout=10) as server:
                server.starttls()
                server.login(self.username, self.password)

            self.logger.info("SMTP connection test successful")
            return (True, None)
        except smtplib.SMTPAuthenticationError as e:
            error_msg = f"SMTP authentication failed: {e}"
            self.logger.error(error_msg)
            return (False, error_msg)
        except Exception as e:
            error_msg = f"SMTP connection failed: {e}"
            self.logger.error(error_msg)
            return (False, error_msg)


# Global instance
_email_sender: Optional[EmailSender] = None


def get_email_sender() -> EmailSender:
    """Get global email sender instance."""
    global _email_sender
    if _email_sender is None:
        _email_sender = EmailSender()
    return _email_sender


def test_connection() -> bool:
    """Test email connection (for CLI usage)."""
    sender = get_email_sender()
    success, error = sender.test_connection()

    if success:
        print("✅ SMTP connection successful")
    else:
        print(f"❌ SMTP connection failed: {error}")

    return success
