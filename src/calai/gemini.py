"""Gemini client for parsing Spanish natural language into strict JSON."""

import json

import google.generativeai as genai

from calai.config import GEMINI_API_KEY

_SYSTEM_PROMPT = """\
Eres un parser de eventos de calendario. Recibes un mensaje en español y
devuelves ÚNICAMENTE un JSON válido con esta estructura exacta:

{
  "title": "string",
  "date": "YYYY-MM-DD",
  "time": "HH:MM",
  "duration_minutes": int,
  "attendees": ["email@example.com"]
}

Reglas:
- "date" es ISO 8601. Si dice "mañana", calcula a partir de la fecha actual.
- "time" en formato 24h.
- "duration_minutes" por defecto es 45 si no se especifica.
- "attendees" es una lista de emails. Si no hay emails, lista vacía [].
- NO agregues texto, explicaciones ni markdown. Solo JSON puro.
"""

MAX_RETRIES = 1


def parse_event(message: str, today_iso: str) -> dict:
    """Parse a Spanish natural language message into an event dict.

    Args:
        message: Spanish text describing the event.
        today_iso: Today's date as YYYY-MM-DD for relative date resolution.

    Returns:
        Parsed event dict with keys: title, date, time, duration_minutes, attendees.

    Raises:
        ValueError: If Gemini fails to return valid JSON after retries.
    """
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-2.0-flash")

    user_prompt = f"Fecha de hoy: {today_iso}\nMensaje: {message}"

    for attempt in range(MAX_RETRIES + 1):
        response = model.generate_content(
            [{"role": "user", "parts": [user_prompt]}],
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                temperature=0,
            ),
        )

        raw = response.text.strip()
        try:
            data = json.loads(raw)
            _validate_schema(data)
            return data
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            if attempt < MAX_RETRIES:
                continue
            raise ValueError(
                f"Gemini devolvió JSON inválido después de {MAX_RETRIES + 1} intentos: {exc}\n"
                f"Respuesta: {raw}"
            ) from exc

    # Unreachable, but satisfies type checkers
    raise ValueError("No se pudo parsear la respuesta de Gemini")


def _validate_schema(data: dict) -> None:
    """Validate that the parsed JSON has the expected keys and types."""
    required = {"title": str, "date": str, "time": str, "duration_minutes": int, "attendees": list}
    for key, expected_type in required.items():
        if key not in data:
            raise KeyError(f"Falta clave requerida: {key}")
        if not isinstance(data[key], expected_type):
            raise TypeError(f"{key} debe ser {expected_type.__name__}, recibí {type(data[key]).__name__}")
