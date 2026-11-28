"""Generate HTML email templates for calendar spread recommendations."""

from datetime import datetime
from typing import List, Dict, Any


def generate_entry_recommendation_email(
    spot_price: float,
    recommendations: List[Dict[str, Any]],
    date: str = None
) -> str:
    """
    Generate HTML email for entry recommendations.

    Args:
        spot_price: Current NIFTY/BANKNIFTY spot price
        recommendations: List of recommendation dicts with structure:
            {
                'rank': int,
                'title': str,
                'front_leg': {'expiry': str, 'strike': int, 'type': str, 'price': float, 'oi': int, 'days': int},
                'back_leg': {'expiry': str, 'strike': int, 'type': str, 'price': float, 'oi': int, 'days': int},
                'net_debit': float,
                'net_debit_per_lot': float,
                'margin_blocked': float,  # Approximate margin for short leg
                'total_capital': float,
                'rationale': str,
                'liquidity_rating': str  # e.g., "✅" or "✅✅"
            }
        date: Optional date string (defaults to today)

    Returns:
        HTML email body string
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Build recommendation sections
    recommendation_html = ""
    for rec in recommendations:
        priority_badge = "Preferred" if rec['rank'] == 1 else "Alternative" if rec['rank'] == 3 else ""
        badge_html = f" <span style='background-color: #0a7c3e; color: white; padding: 2px 8px; border-radius: 3px; font-size: 11px;'>{priority_badge}</span>" if priority_badge else ""

        recommendation_html += f"""
<h3 style="color: #0a7c3e;">✅ Recommendation #{rec['rank']}: {rec['title']}{badge_html}</h3>
<table style="border-collapse: collapse; width: 100%; margin: 10px 0;">
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd; width: 25%;"><strong>Front Leg</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">SELL {rec['front_leg']['expiry']} {rec['front_leg']['strike']} {rec['front_leg']['type']} @ ₹{rec['front_leg']['price']:.2f} ({rec['front_leg']['days']} days)</td>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Back Leg</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">BUY {rec['back_leg']['expiry']} {rec['back_leg']['strike']} {rec['back_leg']['type']} @ ₹{rec['back_leg']['price']:.2f} ({rec['back_leg']['days']} days)</td>
  </tr>
  <tr style="background-color: #fff3cd;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Net Debit</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹{rec['net_debit']:.2f} per spread (₹{rec['net_debit_per_lot']:,.2f} per lot)</td>
  </tr>
  <tr style="background-color: #fff3cd;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Margin Blocked</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">~₹{rec['margin_blocked']:,.0f} (approx, verify with broker)</td>
  </tr>
  <tr style="background-color: #d4edda;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>💰 Total Capital Required</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>~₹{rec['total_capital']:,.0f}</strong> per spread</td>
  </tr>
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Max Loss</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹{rec['net_debit_per_lot']:,.2f} (net debit paid)</td>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Liquidity</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">OI: {rec['front_leg']['oi']:,} (front) | {rec['back_leg']['oi']:,} (back) {rec['liquidity_rating']}</td>
  </tr>
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Rationale</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">{rec['rationale']}</td>
  </tr>
</table>
"""

    # Compose full email
    html = f"""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<h2 style="color: #2c5aa0;">📊 NIFTY Calendar Spread Entry Opportunities</h2>

<p><strong>Market Context:</strong></p>
<ul>
  <li>NIFTY Spot: <strong>{spot_price:,.2f}</strong></li>
  <li>Date: {date}</li>
  <li>Strategy: Calendar Spread (Time Decay Capture)</li>
</ul>

<hr style="border: 1px solid #ddd;">

{recommendation_html}

<hr style="border: 1px solid #ddd;">

<h3 style="color: #d9534f;">⚠️ Risk Management</h3>
<ul>
  <li><strong>Profit Target:</strong> 30% of net debit</li>
  <li><strong>Stop Loss:</strong> -50% of net debit</li>
  <li><strong>Monitor:</strong> Spot movement >2.5%, IV spike >20%</li>
  <li><strong>Position Size:</strong> Risk no more than 2-3% of total capital per spread</li>
  <li><strong>Exit Before Expiry:</strong> Close 2-3 days before front leg expiry to avoid assignment</li>
</ul>

<h3 style="color: #5bc0de;">📌 Capital Allocation Guide</h3>
<table style="border-collapse: collapse; width: 100%; margin: 10px 0;">
  <tr style="background-color: #f2f2f2;">
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Account Size</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Max Spreads (at ₹85k/spread)</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Total Capital Used</th>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;">₹5,00,000</td>
    <td style="padding: 8px; border: 1px solid #ddd;">1-2 spreads</td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹85k - ₹1.7L (17-34%)</td>
  </tr>
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd;">₹10,00,000</td>
    <td style="padding: 8px; border: 1px solid #ddd;">2-3 spreads</td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹1.7L - ₹2.55L (17-25%)</td>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;">₹25,00,000</td>
    <td style="padding: 8px; border: 1px solid #ddd;">5-6 spreads</td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹4.25L - ₹5.1L (17-20%)</td>
  </tr>
</table>

<h3 style="color: #5bc0de;">📋 Next Steps</h3>
<ol>
  <li><strong>Verify margin requirement:</strong> Use Kite margin calculator before placing orders</li>
  <li><strong>Check liquidity:</strong> Verify bid-ask spreads during market hours (avoid wide spreads)</li>
  <li><strong>Execute timing:</strong> Enter during stable market conditions (avoid first 15 mins after open)</li>
  <li><strong>Use limit orders:</strong> Better fills than market orders, reduces slippage</li>
  <li><strong>Monitor daily:</strong> Track position during market hours, check for trigger conditions</li>
</ol>

<hr style="border: 1px solid #ddd;">

<p style="font-size: 12px; color: #666;">
<em>🤖 This is an advisory-only recommendation generated by the Calendar Spread Advisor System.<br>
No automatic trades will be executed. Manual review and execution required.<br>
<strong>Important:</strong> Margin blocked is approximate. Actual margin varies by broker and market conditions.<br>
Generated: {date} | Constraints: Front leg 15-30 days, Back leg 31-65 days</em>
</p>

</body>
</html>
"""

    return html
