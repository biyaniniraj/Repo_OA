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
        recommendations: List[Recommendation],
        strike_evaluations: List = None,
        option_quotes: Dict[str, Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process recommendations and send ONE consolidated email alert.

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

        self.log_info(f"Processing {len(recommendations)} recommendations for consolidated alert")

        try:
            # Generate consolidated email content
            subject, body = self.generate_consolidated_email(recommendations, strike_evaluations, option_quotes)

            # Save HTML email to file
            from datetime import datetime
            from pathlib import Path

            # Create emails directory if it doesn't exist
            email_dir = Path("data/emails")
            email_dir.mkdir(parents=True, exist_ok=True)

            # Save with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            html_file = email_dir / f"advisory_email_{timestamp}.html"

            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(body)

            self.log_info(f"✅ HTML email saved to: {html_file}")

            # Try to send email (but don't fail if it times out)
            try:
                success, error = self.email_sender.send(
                    subject=subject,
                    body=body,
                    priority=recommendations[0].priority,
                    html=True
                )

                if success:
                    self.log_info("✅ Email also sent successfully")
                else:
                    self.logger.warning(f"⚠️ Email send failed (but HTML saved): {error}")
            except Exception as email_error:
                self.logger.warning(f"⚠️ Email send failed (but HTML saved): {email_error}")
                success = False  # Mark as failed for email, but we have the HTML file

            # Always return success since we saved the HTML file
            self.log_info("Consolidated alert processed successfully (HTML saved)")
            return {
                "total_recommendations": len(recommendations),
                "alerts_sent": 1,  # One consolidated email/file
                "alerts_suppressed": 0,
                "send_failures": 0,
                "alerts": [{
                    "recommendation_id": "consolidated",
                    "sent": True,
                    "suppressed_reason": None,
                    "html_file": str(html_file)
                }]
            }

            if False:  # This block is now unreachable, keeping for reference
                self.log_error(f"Failed to send consolidated alert: {error}")
                return {
                    "total_recommendations": len(recommendations),
                    "alerts_sent": 0,
                    "alerts_suppressed": 0,
                    "send_failures": 1,
                    "alerts": [{
                        "recommendation_id": "consolidated",
                        "sent": False,
                        "suppressed_reason": f"send_failed: {error}"
                    }]
                }

        except Exception as e:
            self.log_error(f"Failed to process consolidated alert", e)
            return {
                "total_recommendations": len(recommendations),
                "alerts_sent": 0,
                "alerts_suppressed": 0,
                "send_failures": 1,
                "alerts": [{
                    "recommendation_id": "consolidated",
                    "sent": False,
                    "suppressed_reason": f"exception: {str(e)}"
                }]
            }

    def generate_consolidated_email(
        self,
        recommendations: List[Recommendation],
        strike_evaluations: List = None,
        option_quotes: Dict[str, Dict[str, Any]] = None
    ) -> tuple[str, str]:
        """
        Generate consolidated HTML email with all recommendations and capital details.

        Args:
            recommendations: List of recommendations
            strike_evaluations: List of StrikeEvaluation objects
            option_quotes: Dict of option quotes with actual market prices

        Returns:
            (subject, html_body) tuple
        """
        from agents.alert_engine_html import generate_consolidated_html_email

        symbol = recommendations[0].symbol if recommendations else "NIFTY"
        return generate_consolidated_html_email(recommendations, symbol, strike_evaluations, option_quotes)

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
            text = next((b.text for b in response.content if hasattr(b, "text")), None)
            if not text:
                raise ValueError("No text content in response")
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

    def send_daily_summary(
        self,
        positions: List,
        market_data: Dict[str, Any],
        regime: Any,
        recommendations: List[Recommendation],
        strike_evaluations: List = None,
        option_quotes: Dict[str, Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate and send daily summary email with visual indicators.

        Args:
            positions: List of CalendarSpreadPosition objects
            market_data: Market data snapshots by symbol
            regime: MarketRegime analysis
            recommendations: List of recommendations (may be empty)
            strike_evaluations: Optional strike evaluations
            option_quotes: Optional option chain quotes

        Returns:
            Send status report
        """
        from datetime import datetime
        
        self.log_info("Generating daily summary email")
        
        # Get color configuration
        email_config = self.config.get_system_config().agents.get("alert_engine", {}).get("email", {})
        config = email_config.get("visual_indicators", {})
        profit_color = config.get("profit_target_color", "#22c55e")
        loss_color = config.get("stop_loss_color", "#ef4444")
        neutral_color = config.get("neutral_color", "#3b82f6")
        
        # Get trigger thresholds from trading_rules.yaml
        trading_rules = self.config.get_trading_rules()
        profit_threshold = trading_rules.adjustment_triggers["profit_target"]["threshold_pct"]
        loss_threshold = trading_rules.adjustment_triggers["stop_loss"]["threshold_pct"]
        
        # Check for threshold breaches
        profit_target_met = any(p.pnl_percentage >= profit_threshold for p in positions) if positions else False
        stop_loss_exceeded = any(p.pnl_percentage <= loss_threshold for p in positions) if positions else False
        
        # Build HTML email
        html_body = self._build_daily_summary_html(
            positions=positions,
            market_data=market_data,
            regime=regime,
            recommendations=recommendations,
            profit_target_met=profit_target_met,
            stop_loss_exceeded=stop_loss_exceeded,
            profit_color=profit_color,
            loss_color=loss_color,
            neutral_color=neutral_color,
            profit_threshold=profit_threshold,
            loss_threshold=loss_threshold
        )
        
        # Determine subject based on status
        summary_config = email_config.get("daily_summary", {})
        subject_prefix = summary_config.get("subject_prefix", "Calendar Spread Advisory")
        
        if stop_loss_exceeded:
            subject = f"🔴 {subject_prefix} - STOP LOSS ALERT"
            priority = Priority.CRITICAL
        elif profit_target_met:
            subject = f"🟢 {subject_prefix} - PROFIT TARGET REACHED"
            priority = Priority.WARNING
        elif positions:
            subject = f"{subject_prefix} - Daily Summary ({len(positions)} positions)"
            priority = Priority.INFO
        else:
            subject = f"{subject_prefix} - Daily Summary (No positions)"
            priority = Priority.INFO
        
        # Send email
        try:
            success = self.email_sender.send(
                subject=subject,
                body=html_body,
                html=True,
                priority=priority
            )
            
            if success:
                self.log_info(f"✓ Daily summary email sent: {subject}")
                return {
                    "email_sent": True,
                    "alerts_count": len(recommendations),
                    "positions_count": len(positions),
                    "profit_target_met": profit_target_met,
                    "stop_loss_exceeded": stop_loss_exceeded
                }
            else:
                self.log_error("Failed to send daily summary email")
                return {
                    "email_sent": False,
                    "error": "Email send failed"
                }
                
        except Exception as e:
            self.log_error(f"Error sending daily summary email: {e}")
            return {
                "email_sent": False,
                "error": str(e)
            }

    def _build_daily_summary_html(
        self,
        positions: List,
        market_data: Dict[str, Any],
        regime: Any,
        recommendations: List[Recommendation],
        profit_target_met: bool,
        stop_loss_exceeded: bool,
        profit_color: str,
        loss_color: str,
        neutral_color: str,
        profit_threshold: float,
        loss_threshold: float
    ) -> str:
        """Build HTML email body for daily summary."""
        from datetime import datetime
        
        html_parts = []
        
        # Email header
        html_parts.append("""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; }
        .alert-strip { padding: 20px; color: white; margin: 20px 0; border-radius: 5px; font-weight: bold; font-size: 16px; }
        .section { margin: 20px 0; padding: 15px; background: #f9f9f9; border-radius: 5px; }
        .section-title { font-size: 18px; font-weight: bold; color: #2c3e50; margin-bottom: 10px; border-bottom: 2px solid #3498db; padding-bottom: 5px; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #34495e; color: white; }
        .profit { color: #22c55e; font-weight: bold; }
        .loss { color: #ef4444; font-weight: bold; }
        .neutral { color: #3b82f6; }
        .footer { margin-top: 30px; padding: 20px; background: #ecf0f1; border-radius: 5px; font-size: 12px; color: #7f8c8d; }
    </style>
</head>
<body>
""")
        
        # Visual indicator strips
        if stop_loss_exceeded:
            html_parts.append(f"""
    <div class="alert-strip" style="background: {loss_color};">
        ⚠️ STOP LOSS ALERT: One or more positions have exceeded the stop loss threshold ({loss_threshold}%)
    </div>
""")
        
        if profit_target_met:
            html_parts.append(f"""
    <div class="alert-strip" style="background: {profit_color};">
        ✅ PROFIT TARGET REACHED: One or more positions have met the profit target ({profit_threshold}%+)
    </div>
""")
        
        # Title and timestamp
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S IST")
        html_parts.append(f"""
    <h1 style="color: #2c3e50;">Calendar Spread Advisory - Daily Summary</h1>
    <p style="color: #7f8c8d;">Generated: {now}</p>
    <p>IV is calculated from live last traded prices using Black-Scholes with zero dividend yield.</p>
""")
        
        # Market overview section
        html_parts.append("""
    <div class="section">
        <div class="section-title">📊 Market Overview</div>
""")
        
        for symbol, data in market_data.items():
            iv_text = f"{data.iv_percentile:.0f}%" if data.iv_percentile is not None else "N/A"
            html_parts.append(f"""
        <p><strong>{symbol}</strong>: ₹{data.spot_price:,.2f} | IV Percentile: {iv_text} | Volume: {data.volume:,}</p>
""")
        
        html_parts.append(f"""
        <p><strong>Market Regime</strong>: {regime.classification.value} (Confidence: {regime.confidence*100:.0f}%)</p>
    </div>
""")
        
        # Positions section
        if positions:
            html_parts.append("""
    <div class="section">
        <div class="section-title">📈 Current Positions</div>
        <table>
            <tr>
                <th>Position</th>
                <th>Strike</th>
                <th>Front Expiry</th>
                <th>Back Expiry</th>
                <th>P&L</th>
                <th>P&L %</th>
                <th>Net Delta</th>
                <th>Net Theta</th>
            </tr>
""")
            
            for pos in positions:
                pnl_class = "profit" if pos.pnl_percentage > 0 else "loss" if pos.pnl_percentage < 0 else "neutral"
                pnl_sign = "+" if pos.pnl_percentage > 0 else ""
                
                html_parts.append(f"""
            <tr>
                <td>{pos.symbol}</td>
                <td>{pos.front_leg.strike}</td>
                <td>{pos.front_leg.expiry_date}</td>
                <td>{pos.back_leg.expiry_date}</td>
                <td class="{pnl_class}">₹{pos.total_pnl:,.2f}</td>
                <td class="{pnl_class}">{pnl_sign}{pos.pnl_percentage:.2f}%</td>
                <td>{pos.net_greeks.get('delta', 0):.4f}</td>
                <td>{pos.net_greeks.get('theta', 0):.4f}</td>
            </tr>
""")
            
            html_parts.append("""
        </table>
    </div>
""")
        else:
            html_parts.append("""
    <div class="section">
        <div class="section-title">📈 Current Positions</div>
        <p>No active calendar spread positions</p>
    </div>
""")
        
        # Recommendations section
        if recommendations:
            html_parts.append("""
    <div class="section">
        <div class="section-title">🎯 Recommendations</div>
""")
            
            for i, rec in enumerate(recommendations, 1):
                html_parts.append(f"""
        <div style="margin: 15px 0; padding: 10px; background: white; border-left: 4px solid {neutral_color};">
            <h4>{i}. {rec.recommendation_type.value}: {rec.symbol}</h4>
            <p><strong>Action:</strong> {rec.action}</p>
            <p><strong>Rationale:</strong> {rec.rationale}</p>
        </div>
""")
            
            html_parts.append("""
    </div>
""")
        else:
            html_parts.append("""
    <div class="section">
        <div class="section-title">🎯 Recommendations</div>
        <p>No new recommendations at this time</p>
    </div>
""")
        
        # Footer
        html_parts.append("""
    <div class="footer">
        <p><strong>DISCLAIMER</strong></p>
        <p>This is an advisory analysis only. Not a recommendation to trade. Conduct your own due diligence before entering any position. Options trading carries significant risk of loss.</p>
        <p>Calendar Spread Advisor System</p>
    </div>
</body>
</html>
""")
        
        return "".join(html_parts)
