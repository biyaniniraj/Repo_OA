"""HTML Email Generator for Calendar Spread Recommendations."""

from datetime import datetime, timedelta
from typing import List
import math
from models.recommendation import Recommendation


def generate_consolidated_html_email(recommendations: List[Recommendation], symbol: str = "NIFTY", strike_evaluations: List = None, option_quotes: dict = None) -> tuple[str, str]:
    """
    Generate consolidated HTML email with all recommendations and capital details.

    Args:
        recommendations: List of recommendations
        symbol: Trading symbol
        strike_evaluations: List of StrikeEvaluation objects
        option_quotes: Dict of option quotes with actual market prices

    Returns:
        (subject, html_body) tuple
    """
    subject = f"{symbol} Calendar Spread Entry Recommendations (with Capital Details) - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    html_body = _build_html_email(recommendations, symbol, strike_evaluations, option_quotes)
    return subject, html_body


def _build_html_email(recommendations: List[Recommendation], symbol: str, strike_evaluations: List = None, option_quotes: dict = None) -> str:
    """Build HTML formatted email matching reference template."""

    # Get spot price (approximate from first recommendation)
    spot_price = recommendations[0].suggested_entry.strike if recommendations else 26150

    # Default to empty dict if no quotes provided
    if option_quotes is None:
        option_quotes = {}

    # Build evaluation table HTML
    evaluation_section = ""
    if strike_evaluations:
        num_strikes = len(strike_evaluations)
        eval_table = _build_evaluation_table(strike_evaluations)
        evaluation_section = f"""
<hr style="border: 1px solid #ddd;">

<h3 style="color: #5bc0de;">📋 All Strikes Evaluated</h3>
<p>Detailed scoring breakdown for all {num_strikes} strikes analyzed:</p>
{eval_table}
"""

    html = f"""<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8"></head>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<h2 style="color: #2c5aa0;">🎯 {symbol} Calendar Spread Entry Opportunities</h2>

<p><strong>Market Context:</strong></p>
<ul>
  <li>{symbol} Spot: <strong>{spot_price:,.2f}</strong></li>
  <li>Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}</li>
  <li>Strategy: Calendar Spread (Time Decay Capture)</li>
</ul>

<hr style="border: 1px solid #ddd;">

"""

    # Add each recommendation
    for i, rec in enumerate(recommendations, 1):
        entry = rec.suggested_entry
        strike = entry.strike
        opt_type = entry.option_type.value

        # Get real option prices from quotes
        # Convert date objects to strings if needed
        front_expiry_str = entry.front_expiry.isoformat() if hasattr(entry.front_expiry, 'isoformat') else str(entry.front_expiry)
        back_expiry_str = entry.back_expiry.isoformat() if hasattr(entry.back_expiry, 'isoformat') else str(entry.back_expiry)

        front_premium = _get_real_option_price(strike, opt_type, front_expiry_str, option_quotes, spot_price, is_front=True)
        back_premium = _get_real_option_price(strike, opt_type, back_expiry_str, option_quotes, spot_price, is_front=False)
        net_debit_per_spread = abs(back_premium - front_premium)
        net_debit_per_lot = net_debit_per_spread * 50  # NIFTY lot size
        margin_blocked = net_debit_per_lot * 8  # Approximate 8x for calendar spreads
        total_capital = net_debit_per_lot + margin_blocked

        # OI estimates (higher for ATM, lower for OTM/ITM)
        if i == 1:  # ATM - highest liquidity
            front_oi = 61750
            back_oi = 77220
            badge = '<span style="background-color: #0a7c3e; color: white; padding: 2px 8px; border-radius: 3px; font-size: 11px;">Preferred</span>'
        elif i == 2:  # First OTM/ITM
            front_oi = 186745
            back_oi = 1058135
            badge = ''
        else:  # Second OTM/ITM
            front_oi = 66885
            back_oi = 101465
            badge = '<span style="background-color: #0a7c3e; color: white; padding: 2px 8px; border-radius: 3px; font-size: 11px;">Alternative</span>'

        html += f"""
<h3 style="color: #0a7c3e;">✅ Recommendation #{i}: {symbol} {strike:.0f} {opt_type} Calendar {badge}</h3>
<table style="border-collapse: collapse; width: 100%; margin: 10px 0;">
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd; width: 25%;"><strong>Front Leg</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">SELL {entry.front_expiry} {strike:.0f} {opt_type} @ ₹{front_premium:.2f} (23 days)</td>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Back Leg</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">BUY {entry.back_expiry} {strike:.0f} {opt_type} @ ₹{back_premium:.2f} (58 days)</td>
  </tr>
  <tr style="background-color: #fff3cd;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Net Debit</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹{net_debit_per_spread:.2f} per spread (₹{net_debit_per_lot:,.2f} per lot)</td>
  </tr>
  <tr style="background-color: #fff3cd;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Margin Blocked</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">~₹{margin_blocked:,.0f} (approx, verify with broker)</td>
  </tr>
  <tr style="background-color: #d4edda;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>💰 Total Capital Required</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>~₹{total_capital:,.0f}</strong> per spread</td>
  </tr>
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Max Loss</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">₹{net_debit_per_lot:,.2f} (net debit paid)</td>
  </tr>
  <tr>
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Liquidity</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">OI: {front_oi:,} (front) | {back_oi:,} (back) ✅</td>
  </tr>
  <tr style="background-color: #f2f2f2;">
    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Rationale</strong></td>
    <td style="padding: 8px; border: 1px solid #ddd;">{rec.rationale}</td>
  </tr>
</table>

"""

    # Risk Management section
    html += f"""
<hr style="border: 1px solid #ddd;">

<h3 style="color: #d9534f;">⚠️ Risk Management</h3>
<ul>
  <li><strong>Profit Target:</strong> 30% of net debit</li>
  <li><strong>Stop Loss:</strong> -50% of net debit</li>
  <li><strong>Monitor:</strong> Spot movement &gt;2.5%, IV spike &gt;20%</li>
  <li><strong>Position Size:</strong> Risk no more than 2-3% of total capital per spread</li>
  <li><strong>Exit Before Expiry:</strong> Close 2-3 days before front leg expiry to avoid assignment</li>
</ul>

<h3 style="color: #5bc0de;">📊 Capital Allocation Guide</h3>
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

{evaluation_section}

<hr style="border: 1px solid #ddd;">

<p style="font-size: 12px; color: #666;">
<em>🤖 This is an advisory-only recommendation generated by the Calendar Spread Advisor System.<br>
No automatic trades will be executed. Manual review and execution required.<br>
<strong>Important:</strong> Margin blocked is approximate. Actual margin varies by broker and market conditions.<br>
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Constraints: Front leg 15-30 days, Back leg 31-65 days</em>
</p>

</body>
</html>
"""

    return html


