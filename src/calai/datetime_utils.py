"""Datetime and timezone utilities for America/Bogota."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from calai.config import TIMEZONE

TZ = ZoneInfo(TIMEZONE)


def now_bogota() -> datetime:
    """Return the current datetime in America/Bogota."""
    return datetime.now(TZ)


def today_iso() -> str:
    """Return today's date as YYYY-MM-DD in Bogota timezone."""
    return now_bogota().date().isoformat()


def parse_event_datetime(date_str: str, time_str: str) -> datetime:
    """Parse date (YYYY-MM-DD) and time (HH:MM) into a timezone-aware datetime.

    Args:
        date_str: Date in YYYY-MM-DD format.
        time_str: Time in HH:MM (24h) format.

    Returns:
        Timezone-aware datetime in America/Bogota.
    """
    dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    return dt.replace(tzinfo=TZ)


def end_time(start: datetime, duration_minutes: int) -> datetime:
    """Calculate end time from start + duration."""
    return start + timedelta(minutes=duration_minutes)


def format_for_display(dt: datetime) -> tuple[str, str]:
    """Format datetime for user display.

    Returns:
        Tuple of (DD/MM, HH:MM).
    """
    return dt.strftime("%d/%m"), dt.strftime("%H:%M")


def to_rfc3339(dt: datetime) -> str:
    """Convert datetime to RFC 3339 string for Google Calendar API."""
    return dt.isoformat()


def generate_alternatives(
    start: datetime, duration_minutes: int, count: int, increment_minutes: int
) -> list[datetime]:
    """Generate alternative start times in 15-min increments after the given start.

    Args:
        start: Original requested start time.
        duration_minutes: Event duration in minutes.
        count: Number of alternatives to generate.
        increment_minutes: Minutes between each alternative.

    Returns:
        List of alternative start datetimes.
    """
    alternatives = []
    candidate = start + timedelta(minutes=increment_minutes)
    while len(alternatives) < count:
        alternatives.append(candidate)
        candidate = candidate + timedelta(minutes=increment_minutes)
    return alternatives
