"""
LLM Usage Reporter - Generate visual reports of token usage and costs
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional


class UsageReporter:
    """Generate reports and visualizations for LLM token usage"""

    def __init__(self, log_dir="logs/llm_usage"):
        self.log_dir = Path(log_dir)

    def generate_summary_report(self, days: int = 7) -> str:
        """
        Generate a text-based summary report for the last N days

        Returns:
            Formatted text report suitable for terminal display
        """
        summary_path = self.log_dir / "usage_summary.json"

        if not summary_path.exists():
            return "❌ No usage data found. Run the system first to generate usage logs."

        with open(summary_path, 'r') as f:
            summary = json.load(f)

        return self._format_summary_report(summary)

    def _format_summary_report(self, summary: Dict) -> str:
        """Format summary data as readable text report"""

        report_lines = []

        # Header
        report_lines.append("=" * 80)
        report_lines.append("📊 LLM TOKEN USAGE REPORT")
        report_lines.append("=" * 80)
        report_lines.append("")

        # Period
        period = summary.get("summary_period", {})
        report_lines.append(f"📅 Period: {period.get('start_date')} to {period.get('end_date')} ({period.get('days')} days)")
        report_lines.append(f"🕐 Last Updated: {summary.get('last_updated')}")
        report_lines.append("")

        # Overall Totals
        totals = summary.get("totals", {})
        report_lines.append("=" * 80)
        report_lines.append("📈 OVERALL TOTALS")
        report_lines.append("=" * 80)
        report_lines.append(f"  Total Sessions:        {totals.get('total_sessions', 0):,}")
        report_lines.append(f"  Total Tokens:          {totals.get('total_tokens', 0):,}")
        report_lines.append(f"    - Input Tokens:      {totals.get('input_tokens', 0):,}")
        report_lines.append(f"    - Output Tokens:     {totals.get('output_tokens', 0):,}")
        report_lines.append(f"  Total Cost:            ${totals.get('total_cost_usd', 0):.4f}")
        report_lines.append(f"  Avg Tokens/Session:    {totals.get('avg_tokens_per_session', 0):,}")
        report_lines.append(f"  Avg Cost/Session:      ${totals.get('avg_cost_per_session', 0):.4f}")
        report_lines.append(f"  Avg Sessions/Day:      {totals.get('avg_sessions_per_day', 0):.1f}")
        report_lines.append("")

        # By Task Type
        by_task = summary.get("by_task_type", {})
        report_lines.append("=" * 80)
        report_lines.append("🎯 BREAKDOWN BY TASK TYPE")
        report_lines.append("=" * 80)
        report_lines.append("")

        for task_type, data in sorted(by_task.items(), key=lambda x: x[1].get('total_cost_usd', 0), reverse=True):
            report_lines.append(f"  📌 {task_type.replace('_', ' ').title()}")
            report_lines.append(f"     Calls:              {data.get('total_calls', 0):,}")
            report_lines.append(f"     Total Tokens:       {data.get('total_tokens', 0):,}")
            report_lines.append(f"     Total Cost:         ${data.get('total_cost_usd', 0):.4f}")
            report_lines.append(f"     Avg Tokens/Call:    {data.get('avg_tokens_per_call', 0):,}")
            report_lines.append(f"     % of Total Cost:    {data.get('percentage_of_total', 0):.1f}%")
            report_lines.append("")

        # Daily Trend
        by_date = summary.get("by_date", {})
        if by_date:
            report_lines.append("=" * 80)
            report_lines.append("📆 DAILY BREAKDOWN")
            report_lines.append("=" * 80)
            report_lines.append("")
            report_lines.append(f"{'Date':<12} {'Sessions':<10} {'Tokens':<15} {'Cost (USD)':<12}")
            report_lines.append("-" * 80)

            for date in sorted(by_date.keys(), reverse=True):
                data = by_date[date]
                report_lines.append(
                    f"{date:<12} {data.get('sessions', 0):<10} "
                    f"{data.get('tokens', 0):>14,} ${data.get('cost_usd', 0):>10.4f}"
                )
            report_lines.append("")

        # Trends
        trends = summary.get("trends", {})
        if trends:
            report_lines.append("=" * 80)
            report_lines.append("📉 TRENDS & INSIGHTS")
            report_lines.append("=" * 80)
            report_lines.append(f"  Daily Cost Trend:      {trends.get('daily_cost_trend', 'unknown').upper()}")
            report_lines.append(f"  Avg Tokens Trend:      {trends.get('avg_tokens_trend', 'unknown').upper()}")
            report_lines.append(f"  Cost Efficiency:       ${trends.get('cost_efficiency', 0):.6f} per 1K tokens")
            report_lines.append("")

        # Footer
        report_lines.append("=" * 80)

        return "\n".join(report_lines)

    def generate_daily_report(self, date: Optional[str] = None) -> str:
        """
        Generate detailed report for a specific day

        Args:
            date: Date string in YYYY-MM-DD format. If None, uses today.

        Returns:
            Formatted daily report
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        daily_log_path = self.log_dir / f"{date}.json"

        if not daily_log_path.exists():
            return f"❌ No usage data found for {date}"

        with open(daily_log_path, 'r') as f:
            daily_data = json.load(f)

        return self._format_daily_report(daily_data)

    def _format_daily_report(self, daily_data: Dict) -> str:
        """Format daily data as readable text report"""

        report_lines = []

        # Header
        date = daily_data.get("date")
        report_lines.append("=" * 80)
        report_lines.append(f"📊 DAILY LLM USAGE REPORT - {date}")
        report_lines.append("=" * 80)
        report_lines.append("")

        # Daily Totals
        totals = daily_data.get("daily_totals", {})
        report_lines.append("📈 DAILY SUMMARY")
        report_lines.append("-" * 80)
        report_lines.append(f"  Total Sessions:        {totals.get('total_sessions', 0):,}")
        report_lines.append(f"  Total Tokens:          {totals.get('total_tokens', 0):,}")
        report_lines.append(f"    - Input:             {totals.get('input_tokens', 0):,}")
        report_lines.append(f"    - Output:            {totals.get('output_tokens', 0):,}")
        report_lines.append(f"  Total Cost:            ${totals.get('total_cost_usd', 0):.4f}")
        report_lines.append(f"  Avg Tokens/Session:    {totals.get('avg_tokens_per_session', 0):,}")
        report_lines.append(f"  Avg Cost/Session:      ${totals.get('avg_cost_per_session', 0):.4f}")
        report_lines.append("")

        # By Task Type
        by_task = totals.get("by_task_type", {})
        if by_task:
            report_lines.append("🎯 BREAKDOWN BY TASK TYPE")
            report_lines.append("-" * 80)

            for task_type, data in sorted(by_task.items(), key=lambda x: x[1].get('total_cost_usd', 0), reverse=True):
                report_lines.append(f"  📌 {task_type.replace('_', ' ').title()}")
                report_lines.append(f"     Calls:              {data.get('calls', 0):,}")
                report_lines.append(f"     Tokens:             {data.get('total_tokens', 0):,}")
                report_lines.append(f"     Cost:               ${data.get('total_cost_usd', 0):.4f}")
                report_lines.append(f"     Avg Tokens:         {data.get('avg_tokens', 0):,}")
                report_lines.append(f"     Avg Latency:        {data.get('avg_latency_ms', 0):,}ms")
                report_lines.append("")

        # Session Details
        sessions = daily_data.get("sessions", [])
        if sessions:
            report_lines.append("🕐 SESSION DETAILS")
            report_lines.append("-" * 80)

            for idx, session in enumerate(sessions[:5], 1):  # Show first 5 sessions
                session_totals = session.get("session_totals", {})
                report_lines.append(f"  Session #{idx}: {session.get('session_id')}")
                report_lines.append(f"    Time:        {session.get('start_time')} (Duration: {session.get('duration_seconds')}s)")
                report_lines.append(f"    Tokens:      {session_totals.get('total_tokens', 0):,}")
                report_lines.append(f"    Cost:        ${session_totals.get('total_cost_usd', 0):.4f}")
                report_lines.append(f"    Tasks:       {session_totals.get('tasks_count', 0)} (Success: {session_totals.get('success_count', 0)}, Failed: {session_totals.get('failure_count', 0)})")
                report_lines.append("")

            if len(sessions) > 5:
                report_lines.append(f"  ... and {len(sessions) - 5} more sessions")
                report_lines.append("")

        report_lines.append("=" * 80)

        return "\n".join(report_lines)

    def generate_cost_alert(self, daily_threshold: float = 1.0, weekly_threshold: float = 5.0) -> Optional[str]:
        """
        Check if costs exceed thresholds and generate alert message

        Args:
            daily_threshold: Max acceptable daily cost in USD
            weekly_threshold: Max acceptable weekly cost in USD

        Returns:
            Alert message if threshold exceeded, None otherwise
        """
        # Check today's cost
        today = datetime.now().strftime("%Y-%m-%d")
        daily_log_path = self.log_dir / f"{today}.json"

        alerts = []

        if daily_log_path.exists():
            with open(daily_log_path, 'r') as f:
                daily_data = json.load(f)

            daily_cost = daily_data.get("daily_totals", {}).get("total_cost_usd", 0)

            if daily_cost > daily_threshold:
                alerts.append(
                    f"⚠️ DAILY COST ALERT: ${daily_cost:.4f} exceeds threshold of ${daily_threshold:.2f}"
                )

        # Check weekly cost
        summary_path = self.log_dir / "usage_summary.json"
        if summary_path.exists():
            with open(summary_path, 'r') as f:
                summary = json.load(f)

            weekly_cost = summary.get("totals", {}).get("total_cost_usd", 0)

            if weekly_cost > weekly_threshold:
                alerts.append(
                    f"⚠️ WEEKLY COST ALERT: ${weekly_cost:.4f} exceeds threshold of ${weekly_threshold:.2f}"
                )

        return "\n".join(alerts) if alerts else None

    def export_to_csv(self, output_path: str, days: int = 7):
        """Export usage data to CSV for external analysis"""
        import csv

        # Read summary
        summary_path = self.log_dir / "usage_summary.json"
        if not summary_path.exists():
            print("❌ No usage data found")
            return

        with open(summary_path, 'r') as f:
            summary = json.load(f)

        # Export by-date data
        with open(output_path, 'w', newline='') as csvfile:
            fieldnames = ['date', 'sessions', 'total_tokens', 'input_tokens', 'output_tokens', 'cost_usd']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()

            by_date = summary.get("by_date", {})
            for date in sorted(by_date.keys()):
                data = by_date[date]
                writer.writerow({
                    'date': date,
                    'sessions': data.get('sessions', 0),
                    'total_tokens': data.get('tokens', 0),
                    'input_tokens': 0,  # Not available in summary
                    'output_tokens': 0,  # Not available in summary
                    'cost_usd': data.get('cost_usd', 0)
                })

        print(f"✅ Exported usage data to {output_path}")


