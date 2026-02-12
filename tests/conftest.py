"""Shared fixtures for calendar-ai-cli tests."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

TZ_BOGOTA = ZoneInfo("America/Bogota")


@pytest.fixture
def bogota_dt():
    """A timezone-aware datetime in America/Bogota for 2025-02-14 15:00."""
    return datetime(2025, 2, 14, 15, 0, tzinfo=TZ_BOGOTA)


@pytest.fixture
def valid_event_data():
    """Minimal valid event dict as returned by Gemini."""
    return {
        "title": "Reunión de equipo",
        "date": "2025-02-14",
        "time": "15:00",
        "duration_minutes": 45,
        "attendees": ["juan@empresa.com"],
    }
