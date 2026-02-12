"""Tests for calai.scheduler — conflict detection and slot suggestions."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pytest

TZ_BOGOTA = ZoneInfo("America/Bogota")


def _dt(hour, minute=0):
    """Helper: create a Bogota-aware datetime on 2025-02-14."""
    return datetime(2025, 2, 14, hour, minute, tzinfo=TZ_BOGOTA)


# --- _find_free_alternatives ---


class TestFindFreeAlternatives:
    """Test alternative slot suggestion algorithm (batch busy-period approach)."""

    @patch("calai.scheduler.get_busy_periods", return_value=[])
    def test_returns_3_alternatives(self, mock_busy):
        """Should return exactly 3 free slots when no busy periods."""
        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
        assert len(result) == 3

    @patch("calai.scheduler.get_busy_periods", return_value=[])
    def test_alternatives_are_increasing(self, mock_busy):
        """Returned slots must be in strictly increasing order."""
        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
        for i in range(len(result) - 1):
            assert result[i] < result[i + 1]

    @patch("calai.scheduler.get_busy_periods", return_value=[])
    def test_alternatives_at_15min_increments(self, mock_busy):
        """Slots should be at 15-minute increments from original time."""
        from calai.scheduler import _find_free_alternatives

        start = _dt(15)
        result = _find_free_alternatives(start, duration_minutes=45)
        assert result[0] == start + timedelta(minutes=15)
        assert result[1] == start + timedelta(minutes=30)
        assert result[2] == start + timedelta(minutes=45)

    @patch("calai.scheduler.get_busy_periods")
    def test_skips_busy_slots(self, mock_busy):
        """Should skip busy slots and find the next free ones."""
        start = _dt(15)
        # Busy periods covering +15 and +30 slots
        mock_busy.return_value = [
            {"start": (start + timedelta(minutes=15)).isoformat(),
             "end": (start + timedelta(minutes=60)).isoformat()},
        ]

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(start, duration_minutes=45)
        assert len(result) == 3
        # First free candidate is at +60 (after busy period ends)
        assert result[0] == start + timedelta(minutes=60)

    @patch("calai.scheduler.get_busy_periods")
    def test_returns_empty_when_all_busy(self, mock_busy):
        """Should return empty list when entire window is busy."""
        start = _dt(15)
        mock_busy.return_value = [
            {"start": start.isoformat(),
             "end": (start + timedelta(hours=4)).isoformat()},
        ]

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(start, duration_minutes=45)
        assert result == []


# --- schedule_event ---


class TestScheduleEvent:
    """Test the main scheduling orchestrator with mocked external calls."""

    FAKE_EVENT = {
        "summary": "Test",
        "htmlLink": "https://calendar.google.com/event/123",
        "start": {"dateTime": "2025-02-14T15:00:00-05:00"},
    }

    @patch("calai.scheduler.create_event", return_value={"summary": "Test", "htmlLink": "..."})
    @patch("calai.scheduler.check_freebusy", return_value=True)
    def test_free_slot_creates_event_directly(self, mock_freebusy, mock_create):
        from calai.scheduler import schedule_event

        result = schedule_event("Test", _dt(15), 45, [])
        assert result["summary"] == "Test"
        mock_create.assert_called_once()
        mock_freebusy.assert_called_once()

    @patch("calai.scheduler.create_event", return_value={"summary": "Test", "htmlLink": "..."})
    @patch("calai.scheduler.get_busy_periods", return_value=[])
    @patch("calai.scheduler.check_freebusy", return_value=False)
    def test_busy_slot_with_alternative_chosen(self, mock_freebusy, mock_busy, mock_create):
        """When slot is busy, user picks alternative, event is created."""
        from calai.scheduler import schedule_event

        with patch("builtins.input", return_value="1"):
            result = schedule_event("Test", _dt(15), 45, [])

        assert result["summary"] == "Test"
        mock_create.assert_called_once()

    @patch("calai.scheduler.create_event")
    @patch("calai.scheduler.get_busy_periods", return_value=[])
    @patch("calai.scheduler.check_freebusy", return_value=False)
    def test_busy_slot_user_cancels(self, mock_freebusy, mock_busy, mock_create):
        """When user cancels, SystemExit is raised."""
        from calai.scheduler import schedule_event

        with patch("builtins.input", return_value="c"):
            with pytest.raises(SystemExit):
                schedule_event("Test", _dt(15), 45, [])

        mock_create.assert_not_called()

    @patch("calai.scheduler.create_event")
    @patch("calai.scheduler.get_busy_periods")
    @patch("calai.scheduler.check_freebusy", return_value=False)
    def test_all_alternatives_busy_exits(self, mock_freebusy, mock_busy, mock_create):
        """When no free alternatives found, SystemExit is raised."""
        start = _dt(15)
        mock_busy.return_value = [
            {"start": start.isoformat(),
             "end": (start + timedelta(hours=4)).isoformat()},
        ]

        from calai.scheduler import schedule_event

        with pytest.raises(SystemExit):
            schedule_event("Test", start, 45, [])

        mock_create.assert_not_called()


# --- _prompt_choice ---


class TestPromptChoice:
    def test_valid_choice_returns_zero_indexed(self):
        from calai.scheduler import _prompt_choice

        with patch("builtins.input", return_value="2"):
            result = _prompt_choice(3)
        assert result == 1  # 2 → 0-indexed = 1

    def test_cancel_returns_none(self):
        from calai.scheduler import _prompt_choice

        with patch("builtins.input", return_value="c"):
            result = _prompt_choice(3)
        assert result is None

    def test_cancel_uppercase(self):
        from calai.scheduler import _prompt_choice

        with patch("builtins.input", return_value="C"):
            result = _prompt_choice(3)
        assert result is None

    def test_invalid_then_valid(self):
        from calai.scheduler import _prompt_choice

        with patch("builtins.input", side_effect=["abc", "5", "1"]):
            result = _prompt_choice(3)
        assert result == 0  # 1 → 0-indexed = 0

    def test_out_of_range_then_valid(self):
        from calai.scheduler import _prompt_choice

        with patch("builtins.input", side_effect=["0", "4", "3"]):
            result = _prompt_choice(3)
        assert result == 2  # 3 → 0-indexed = 2