def main():
    """CLI interface for usage reporter"""
    import argparse

    parser = argparse.ArgumentParser(description='LLM Usage Reporter')
    parser.add_argument('--report-type', choices=['summary', 'daily', 'alert'], default='summary',
                        help='Type of report to generate')
    parser.add_argument('--date', type=str, help='Date for daily report (YYYY-MM-DD)')
    parser.add_argument('--days', type=int, default=7, help='Number of days for summary report')
    parser.add_argument('--export-csv', type=str, help='Export data to CSV file')
    parser.add_argument('--daily-threshold', type=float, default=1.0, help='Daily cost threshold for alerts (USD)')
    parser.add_argument('--weekly-threshold', type=float, default=5.0, help='Weekly cost threshold for alerts (USD)')

    args = parser.parse_args()

    reporter = UsageReporter()

    if args.export_csv:
        reporter.export_to_csv(args.export_csv, args.days)
    elif args.report_type == 'summary':
        print(reporter.generate_summary_report(args.days))
    elif args.report_type == 'daily':
        print(reporter.generate_daily_report(args.date))
    elif args.report_type == 'alert':
        alert = reporter.generate_cost_alert(args.daily_threshold, args.weekly_threshold)
        if alert:
            print(alert)
        else:
            print("✅ All costs within thresholds")


if __name__ == '__main__':
    main()
