"""Tests for calai.datetime_utils — timezone handling and date/time helpers."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from calai.datetime_utils import (
    TZ,
    end_time,
    format_for_display,
    generate_alternatives,
    now_bogota,
    parse_event_datetime,
    to_rfc3339,
    today_iso,
)

TZ_BOGOTA = ZoneInfo("America/Bogota")


# --- Timezone constants ---


def test_tz_is_bogota():
    assert str(TZ) == "America/Bogota"


# --- now_bogota ---


def test_now_bogota_has_bogota_tz():
    dt = now_bogota()
    assert dt.tzinfo is not None
    assert str(dt.tzinfo) == "America/Bogota"


# --- today_iso ---


def test_today_iso_format():
    """today_iso returns YYYY-MM-DD string."""
    iso = today_iso()
    # Should parse back without error
    parsed = datetime.strptime(iso, "%Y-%m-%d")
    assert parsed is not None


# --- parse_event_datetime ---


def test_parse_standard_date_and_time():
    dt = parse_event_datetime("2025-02-14", "15:00")
    assert dt.year == 2025
    assert dt.month == 2
    assert dt.day == 14
    assert dt.hour == 15
    assert dt.minute == 0
    assert str(dt.tzinfo) == "America/Bogota"


def test_parse_24h_time():
    """24-hour time like 15:00 (3pm) parses correctly."""
    dt = parse_event_datetime("2025-03-01", "15:00")
    assert dt.hour == 15


def test_parse_morning_time():
    """Early morning time parses correctly."""
    dt = parse_event_datetime("2025-03-01", "09:30")
    assert dt.hour == 9
    assert dt.minute == 30


def test_parse_midnight():
    dt = parse_event_datetime("2025-03-01", "00:00")
    assert dt.hour == 0
    assert dt.minute == 0


def test_parse_end_of_day():
    dt = parse_event_datetime("2025-03-01", "23:59")
    assert dt.hour == 23
    assert dt.minute == 59


def test_parse_result_is_timezone_aware():
    dt = parse_event_datetime("2025-06-15", "10:00")
    assert dt.tzinfo is not None
    assert str(dt.tzinfo) == "America/Bogota"


def test_parse_invalid_date_raises():
    """Invalid date format should raise ValueError."""
    try:
        parse_event_datetime("not-a-date", "10:00")
        assert False, "Should have raised"
    except ValueError:
        pass


def test_parse_invalid_time_raises():
    """Invalid time format should raise ValueError."""
    try:
        parse_event_datetime("2025-02-14", "25:00")
        assert False, "Should have raised"
    except ValueError:
        pass


# --- end_time ---


def test_end_time_default_duration(bogota_dt):
    """Default 45-minute duration adds correctly."""
    result = end_time(bogota_dt, 45)
    assert result == bogota_dt + timedelta(minutes=45)
    assert result.hour == 15
    assert result.minute == 45


def test_end_time_custom_duration(bogota_dt):
    result = end_time(bogota_dt, 120)
    assert result == bogota_dt + timedelta(minutes=120)
    assert result.hour == 17
    assert result.minute == 0


def test_end_time_preserves_timezone(bogota_dt):
    result = end_time(bogota_dt, 30)
    assert str(result.tzinfo) == "America/Bogota"


# --- format_for_display ---


def test_format_for_display_returns_tuple(bogota_dt):
    result = format_for_display(bogota_dt)
    assert isinstance(result, tuple)
    assert len(result) == 2


def test_format_for_display_date_format(bogota_dt):
    date_str, _ = format_for_display(bogota_dt)
    assert date_str == "14/02"


def test_format_for_display_time_format(bogota_dt):
    _, time_str = format_for_display(bogota_dt)
    assert time_str == "15:00"


def test_format_for_display_morning():
    dt = datetime(2025, 1, 5, 9, 5, tzinfo=TZ_BOGOTA)
    date_str, time_str = format_for_display(dt)
    assert date_str == "05/01"
    assert time_str == "09:05"


# --- to_rfc3339 ---


def test_to_rfc3339_format(bogota_dt):
    result = to_rfc3339(bogota_dt)
    assert "2025-02-14" in result
    assert "15:00" in result


def test_to_rfc3339_includes_timezone_offset(bogota_dt):
    result = to_rfc3339(bogota_dt)
    # America/Bogota is UTC-5
    assert "-05:00" in result


# --- generate_alternatives ---


def test_generate_alternatives_count(bogota_dt):
    """Should return exactly `count` alternatives."""
    alts = generate_alternatives(bogota_dt, duration_minutes=45, count=3, increment_minutes=15)
    assert len(alts) == 3


def test_generate_alternatives_increasing(bogota_dt):
    """Alternatives must be in strictly increasing order."""
    alts = generate_alternatives(bogota_dt, duration_minutes=45, count=3, increment_minutes=15)
    for i in range(len(alts) - 1):
        assert alts[i] < alts[i + 1]


def test_generate_alternatives_15min_increments(bogota_dt):
    """Each alternative is 15 minutes after the previous."""
    alts = generate_alternatives(bogota_dt, duration_minutes=45, count=3, increment_minutes=15)
    # First alternative is start + 15min
    assert alts[0] == bogota_dt + timedelta(minutes=15)
    assert alts[1] == bogota_dt + timedelta(minutes=30)
    assert alts[2] == bogota_dt + timedelta(minutes=45)


def test_generate_alternatives_custom_increment(bogota_dt):
    alts = generate_alternatives(bogota_dt, duration_minutes=30, count=2, increment_minutes=30)
    assert alts[0] == bogota_dt + timedelta(minutes=30)
    assert alts[1] == bogota_dt + timedelta(minutes=60)


def test_generate_alternatives_preserves_timezone(bogota_dt):
    alts = generate_alternatives(bogota_dt, duration_minutes=45, count=3, increment_minutes=15)
    for alt in alts:
        assert str(alt.tzinfo) == "America/Bogota"


def test_generate_alternatives_starts_after_original(bogota_dt):
    """First alternative must be after the original start time."""
    alts = generate_alternatives(bogota_dt, duration_minutes=45, count=3, increment_minutes=15)
    assert alts[0] > bogota_dt
