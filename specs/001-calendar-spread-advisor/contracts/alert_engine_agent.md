# Alert Engine Agent Contract

**Agent**: Alert Engine Agent  
**Responsibility**: Deduplicate, format, and send email alerts  
**Type**: Hybrid (LLM for formatting, deterministic for deduplication)  
**Priority**: High (runs every session)

---

## Interface

### Method: `process_and_send_alerts`

**Inputs**:
```python
def process_and_send_alerts(
    recommendations: List[Recommendation]
) -> Dict[str, Any]  # Send status report
```

**Outputs**:
```python
{
    "total_recommendations": int,
    "alerts_sent": int,
    "alerts_suppressed": int,
    "send_failures": int,
    "alerts": [
        {
            "recommendation_id": str,
            "sent": bool,
            "suppressed_reason": Optional[str],
            "email_message_id": Optional[str]
        }
    ]
}
```

**Behavior**:
1. For each recommendation:
   - Calculate content hash for deduplication
   - Check against `state/last_alerts.json`
   - If duplicate within same day → suppress
   - If material change detected → allow
2. For non-duplicate recommendations:
   - Generate email content (LLM for natural language)
   - Format email with priority-based subject
   - Send via SMTP
   - Record in alert history
3. At end of day (3:30 PM IST):
   - Purge all alerts from history
   - Reset for next trading day

**Success Criteria**:
- Prevent >95% of duplicate alerts (SC-004)
- Emails include all required fields (FR-014)
- No credentials in email body (FR-015)
- Execution time <5 seconds total
- 100% email delivery (or logged failure)

---

## Deduplication Logic

```python
def should_send_alert(
    recommendation: Recommendation,
    alert_history: List[AlertRecord]
) -> Tuple[bool, Optional[str]]:
    """
    Returns: (should_send, suppression_reason)
    """
    content_hash = calculate_content_hash(recommendation)
    today = date.today()
    
    # Check all alerts from today
    for historical_alert in alert_history:
        if historical_alert.purge_date != today:
            continue  # Different day, ignore
        
        # Exact match = duplicate
        if historical_alert.content_hash == content_hash:
            return (False, "exact_duplicate_today")
        
        # Same position + alert type = check material change
        if (historical_alert.position_id == recommendation.position_ref and
            historical_alert.alert_type == recommendation.trigger):
            
            if not is_material_change(historical_alert, recommendation):
                return (False, "not_material_change")
    
    # Different alert type for same position = always send
    return (True, None)


def is_material_change(old: AlertRecord, new: Recommendation) -> bool:
    """Material change thresholds"""
    if new.trigger == "profit_target":
        old_profit = old.trigger_value
        new_profit = extract_profit_from_rationale(new)
        return (new_profit - old_profit) >= 5.0  # 5% increase
    
    elif new.trigger == "stop_loss":
        old_loss = old.trigger_value
        new_loss = extract_loss_from_rationale(new)
        return (old_loss - new_loss) >= 10.0  # 10% worsening
    
    elif new.trigger == "spot_movement":
        old_move = old.trigger_value
        new_move = extract_spot_move(new)
        return abs(new_move - old_move) >= 1.0  # 1% additional move
    
    return True  # Default: treat as material
```

---

## Email Formatting

### LLM Prompt for Email Body
```python
EMAIL_BODY_PROMPT = f"""
Generate a professional trading alert email based on this recommendation:

Recommendation Type: {rec.rec_type.value}
Priority: {rec.priority.value}
Action: {rec.action}
Symbol: {rec.symbol}

{format_position_details_if_applicable(rec)}

Rationale: {rec.rationale}

Format the email body with:
1. Clear subject line (mention priority and symbol)
2. Executive summary (1-2 sentences)
3. Position details (if adjustment)
4. Recommended action with specific steps
5. Risk/reward considerations
6. Market context from regime analysis

Style: Professional, concise, actionable. No fluff.
Avoid: Jargon, speculation, disclaimers.
Include: Specific numbers, percentages, dates.

Respond with JSON:
{{
  "subject": "...",
  "body": "... (plain text, structured with sections)"
}}
"""
```

