"""Tests for calai.gemini — JSON schema validation, retry logic, and defaults."""

import json
from unittest.mock import MagicMock, patch

import pytest

from calai.gemini import _validate_schema


# --- _validate_schema ---


class TestValidateSchema:
    def test_valid_complete_data(self, valid_event_data):
        _validate_schema(valid_event_data)  # should not raise

    def test_missing_title_raises_key_error(self):
        data = {"date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": []}
        with pytest.raises(KeyError, match="title"):
            _validate_schema(data)

    def test_missing_date_raises_key_error(self):
        data = {"title": "Test", "time": "15:00", "duration_minutes": 45, "attendees": []}
        with pytest.raises(KeyError, match="date"):
            _validate_schema(data)

    def test_missing_time_raises_key_error(self):
        data = {"title": "Test", "date": "2025-02-14", "duration_minutes": 45, "attendees": []}
        with pytest.raises(KeyError, match="time"):
            _validate_schema(data)

    def test_missing_duration_raises_key_error(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "attendees": []}
        with pytest.raises(KeyError, match="duration_minutes"):
            _validate_schema(data)

    def test_missing_attendees_raises_key_error(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": 45}
        with pytest.raises(KeyError, match="attendees"):
            _validate_schema(data)

    def test_wrong_type_title_raises_type_error(self):
        data = {"title": 123, "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": []}
        with pytest.raises(TypeError, match="title"):
            _validate_schema(data)

    def test_wrong_type_duration_raises_type_error(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": "45", "attendees": []}
        with pytest.raises(TypeError, match="duration_minutes"):
            _validate_schema(data)

    def test_wrong_type_attendees_raises_type_error(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": "email"}
        with pytest.raises(TypeError, match="attendees"):
            _validate_schema(data)


# --- parse_event (integration with mocked Gemini) ---


class TestParseEvent:
    """Test parse_event retry logic with mocked Gemini client."""

    VALID_EVENT = {
        "title": "Reunión",
        "date": "2025-02-14",
        "time": "15:00",
        "duration_minutes": 45,
        "attendees": [],
    }

    def _mock_response(self, text):
        resp = MagicMock()
        resp.text = text
        return resp

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_valid_json_accepted_first_try(self, mock_genai):
        mock_model = MagicMock()
        mock_model.generate_content.return_value = self._mock_response(json.dumps(self.VALID_EVENT))
        mock_genai.GenerativeModel.return_value = mock_model

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"
        assert result["duration_minutes"] == 45
        assert mock_model.generate_content.call_count == 1

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_invalid_json_retries_once_then_succeeds(self, mock_genai):
        mock_model = MagicMock()
        mock_model.generate_content.side_effect = [
            self._mock_response("not json at all"),
            self._mock_response(json.dumps(self.VALID_EVENT)),
        ]
        mock_genai.GenerativeModel.return_value = mock_model

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"
        assert mock_model.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_both_attempts_invalid_raises_value_error(self, mock_genai):
        """Two failed attempts should raise ValueError (not SystemExit)."""
        mock_model = MagicMock()
        mock_model.generate_content.return_value = self._mock_response("garbage")
        mock_genai.GenerativeModel.return_value = mock_model

        from calai.gemini import parse_event

        with pytest.raises(ValueError, match="JSON inválido"):
            parse_event("reunión mañana", "2025-02-14")
        assert mock_model.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_valid_json_wrong_schema_retries(self, mock_genai):
        """Valid JSON but wrong schema — should retry then fail."""
        bad_schema = '{"wrong_key": "value"}'
        mock_model = MagicMock()
        mock_model.generate_content.return_value = self._mock_response(bad_schema)
        mock_genai.GenerativeModel.return_value = mock_model

        from calai.gemini import parse_event

        with pytest.raises(ValueError):
            parse_event("reunión mañana", "2025-02-14")
        assert mock_model.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_first_bad_schema_second_valid(self, mock_genai):
        """First response has wrong types, second is valid."""
        bad_types = '{"title": 123, "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": []}'
        mock_model = MagicMock()
        mock_model.generate_content.side_effect = [
            self._mock_response(bad_types),
            self._mock_response(json.dumps(self.VALID_EVENT)),
        ]
        mock_genai.GenerativeModel.return_value = mock_model

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_duration_default_45_in_system_prompt(self, mock_genai):
        """Verify the system prompt instructs default duration of 45."""
        from calai.gemini import _SYSTEM_PROMPT

        assert "45" in _SYSTEM_PROMPT
