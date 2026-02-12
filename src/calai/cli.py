"""CLI entrypoint for calai."""

import re
import sys
from datetime import datetime

from calai.config import validate
from calai.datetime_utils import format_for_display, parse_event_datetime, to_bogota, today_iso
from calai.gemini import parse_event
from calai.scheduler import schedule_event


def _ask_attendee_email() -> str | None:
    """Ask the user once for an attendee email. Returns email or None."""
    try:
        email = input("No se detectó email de asistente. Ingresa un email (o Enter para omitir): ").strip()
    except EOFError:
        return None
    if not email:
        return None
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        print("  Email inválido, se omite el asistente.")
        return None
    return email


def main():
    """Main CLI entrypoint: calai "<mensaje en español>"."""
    if len(sys.argv) < 2:
        print('Uso: calai "<descripción del evento en español>"')
        print('Ejemplo: calai "Reunión con juan@empresa.com mañana a las 3pm"')
        sys.exit(1)

    # Join all args to support unquoted multi-word input
    message = " ".join(sys.argv[1:])
    validate()

    # 1. Parse natural language → JSON via Gemini
    print("Analizando solicitud con IA...")
    try:
        event_data = parse_event(message, today_iso())
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    title = event_data["title"]
    attendees = event_data["attendees"]

    print(f"\nEvento detectado: {title}")
    print(f"  Fecha: {event_data['date']} a las {event_data['time']}")
    if attendees:
        print(f"  Participantes: {', '.join(attendees)}")
    print(f"  Duración: {event_data['duration_minutes']} min\n")

    # 2. Ask for attendee email if none detected (one question only)
    if not attendees:
        email = _ask_attendee_email()
        if email:
            attendees = [email]
            event_data["attendees"] = attendees

    # 3. Build datetime objects
    try:
        start = parse_event_datetime(event_data["date"], event_data["time"])
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    # 4. Schedule (with conflict resolution)
    print("Verificando disponibilidad...")
    try:
        created = schedule_event(
            title=title,
            start=start,
            duration_minutes=event_data["duration_minutes"],
            attendees=attendees,
        )
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Error al crear el evento: {exc}", file=sys.stderr)
        sys.exit(1)

    # 5. Print confirmation — parse API response datetime safely
    start_str = created.get("start", {}).get("dateTime", "")
    if start_str:
        confirmed_dt = to_bogota(datetime.fromisoformat(start_str))
        date_str, time_str = format_for_display(confirmed_dt)
    else:
        date_str, time_str = format_for_display(start)

    attendee_str = ", ".join(attendees) if attendees else "sin participantes"
    link = created.get("htmlLink", "(sin enlace)")

    print(f"\nAgendé {created['summary']}, el {date_str} a las {time_str} (Bogotá) con: {attendee_str}. Link: {link}")