### Email Template Structure
```
Subject: [CRITICAL] NIFTY Calendar Spread - Stop Loss Triggered

Dear Trader,

POSITION ALERT: Immediate action recommended for NIFTY 22000 CE calendar spread.

--- POSITION DETAILS ---
Entry Date: 2026-11-20
Current P&L: -51.2% (₹25,600 loss)
Days Held: 7
Net Delta: -0.15
Current Spot: ₹22,580 (+2.6% from entry)

--- TRIGGERED CONDITION ---
Stop Loss: Position has exceeded -50% loss threshold

--- RECOMMENDED ACTION ---
EXIT POSITION immediately to prevent further losses.

Rationale: Position moved against us with spot breaking above resistance.
IV has remained elevated, increasing back leg value but insufficient to
offset front leg decay. Market regime shifted to TRENDING_BULL, unfavorable
for this setup.

--- NEXT STEPS ---
1. Close both legs at market price
2. Document exit for tax records
3. Review entry criteria to avoid similar setups

Market Regime: TRENDING_BULL (confidence: 0.82)
Alert Generated: 2026-11-27 10:30:15 IST

---
This is an advisory alert. Manual review and execution required.
Calendar Spread Advisor System
```

---

## SMTP Configuration

```python
def send_email(
    subject: str,
    body: str,
    priority: Priority
) -> bool:
    """Send email via SMTP with retry logic"""
    
    smtp_config = load_email_config()
    
    # Priority-based subject prefix
    prefix = {
        Priority.CRITICAL: "[CRITICAL] 🚨",
        Priority.WARNING: "[WARNING] ⚠️",
        Priority.INFO: "[INFO] 📊"
    }[priority]
    
    full_subject = f"{prefix} {subject}"
    
    try:
        with smtplib.SMTP(smtp_config.host, smtp_config.port) as server:
            server.starttls()
            server.login(smtp_config.username, smtp_config.password)
            
            message = MIMEText(body, 'plain')
            message['Subject'] = full_subject
            message['From'] = smtp_config.from_address
            message['To'] = ', '.join(smtp_config.to_addresses)
            
            server.send_message(message)
            logger.info(f"Email sent: {full_subject}")
            return True
            
    except smtplib.SMTPException as e:
        logger.error(f"Email send failed: {e}")
        return False
```

---

## Daily Purge

```python
def purge_old_alerts():
    """
    Called at market close (3:30 PM IST)
    Removes all alerts from previous days
    """
    alert_file = Path("state/last_alerts.json")
    
    if not alert_file.exists():
        return
    
    with open(alert_file, 'r') as f:
        data = json.load(f)
    
    today = date.today()
    data["alerts"] = [
        alert for alert in data["alerts"]
        if alert["purge_date"] == today.isoformat()
    ]
    
    data["last_purge"] = datetime.now().isoformat()
    
    # Atomic write
    atomic_write_json(alert_file, data)
    
    logger.info(f"Purged old alerts, {len(data['alerts'])} remain")
```

---

## Configuration

```yaml
agents:
  alert_engine:
    llm_model: "claude-sonnet-4"
    max_tokens: 1500
    temperature: 0.4  # Slightly higher for natural email language
    
    deduplication:
      enabled: true
      material_change_thresholds:
        profit_increase_pct: 5.0
        loss_increase_pct: 10.0
        spot_move_increase_pct: 1.0
      max_alerts_per_position_per_day: 5
    
    email:
      max_retries: 3
      retry_delay_seconds: 5
      
    purge_schedule:
      time: "15:30"
      timezone: "Asia/Kolkata"
```

---

## Logging

```python
logger.info("Processing recommendations for alerts", extra={
    "total_recommendations": len(recommendations)
})

logger.info("Alert decision", extra={
    "recommendation_id": rec_id,
    "action": "sent" | "suppressed",
    "suppression_reason": reason if suppressed else None,
    "content_hash": content_hash[:8]  # First 8 chars for readability
})

logger.info("Alert batch complete", extra={
    "alerts_sent": sent_count,
    "alerts_suppressed": suppressed_count,
    "send_failures": failure_count,
    "execution_time_ms": elapsed_ms
})
```

---

## Error Handling

```python
# SMTP auth failure
except smtplib.SMTPAuthenticationError:
    logger.critical("SMTP auth failed - check SMTP_PASSWORD env var")
    # Don't retry - this needs manual fix
    
# Network timeout
except socket.timeout:
    logger.warning("SMTP timeout, retrying...")
    time.sleep(retry_delay)
    retry()

# LLM formatting failure
if not validate_email_content(llm_response):
    logger.warning("LLM returned invalid email format, using template fallback")
    email_body = generate_template_email(recommendation)
```

---

## Contract Validation

Fulfills:
- **FR-012**: Maintain alert history in file-based state
- **FR-013**: Send only new or materially changed recommendations
- **FR-014**: Email includes priority, details, recommendation, rationale
- **FR-015**: No credentials in email body
- **User Story 4**: Alert deduplication prevents spam
- **SC-004**: Prevent >95% of duplicate alerts