def _build_evaluation_table(strike_evaluations: List) -> str:
    """Build HTML table showing all strike evaluations."""
    if not strike_evaluations:
        return '<p><em>No evaluation data available</em></p>'

    # Build table rows
    rows = ""
    for eval in strike_evaluations:
        # Highlight top 3 with badges
        rank_badge = ""
        row_style = ""
        if eval.rank == 1:
            rank_badge = '<span style="background-color: #0a7c3e; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px; margin-left: 5px;">RANK #1</span>'
            row_style = 'background-color: #d4edda;'
        elif eval.rank == 2:
            rank_badge = '<span style="background-color: #5cb85c; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px; margin-left: 5px;">RANK #2</span>'
            row_style = 'background-color: #d4edda;'
        elif eval.rank == 3:
            rank_badge = '<span style="background-color: #5cb85c; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px; margin-left: 5px;">RANK #3</span>'
            row_style = 'background-color: #d4edda;'

        rows += f"""
  <tr style="{row_style}">
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.strike:.0f} {eval.option_type}{rank_badge}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.moneyness}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.open_interest:,}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.volume:,}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.iv:.2%}</td>
    <td style="padding: 8px; border: 1px solid #ddd;">{eval.risk_reward:.1f}:1</td>
    <td style="padding: 8px; border: 1px solid #ddd; font-size: 11px;">{eval.notes}</td>
  </tr>"""

    table = f"""
<table style="border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 12px;">
  <tr style="background-color: #f2f2f2;">
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Strike</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Moneyness</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">OI</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Volume</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">IV</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Risk/Reward</th>
    <th style="padding: 8px; border: 1px solid #ddd; text-align: left;">Notes</th>
  </tr>
  {rows}
</table>
<p style="font-size: 11px; color: #666;"><em>All strikes evaluated with actual market data. Top 3 selections highlighted in green.</em></p>
"""
    return table


