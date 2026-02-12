"""Google Calendar API wrappers for freebusy check and event creation."""

from datetime import datetime

from googleapiclient.discovery import build

from calai.config import TIMEZONE
from calai.datetime_utils import to_rfc3339
from calai.google_auth import get_credentials


def _get_service():
    """Build and return the Google Calendar API service."""
    creds = get_credentials()
    return build("calendar", "v3", credentials=creds)


def get_busy_periods(start: datetime, end: datetime) -> list[dict]:
    """Return list of busy periods in [start, end) for the primary calendar.

    Each busy period is {"start": str, "end": str} in RFC 3339.
    Returns empty list on API errors (safe default).
    """
    service = _get_service()
    body = {
        "timeMin": to_rfc3339(start),
        "timeMax": to_rfc3339(end),
        "timeZone": TIMEZONE,
        "items": [{"id": "primary"}],
    }
    result = service.freebusy().query(body=body).execute()
    return result.get("calendars", {}).get("primary", {}).get("busy", [])


def check_freebusy(start: datetime, end: datetime) -> bool:
    """Check if the user's calendar is free during the given time range.

    Args:
        start: Start of the time range (timezone-aware).
        end: End of the time range (timezone-aware).

    Returns:
        True if the time slot is free, False if busy.
    """
    busy = get_busy_periods(start, end)
    return len(busy) == 0


def create_event(
    title: str,
    start: datetime,
    end: datetime,
    attendees: list[str],
) -> dict:
    """Create a Google Calendar event.

    Args:
        title: Event title/summary.
        start: Event start time (timezone-aware).
        end: Event end time (timezone-aware).
        attendees: List of attendee email addresses.

    Returns:
        Created event resource dict from the API (includes htmlLink, etc).
    """
    service = _get_service()
    event_body = {
        "summary": title,
        "start": {
            "dateTime": to_rfc3339(start),
            "timeZone": TIMEZONE,
        },
        "end": {
            "dateTime": to_rfc3339(end),
            "timeZone": TIMEZONE,
        },
    }
    if attendees:
        event_body["attendees"] = [{"email": email} for email in attendees]

    event = service.events().insert(
        calendarId="primary",
        body=event_body,
        sendUpdates="all" if attendees else "none",
    ).execute()
    return event
