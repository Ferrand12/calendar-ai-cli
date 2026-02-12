"""CLI entrypoint for calai."""

import sys

from calai.config import validate
from calai.datetime_utils import format_for_display, parse_event_datetime, today_iso
from calai.gemini import parse_event
from calai.scheduler import schedule_event


def main():
    """Main CLI entrypoint: calai "<mensaje en español>"."""
    if len(sys.argv) < 2:
        print('Uso: calai "Reunión con juan@empresa.com mañana a las 3pm"')
        sys.exit(1)

    message = sys.argv[1]
    validate()

    # 1. Parse natural language → JSON via Gemini
    try:
        event_data = parse_event(message, today_iso())
    except ValueError as exc:
        print(f"Error al parsear el mensaje: {exc}")
        sys.exit(1)

    print(f"\nEvento detectado: {event_data['title']}")
    print(f"  Fecha: {event_data['date']} a las {event_data['time']}")
    if event_data["attendees"]:
        print(f"  Participantes: {', '.join(event_data['attendees'])}")
    print(f"  Duración: {event_data['duration_minutes']} min\n")

    # 2. Build datetime objects
    start = parse_event_datetime(event_data["date"], event_data["time"])

    # 3. Schedule (with conflict resolution)
    try:
        created = schedule_event(
            title=event_data["title"],
            start=start,
            duration_minutes=event_data["duration_minutes"],
            attendees=event_data["attendees"],
        )
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Error al crear el evento: {exc}")
        sys.exit(1)

    # 4. Print confirmation
    date_str, time_str = format_for_display(
        parse_event_datetime(
            created["start"]["dateTime"][:10],
            created["start"]["dateTime"][11:16],
        )
    )
    attendee_str = ", ".join(event_data["attendees"]) if event_data["attendees"] else "sin participantes"
    link = created.get("htmlLink", "sin link")

    print(f"\nAgendé {created['summary']}, el {date_str} a las {time_str} (Bogotá) con: {attendee_str}. Link: {link}")