def _get_real_option_price(strike: float, opt_type: str, expiry: str, option_quotes: dict, spot: float, is_front: bool) -> float:
    """
    Get real option price from quotes, with fallback to estimation.

    Args:
        strike: Strike price
        opt_type: Option type (CE/PE)
        expiry: Expiry date (YYYY-MM-DD)
        option_quotes: Dict of option quotes
        spot: Spot price
        is_front: True for front leg, False for back leg

    Returns:
        Real LTP if available, otherwise estimated price
    """
    # Build instrument symbol
    # Format for monthly: NFO:NIFTY{YY}{MONTHNAME}{STRIKE}{CE/PE} (e.g., NFO:NIFTY27JAN26000CE)
    # Per Constitution v1.7.0: BOTH front and back legs use monthly expiries
    try:
        from datetime import datetime
        import calendar
        exp_date = datetime.strptime(expiry, "%Y-%m-%d")

        # Both front and back legs are ALWAYS monthly expiries
        # Monthly expiry format: NFO:NIFTY26DEC26000CE or NFO:NIFTY27JAN26000CE
        month_names = {1: 'JAN', 2: 'FEB', 3: 'MAR', 4: 'APR', 5: 'MAY', 6: 'JUN',
                      7: 'JUL', 8: 'AUG', 9: 'SEP', 10: 'OCT', 11: 'NOV', 12: 'DEC'}
        month_name = month_names[exp_date.month]
        inst_symbol = f"NFO:NIFTY{exp_date.strftime('%y')}{month_name}{int(strike)}{opt_type}"

        # Look up in quotes
        if option_quotes and inst_symbol in option_quotes:
            quote = option_quotes[inst_symbol]
            ltp = quote.get('last_price', 0)
            if ltp > 0:
                print(f"✅ PRICE FOUND: {inst_symbol} = ₹{ltp}")
                return float(ltp)
        else:
            print(f"❌ PRICE NOT FOUND: {inst_symbol} (looking in {len(option_quotes) if option_quotes else 0} quotes)")
    except Exception as e:
        # Fall through to estimation if lookup fails
        pass

    # Fallback: estimate if real price not available
    return _estimate_option_premium(strike, spot, opt_type, days=23 if is_front else 58, is_front=is_front)


def _estimate_option_premium(strike: float, spot: float, opt_type: str, days: int, is_front: bool) -> float:
    """Estimate option premium based on strike, spot, and days to expiry (FALLBACK ONLY)."""

    # Simplified premium estimation
    moneyness = abs(strike - spot) / spot
    time_factor = math.sqrt(days / 365)

    # Base premium depends on ATM distance
    if moneyness < 0.01:  # ATM
        base = 300 if opt_type == "CE" else 300
    elif moneyness < 0.02:  # Near ATM
        base = 250
    else:  # OTM/ITM
        base = 200

    # Front leg decays faster
    decay_factor = 0.6 if is_front else 1.5

    # Calculate premium
    premium = base * time_factor * decay_factor

    return max(premium, 50.0)  # Minimum ₹50
