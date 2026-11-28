"""Alert Engine Agent - Email formatting and sending."""

import json
from datetime import date
from typing import List, Dict, Any
from anthropic import Anthropic

from agents.base_agent import BaseAgent
from models.recommendation import Recommendation, RecommendationType
from utils.email_sender import get_email_sender, Priority


class AlertEngineAgent(BaseAgent):
    """Format and send email alerts for recommendations."""

    def __init__(self):
        """Initialize Alert Engine Agent."""
        super().__init__("AlertEngineAgent")

        # Initialize Anthropic client for email formatting
        api_key = self.config.get_anthropic_api_key()
        self.client = Anthropic(api_key=api_key)

        # Get email sender
        self.email_sender = get_email_sender()

    def process_and_send_alerts(
        self,
        recommendations: List[Recommendation]
    ) -> Dict[str, Any]:
        """
        Process recommendations and send email alerts.

        Args:
            recommendations: List of recommendations to alert on

        Returns:
            Send status report
        """
        if not recommendations:
            self.log_info("No recommendations to send")
            return {
                "total_recommendations": 0,
                "alerts_sent": 0,
                "alerts_suppressed": 0,
                "send_failures": 0,
                "alerts": []
            }

        self.log_info(f"Processing {len(recommendations)} recommendations for alerts")

        alerts_sent = 0
        send_failures = 0
        alert_details = []

        for rec in recommendations:
            try:
                # Generate email content
                subject, body = self.generate_email_content(rec)

                # Send email
                success, error = self.email_sender.send(
                    subject=subject,
                    body=body,
                    priority=rec.priority
                )

                if success:
                    alerts_sent += 1
                    alert_details.append({
                        "recommendation_id": rec.symbol,
                        "sent": True,
                        "suppressed_reason": None
                    })
                else:
                    send_failures += 1
                    alert_details.append({
                        "recommendation_id": rec.symbol,
                        "sent": False,
                        "suppressed_reason": f"send_failed: {error}"
                    })

            except Exception as e:
                self.log_error(f"Failed to process alert for {rec.symbol}", e)
                send_failures += 1
                alert_details.append({
                    "recommendation_id": rec.symbol,
                    "sent": False,
                    "suppressed_reason": f"exception: {str(e)}"
                })

        self.log_info(
            "Alert processing complete",
            sent=alerts_sent,
            failed=send_failures
        )

        return {
            "total_recommendations": len(recommendations),
            "alerts_sent": alerts_sent,
            "alerts_suppressed": 0,  # Deduplication in Phase 5
            "send_failures": send_failures,
            "alerts": alert_details
        }

    def generate_email_content(
        self,
        recommendation: Recommendation
    ) -> tuple[str, str]:
        """
        Generate email subject and body for recommendation.

        Args:
            recommendation: Recommendation to format

        Returns:
            (subject, body) tuple
        """
        self.log_debug(f"Generating email for {recommendation.rec_type.value} recommendation")

        # Build prompt for LLM
        prompt = self._build_email_prompt(recommendation)

        # Call LLM
        with self.usage_tracker.track("email_formatting", self.agent_name) as session:
            response = self._call_llm(prompt)
            session.log(
                response.usage.input_tokens,
                response.usage.output_tokens,
                metadata={"rec_type": recommendation.rec_type.value}
            )

        # Parse response
        subject, body = self._parse_email_response(response, recommendation)

        return subject, body

    def _build_email_prompt(self, rec: Recommendation) -> str:
        """Build LLM prompt for email formatting."""
        if rec.rec_type == RecommendationType.ENTRY:
            return self._build_entry_email_prompt(rec)
        else:
            return self._build_adjustment_email_prompt(rec)

    def _build_entry_email_prompt(self, rec: Recommendation) -> str:
        """Build prompt for entry signal email."""
        entry = rec.suggested_entry

        return f"""Generate a professional trading alert email for a calendar spread ENTRY opportunity.

Recommendation Details:
- Symbol: {rec.symbol}
- Action: {rec.action}
- Priority: {rec.priority.value}
- Strike: ₹{entry.strike:,.0f} {entry.option_type.value}
- Front Leg Expiry: {entry.front_expiry} ({(entry.front_expiry - date.today()).days} days)
- Back Leg Expiry: {entry.back_expiry} ({(entry.back_expiry - date.today()).days} days)
- Position Size: {entry.position_size_lots} lot(s)
- Expected Risk/Reward: 1:{entry.expected_risk_reward:.1f}
- Rationale: {rec.rationale}

Format the email with:
1. Subject line: Brief, mentions symbol and opportunity type (without priority prefix)
2. Executive summary (1-2 sentences)
3. Opportunity details (strike, expiries, position size, risk/reward)
4. Entry rationale
5. Market context
6. Footer disclaimer

Style: Professional, concise, actionable. No speculation or fluff.
IMPORTANT: Do NOT include any API keys, passwords, or credentials in the email body.

Respond with JSON:
{{
  "subject": "Subject line here",
  "body": "Email body in plain text with sections"
}}

Respond only with valid JSON."""

    def _build_adjustment_email_prompt(self, rec: Recommendation) -> str:
        """Build prompt for adjustment email."""
        return f"""Generate a professional trading alert email for a position ADJUSTMENT.

Recommendation Details:
- Symbol: {rec.symbol}
- Action: {rec.action}
- Priority: {rec.priority.value}
- Trigger: {rec.trigger or 'Manual review'}
- Rationale: {rec.rationale}

Format as adjustment alert with specific action and reasoning.

Respond with JSON:
{{
  "subject": "Subject line here",
  "body": "Email body in plain text"
}}

Respond only with valid JSON."""

    def _call_llm(self, prompt: str):
        """Call Anthropic API."""
        llm_config = self.get_llm_config()

        response = self.client.messages.create(
            model=llm_config['model'],
            max_tokens=llm_config['max_tokens'],
            temperature=llm_config['temperature'],
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response

    def _parse_email_response(
        self,
        response,
        rec: Recommendation
    ) -> tuple[str, str]:
        """Parse LLM response into subject and body."""
        try:
            text = response.content[0].text
            data = json.loads(text)

            subject = data["subject"]
            body = data["body"]

            # Validate no credentials in body
            if self._contains_credentials(body):
                self.log_error("Email body contains potential credentials, using template")
                return self._generate_template_email(rec)

            return subject, body

        except (json.JSONDecodeError, KeyError) as e:
            self.log_error("Failed to parse email response, using template", e)
            return self._generate_template_email(rec)

    def _contains_credentials(self, text: str) -> bool:
        """Check if text contains potential credentials."""
        sensitive_keywords = [
            "api_key", "api key", "password", "secret", "token",
            "KITE_", "ANTHROPIC_", "SMTP_"
        ]

        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in sensitive_keywords)

    def _generate_template_email(
        self,
        rec: Recommendation
    ) -> tuple[str, str]:
        """Generate fallback template email."""
        if rec.rec_type == RecommendationType.ENTRY:
            entry = rec.suggested_entry
            subject = f"{rec.symbol} Calendar Spread Entry Opportunity"
            body = f"""Dear Trader,

ENTRY SIGNAL: Calendar spread opportunity identified for {rec.symbol}.

OPPORTUNITY DETAILS:
Strike: ₹{entry.strike:,.0f} {entry.option_type.value}
Front Leg: {entry.front_expiry} ({(entry.front_expiry - date.today()).days} days)
Back Leg: {entry.back_expiry} ({(entry.back_expiry - date.today()).days} days)
Position Size: {entry.position_size_lots} lot(s)
Expected Risk/Reward: 1:{entry.expected_risk_reward:.1f}

RATIONALE:
{rec.rationale}

---
This is an advisory alert. Manual review and execution required.
Calendar Spread Advisor System
"""
        else:
            subject = f"{rec.symbol} Position Adjustment"
            body = f"""Dear Trader,

POSITION ALERT: {rec.action} recommended for {rec.symbol}.

RATIONALE:
{rec.rationale}

---
This is an advisory alert. Manual review and execution required.
Calendar Spread Advisor System
"""

        return subject, body
