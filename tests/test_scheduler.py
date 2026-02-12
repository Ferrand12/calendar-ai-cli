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
    """Test alternative slot suggestion algorithm."""

    @patch("calai.scheduler.check_freebusy")
    def test_returns_3_alternatives(self, mock_freebusy):
        """Should return exactly 3 free slots when all candidates are free."""
        mock_freebusy.return_value = True  # all slots free

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
        assert len(result) == 3

    @patch("calai.scheduler.check_freebusy")
    def test_alternatives_are_increasing(self, mock_freebusy):
        """Returned slots must be in strictly increasing order."""
        mock_freebusy.return_value = True

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
        for i in range(len(result) - 1):
            assert result[i] < result[i + 1]

    @patch("calai.scheduler.check_freebusy")
    def test_alternatives_at_15min_increments(self, mock_freebusy):
        """Slots should be at 15-minute increments from original time."""
        mock_freebusy.return_value = True

        from calai.scheduler import _find_free_alternatives

        start = _dt(15)
        result = _find_free_alternatives(start, duration_minutes=45)
        assert result[0] == start + timedelta(minutes=15)
        assert result[1] == start + timedelta(minutes=30)
        assert result[2] == start + timedelta(minutes=45)

    @patch("calai.scheduler.check_freebusy")
    def test_skips_busy_slots(self, mock_freebusy):
        """Should skip busy slots and find the next free ones."""
        # Slots at +15, +30 are busy; +45, +60, +75 are free
        mock_freebusy.side_effect = [False, False, True, True, True]

        from calai.scheduler import _find_free_alternatives

        start = _dt(15)
        result = _find_free_alternatives(start, duration_minutes=45)
        assert len(result) == 3
        assert result[0] == start + timedelta(minutes=45)
        assert result[1] == start + timedelta(minutes=60)
        assert result[2] == start + timedelta(minutes=75)

    @patch("calai.scheduler.check_freebusy")
    def test_returns_fewer_if_not_enough_free(self, mock_freebusy):
        """If fewer than 3 free slots exist in the window, return what's available."""
        # Only first candidate is free, rest are busy
        mock_freebusy.side_effect = [True] + [False] * 8

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
        assert len(result) == 1

    @patch("calai.scheduler.check_freebusy")
    def test_returns_empty_when_all_busy(self, mock_freebusy):
        """Should return empty list when all candidate slots are busy."""
        mock_freebusy.return_value = False

        from calai.scheduler import _find_free_alternatives

        result = _find_free_alternatives(_dt(15), duration_minutes=45)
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
    @patch("calai.scheduler.check_freebusy")
    def test_busy_slot_with_alternative_chosen(self, mock_freebusy, mock_create):
        """When slot is busy, user picks alternative, event is created."""
        # First call: original slot is busy
        # Next 9 calls: checking alternatives (all free)
        mock_freebusy.side_effect = [False] + [True] * 9

        from calai.scheduler import schedule_event

        with patch("builtins.input", return_value="1"):
            result = schedule_event("Test", _dt(15), 45, [])

        assert result["summary"] == "Test"
        mock_create.assert_called_once()

    @patch("calai.scheduler.create_event")
    @patch("calai.scheduler.check_freebusy")
    def test_busy_slot_user_cancels(self, mock_freebusy, mock_create):
        """When user cancels, SystemExit is raised."""
        mock_freebusy.side_effect = [False] + [True] * 9

        from calai.scheduler import schedule_event

        with patch("builtins.input", return_value="c"):
            with pytest.raises(SystemExit):
                schedule_event("Test", _dt(15), 45, [])

        mock_create.assert_not_called()

    @patch("calai.scheduler.create_event")
    @patch("calai.scheduler.check_freebusy", return_value=False)
    def test_all_alternatives_busy_exits(self, mock_freebusy, mock_create):
        """When no free alternatives found, SystemExit is raised."""
        from calai.scheduler import schedule_event

        with pytest.raises(SystemExit):
            schedule_event("Test", _dt(15), 45, [])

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
