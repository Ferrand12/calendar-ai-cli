"""Gemini client for parsing Spanish natural language into strict JSON."""

import json

from google import genai
from google.genai import types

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
    client = genai.Client(api_key=GEMINI_API_KEY)
    config = types.GenerateContentConfig(
        system_instruction=_SYSTEM_PROMPT,
        response_mime_type="application/json",
        temperature=0,
    )

    user_prompt = f"Fecha de hoy: {today_iso}\nMensaje: {message}"

    last_raw = ""
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=user_prompt,
                config=config,
            )
            last_raw = response.text.strip()
        except Exception as exc:
            if attempt < MAX_RETRIES:
                continue
            raise ValueError(
                f"Error al contactar Gemini: {exc}\n"
                "Verifica tu GEMINI_API_KEY y conexión a internet."
            ) from exc

        try:
            data = json.loads(last_raw)
            _validate_schema(data)
            return data
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            if attempt < MAX_RETRIES:
                continue
            raise ValueError(
                f"Gemini devolvió JSON inválido después de {MAX_RETRIES + 1} intentos: {exc}\n"
                f"Respuesta: {last_raw}"
            ) from exc

    # Unreachable, but satisfies type checkers
    raise ValueError("No se pudo parsear la respuesta de Gemini")


def _validate_schema(data: dict) -> None:
    """Validate that the parsed JSON has the expected keys and types.

    Coerces duration_minutes to int if possible (Gemini sometimes returns "45").
    """
    required_strings = {"title", "date", "time"}
    for key in required_strings:
        if key not in data:
            raise KeyError(f"Falta clave requerida: {key}")
        if not isinstance(data[key], str):
            raise TypeError(f"{key} debe ser str, recibí {type(data[key]).__name__}")

    # Coerce duration_minutes to int
    if "duration_minutes" not in data:
        data["duration_minutes"] = 45
    elif not isinstance(data["duration_minutes"], int):
        try:
            data["duration_minutes"] = int(data["duration_minutes"])
        except (ValueError, TypeError):
            data["duration_minutes"] = 45

    # Ensure attendees is a list
    if "attendees" not in data:
        data["attendees"] = []
    elif not isinstance(data["attendees"], list):
        data["attendees"] = []
