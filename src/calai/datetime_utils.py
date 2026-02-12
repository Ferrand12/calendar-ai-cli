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

    Raises:
        ValueError: If the date or time format is invalid.
    """
    try:
        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError(
            f"Fecha/hora inválida: '{date_str} {time_str}'. "
            "Se espera formato YYYY-MM-DD HH:MM."
        )
    return dt.replace(tzinfo=TZ)


def end_time(start: datetime, duration_minutes: int) -> datetime:
    """Calculate end time from start + duration."""
    return start + timedelta(minutes=duration_minutes)


def to_bogota(dt: datetime) -> datetime:
    """Convert any aware datetime to America/Bogota."""
    return dt.astimezone(TZ)


def format_for_display(dt: datetime) -> tuple[str, str]:
    """Format datetime for user display in Bogotá timezone.

    Returns:
        Tuple of (DD/MM, HH:MM).
    """
    local = to_bogota(dt)
    return local.strftime("%d/%m"), local.strftime("%H:%M")


def format_bogota(dt: datetime) -> str:
    """Format datetime as 'DD/MM HH:MM' in Bogotá timezone."""
    date_str, time_str = format_for_display(dt)
    return f"{date_str} a las {time_str}"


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
    max_candidates = count * 4  # safety cap
    checked = 0
    while len(alternatives) < count and checked < max_candidates:
        alternatives.append(candidate)
        candidate = candidate + timedelta(minutes=increment_minutes)
        checked += 1
    return alternatives
