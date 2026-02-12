"""Scheduler logic: conflict detection and alternative slot suggestion."""

from datetime import datetime

from calai.calendar_api import check_freebusy, create_event
from calai.config import ALTERNATIVE_SLOTS, CONFLICT_INCREMENT_MINUTES
from calai.datetime_utils import end_time, format_for_display, generate_alternatives


def schedule_event(
    title: str,
    start: datetime,
    duration_minutes: int,
    attendees: list[str],
) -> dict:
    """Schedule an event, handling conflicts with alternative suggestions.

    If the requested slot is busy, generates alternative slots and
    prompts the user to pick one.

    Args:
        title: Event title.
        start: Requested start time.
        duration_minutes: Duration in minutes.
        attendees: List of attendee emails.

    Returns:
        Created event resource dict from Google Calendar API.

    Raises:
        SystemExit: If user cancels during conflict resolution.
    """
    event_end = end_time(start, duration_minutes)

    if check_freebusy(start, event_end):
        return create_event(title, start, event_end, attendees)

    # Conflict detected — suggest alternatives
    print(f"\nEl horario {_fmt(start)} está ocupado.")
    alternatives = _find_free_alternatives(start, duration_minutes)

    if not alternatives:
        print("No se encontraron horarios alternativos disponibles.")
        raise SystemExit(1)

    print("Horarios alternativos disponibles:\n")
    for i, alt in enumerate(alternatives, 1):
        date_str, time_str = format_for_display(alt)
        print(f"  {i}) {date_str} a las {time_str}")

    choice = _prompt_choice(len(alternatives))
    if choice is None:
        print("Cancelado.")
        raise SystemExit(0)

    chosen_start = alternatives[choice]
    chosen_end = end_time(chosen_start, duration_minutes)
    return create_event(title, chosen_start, chosen_end, attendees)


def _find_free_alternatives(start: datetime, duration_minutes: int) -> list[datetime]:
    """Find free alternative slots after the requested start time."""
    candidates = generate_alternatives(
        start, duration_minutes, count=ALTERNATIVE_SLOTS * 3, increment_minutes=CONFLICT_INCREMENT_MINUTES
    )
    free = []
    for candidate in candidates:
        candidate_end = end_time(candidate, duration_minutes)
        if check_freebusy(candidate, candidate_end):
            free.append(candidate)
        if len(free) >= ALTERNATIVE_SLOTS:
            break
    return free


def _prompt_choice(max_choice: int) -> int | None:
    """Prompt user to pick 1/2/3. Returns 0-indexed choice or None to cancel."""
    while True:
        raw = input(f"\nElige una opción (1-{max_choice}) o 'c' para cancelar: ").strip().lower()
        if raw == "c":
            return None
        try:
            num = int(raw)
            if 1 <= num <= max_choice:
                return num - 1
        except ValueError:
            pass
        print(f"Opción inválida. Ingresa un número del 1 al {max_choice}.")


def _fmt(dt: datetime) -> str:
    """Quick format for display in conflict message."""
    date_str, time_str = format_for_display(dt)
    return f"{date_str} a las {time_str}"
