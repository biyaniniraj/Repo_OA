"""Market hours checker for NSE trading hours."""

from datetime import datetime, date, time
from typing import Optional
import pytz
from utils.config_loader import get_config


class MarketHoursChecker:
    """Check if current time is within NSE market hours."""

    def __init__(self):
        """Initialize with configuration."""
        config = get_config()
        system_config = config.get_system_config()

        self.timezone = pytz.timezone(system_config.timezone)
        self.start_time = self._parse_time(system_config.market_hours.start_time)
        self.end_time = self._parse_time(system_config.market_hours.end_time)
        self.trading_days = system_config.market_hours.trading_days

        self.holidays = config.get_holidays()

    def _parse_time(self, time_str: str) -> time:
        """Parse HH:MM time string."""
        hour, minute = map(int, time_str.split(':'))
        return time(hour, minute)

    def is_market_open(self, check_time: Optional[datetime] = None) -> bool:
        """
        Check if market is currently open.

        Args:
            check_time: Time to check (defaults to current time in IST)

        Returns:
            True if market is open, False otherwise
        """
        if check_time is None:
            check_time = datetime.now(self.timezone)
        elif check_time.tzinfo is None:
            check_time = self.timezone.localize(check_time)

        # Check if it's a trading day
        if check_time.weekday() not in self.trading_days:
            return False

        # Check if it's a holiday
        if self.is_holiday(check_time.date()):
            return False

        # Check time range
        current_time = check_time.time()
        return self.start_time <= current_time <= self.end_time

    def is_holiday(self, check_date: date) -> bool:
        """Check if given date is an NSE holiday."""
        year = check_date.year
        if year not in self.holidays:
            return False

        year_holidays = self.holidays[year]
        date_str = check_date.isoformat()

        return any(h["date"] == date_str for h in year_holidays)

    def get_holiday_name(self, check_date: date) -> Optional[str]:
        """Get holiday name if date is a holiday."""
        year = check_date.year
        if year not in self.holidays:
            return None

        year_holidays = self.holidays[year]
        date_str = check_date.isoformat()

        for h in year_holidays:
            if h["date"] == date_str:
                return h["name"]

        return None

    def get_next_market_open(self, from_time: Optional[datetime] = None) -> datetime:
        """
        Get next market opening time.

        Args:
            from_time: Starting time (defaults to now)

        Returns:
            Next market opening datetime
        """
        if from_time is None:
            from_time = datetime.now(self.timezone)
        elif from_time.tzinfo is None:
            from_time = self.timezone.localize(from_time)

        current = from_time

        # Look ahead up to 30 days
        for _ in range(30):
            # If it's a trading day and not a holiday
            if (current.weekday() in self.trading_days and
                not self.is_holiday(current.date())):

                # Set to market open time
                market_open = self.timezone.localize(
                    datetime.combine(current.date(), self.start_time)
                )

                # If this open time is in the future, return it
                if market_open > from_time:
                    return market_open

            # Move to next day
            current = current + pytz.timedelta(days=1)
            current = current.replace(hour=0, minute=0, second=0, microsecond=0)

        raise ValueError("Could not find next market open within 30 days")

    def should_run_now(self) -> tuple[bool, str]:
        """
        Check if system should run now.

        Returns:
            (should_run, reason) tuple
        """
        now = datetime.now(self.timezone)

        # Check if holiday
        if self.is_holiday(now.date()):
            holiday_name = self.get_holiday_name(now.date())
            return (False, f"NSE holiday: {holiday_name}")

        # Check if trading day
        if now.weekday() not in self.trading_days:
            day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            return (False, f"Non-trading day: {day_names[now.weekday()]}")

        # Check if within market hours
        if not self.is_market_open(now):
            return (False, f"Outside market hours (current: {now.strftime('%H:%M')} IST)")

        return (True, "Market is open")


# Global instance
_market_hours_checker: Optional[MarketHoursChecker] = None


def get_market_hours_checker() -> MarketHoursChecker:
    """Get global market hours checker instance."""
    global _market_hours_checker
    if _market_hours_checker is None:
        _market_hours_checker = MarketHoursChecker()
    return _market_hours_checker
