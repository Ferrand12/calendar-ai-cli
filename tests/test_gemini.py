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

    def test_missing_duration_defaults_to_45(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "attendees": []}
        _validate_schema(data)
        assert data["duration_minutes"] == 45

    def test_missing_attendees_defaults_to_empty_list(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": 45}
        _validate_schema(data)
        assert data["attendees"] == []

    def test_wrong_type_title_raises_type_error(self):
        data = {"title": 123, "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": []}
        with pytest.raises(TypeError, match="title"):
            _validate_schema(data)

    def test_string_duration_coerced_to_int(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": "45", "attendees": []}
        _validate_schema(data)
        assert data["duration_minutes"] == 45
        assert isinstance(data["duration_minutes"], int)

    def test_wrong_type_attendees_defaults_to_empty_list(self):
        data = {"title": "Test", "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": "email"}
        _validate_schema(data)
        assert data["attendees"] == []


# --- parse_event (integration with mocked Gemini) ---


def _make_mock_client(responses):
    """Create a mock genai.Client whose models.generate_content returns given responses in order.

    Args:
        responses: list of (text, raises) tuples. If raises is not None, the call raises that exception.
                   Otherwise it returns a mock response with .text = text.
    """
    mock_client = MagicMock()
    side_effects = []
    for text, exc in responses:
        if exc is not None:
            side_effects.append(exc)
        else:
            resp = MagicMock()
            resp.text = text
            side_effects.append(resp)
    mock_client.models.generate_content.side_effect = side_effects
    return mock_client


class TestParseEvent:
    """Test parse_event retry logic with mocked Gemini client."""

    VALID_EVENT = {
        "title": "Reunión",
        "date": "2025-02-14",
        "time": "15:00",
        "duration_minutes": 45,
        "attendees": [],
    }

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_valid_json_accepted_first_try(self, mock_genai_module):
        mock_client = _make_mock_client([(json.dumps(self.VALID_EVENT), None)])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"
        assert result["duration_minutes"] == 45
        assert mock_client.models.generate_content.call_count == 1

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_invalid_json_retries_once_then_succeeds(self, mock_genai_module):
        mock_client = _make_mock_client([
            ("not json at all", None),
            (json.dumps(self.VALID_EVENT), None),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"
        assert mock_client.models.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_both_attempts_invalid_raises_value_error(self, mock_genai_module):
        """Two failed attempts should raise ValueError (not SystemExit)."""
        mock_client = _make_mock_client([
            ("garbage", None),
            ("garbage", None),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        with pytest.raises(ValueError, match="JSON inválido"):
            parse_event("reunión mañana", "2025-02-14")
        assert mock_client.models.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_valid_json_wrong_schema_retries(self, mock_genai_module):
        """Valid JSON but wrong schema — should retry then fail."""
        bad_schema = '{"wrong_key": "value"}'
        mock_client = _make_mock_client([
            (bad_schema, None),
            (bad_schema, None),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        with pytest.raises(ValueError):
            parse_event("reunión mañana", "2025-02-14")
        assert mock_client.models.generate_content.call_count == 2

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_first_bad_schema_second_valid(self, mock_genai_module):
        """First response has wrong types, second is valid."""
        bad_types = '{"title": 123, "date": "2025-02-14", "time": "15:00", "duration_minutes": 45, "attendees": []}'
        mock_client = _make_mock_client([
            (bad_types, None),
            (json.dumps(self.VALID_EVENT), None),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_network_error_retries_then_raises(self, mock_genai_module):
        """Network/API errors should retry once then raise ValueError."""
        mock_client = _make_mock_client([
            (None, ConnectionError("network down")),
            (None, ConnectionError("network down")),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        with pytest.raises(ValueError, match="Error al contactar Gemini"):
            parse_event("reunión mañana", "2025-02-14")

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_network_error_first_then_succeeds(self, mock_genai_module):
        """Network error on first try, valid response on retry."""
        mock_client = _make_mock_client([
            (None, ConnectionError("network down")),
            (json.dumps(self.VALID_EVENT), None),
        ])
        mock_genai_module.Client.return_value = mock_client

        from calai.gemini import parse_event

        result = parse_event("reunión mañana", "2025-02-14")
        assert result["title"] == "Reunión"

    @patch("calai.gemini.GEMINI_API_KEY", "fake-key")
    @patch("calai.gemini.genai")
    def test_duration_default_45_in_system_prompt(self, mock_genai_module):
        """Verify the system prompt instructs default duration of 45."""
        from calai.gemini import _SYSTEM_PROMPT

        assert "45" in _SYSTEM_PROMPT
