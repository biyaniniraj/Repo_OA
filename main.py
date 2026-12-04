#!/usr/bin/env python3
"""
Calendar Spread Advisor - Main Entry Point

Advisory-only system for calendar spread options trading analysis.
Monitors market conditions, analyzes positions, and sends email alerts.
"""

import argparse
import sys
from pathlib import Path

# Add utils to path
sys.path.insert(0, str(Path(__file__).parent))


def run_advisor():
    """Main system execution - runs the full pipeline"""
    import logging
    from agents.orchestrator import Orchestrator

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Run orchestrator
    orchestrator = Orchestrator()
    result = orchestrator.run()

    # Return exit code based on result
    if result.get("status") == "success":
        return 0
    elif result.get("status") == "skipped":
        return 0  # Not an error, just skipped
    else:
        return 1


def show_usage_report(report_type='summary', date=None, days=7, export_csv=None):
    """Display LLM token usage reports"""
    from utils.usage_reporter import UsageReporter

    reporter = UsageReporter()

    if export_csv:
        reporter.export_to_csv(export_csv, days)
    elif report_type == 'summary':
        print(reporter.generate_summary_report(days))
    elif report_type == 'daily':
        print(reporter.generate_daily_report(date))
    elif report_type == 'alert':
        alert = reporter.generate_cost_alert()
        if alert:
            print(alert)
        else:
            print("✅ All costs within thresholds")


def show_config():
    """Display current configuration"""
    from utils.config_loader import get_config

    print("📋 Current Configuration")
    print("=" * 80)

    try:
        config = get_config()
        system_config = config.get_system_config()
        trading_rules = config.get_trading_rules()

        print(f"\nSystem: {system_config.name} v{system_config.version}")
        print(f"Timezone: {system_config.timezone}")
        print(f"\nMarket Hours: {system_config.market_hours.start_time} - {system_config.market_hours.end_time}")
        print(f"Trading Days: {system_config.market_hours.trading_days}")

        print(f"\nEntry Criteria:")
        entry = trading_rules.entry_criteria
        print(f"  Front Leg: {entry['front_leg']['min_days_to_expiry']}-{entry['front_leg']['max_days_to_expiry']} days")
        print(f"  Back Leg: {entry['back_leg']['min_days_to_expiry']}-{entry['back_leg']['max_days_to_expiry']} days")
        print(f"  Min OI: {entry['min_open_interest']:,}")
        print(f"  Min Volume: {entry['min_volume']:,}")

        print(f"\nAdjustment Triggers:")
        triggers = trading_rules.adjustment_triggers
        print(f"  Profit Target: {triggers['profit_target']['threshold_pct']}%")
        print(f"  Stop Loss: {triggers['stop_loss']['threshold_pct']}%")

        print("\n✅ Configuration loaded successfully")

    except Exception as e:
        print(f"❌ Failed to load configuration: {e}")

    print("=" * 80)


def validate_setup():
    """Validate system setup and dependencies"""
    print("🔍 Validating System Setup...")
    print("=" * 80)

    checks = []

    # Check Python version
    import sys
    py_version = sys.version_info
    if py_version >= (3, 8):
        checks.append(("✅", f"Python version: {py_version.major}.{py_version.minor}.{py_version.micro}"))
    else:
        checks.append(("❌", f"Python version: {py_version.major}.{py_version.minor}.{py_version.micro} (requires 3.8+)"))

    # Check required directories
    required_dirs = ['config', 'logs', 'logs/llm_usage', 'state', 'agents', 'utils']
    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            checks.append(("✅", f"Directory exists: {dir_name}/"))
        else:
            checks.append(("⚠️ ", f"Directory missing: {dir_name}/ (will be created)"))

    # Check environment variables
    import os
    env_vars = ['KITE_API_KEY', 'KITE_API_SECRET', 'SMTP_HOST', 'SMTP_USER']
    for var in env_vars:
        if os.environ.get(var):
            checks.append(("✅", f"Environment variable set: {var}"))
        else:
            checks.append(("⚠️ ", f"Environment variable missing: {var}"))

    # Display results
    for status, message in checks:
        print(f"  {status} {message}")

    print("=" * 80)

    # Summary
    success_count = sum(1 for status, _ in checks if status == "✅")
    warning_count = sum(1 for status, _ in checks if status == "⚠️ ")
    error_count = sum(1 for status, _ in checks if status == "❌")

    print(f"\n📊 Summary: {success_count} passed, {warning_count} warnings, {error_count} failed")

    if error_count > 0:
        print("\n❌ System validation failed. Please fix errors before running.")
        return False
    elif warning_count > 0:
        print("\n⚠️  System validation completed with warnings. Review before running.")
        return True
    else:
        print("\n✅ System validation passed. Ready to run.")
        return True


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Calendar Spread Advisor - Options Trading Analysis System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run the advisor system
  python main.py

  # View 7-day usage summary
  python main.py --usage-report

  # View today's usage details
  python main.py --usage-report --type daily

  # View specific date
  python main.py --usage-report --type daily --date 2026-11-25

  # Export usage to CSV
  python main.py --usage-report --export-csv usage_data.csv

  # Check for cost alerts
  python main.py --usage-report --type alert

  # Validate system setup
  python main.py --validate

  # Show current configuration
  python main.py --config
        """
    )

    # Main commands
    parser.add_argument(
        '--usage-report',
        action='store_true',
        help='Display LLM token usage report'
    )

    parser.add_argument(
        '--validate',
        action='store_true',
        help='Validate system setup and dependencies'
    )

    parser.add_argument(
        '--config',
        action='store_true',
        help='Display current configuration'
    )

    # Usage report options
    parser.add_argument(
        '--type',
        choices=['summary', 'daily', 'alert'],
        default='summary',
        help='Type of usage report to generate (default: summary)'
    )

    parser.add_argument(
        '--date',
        type=str,
        help='Date for daily report (YYYY-MM-DD format)'
    )

    parser.add_argument(
        '--days',
        type=int,
        default=7,
        help='Number of days for summary report (default: 7)'
    )

    parser.add_argument(
        '--export-csv',
        type=str,
        metavar='FILE',
        help='Export usage data to CSV file'
    )

    args = parser.parse_args()

    # Execute appropriate command
    if args.usage_report:
        show_usage_report(
            report_type=args.type,
            date=args.date,
            days=args.days,
            export_csv=args.export_csv
        )
    elif args.validate:
        validate_setup()
    elif args.config:
        show_config()
    else:
        # Default: run the advisor system
        return run_advisor()


if __name__ == '__main__':
    sys.exit(main())
