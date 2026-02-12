# calendar-ai-cli

## Architecture

```
src/calai/
├── __init__.py
├── cli.py          # CLI entrypoint (calai command)
├── config.py       # .env loader, settings
├── gemini.py       # Gemini client → strict JSON parsing
├── datetime_utils.py  # Timezone normalization (America/Bogota)
├── google_auth.py  # OAuth local flow, token management
├── calendar_api.py # Google Calendar: freebusy + create event
└── scheduler.py    # Conflict check, alternative slot suggestions
```

## Gemini JSON Schema

The Gemini client MUST return **only** this JSON structure (no prose):

```json
{
  "title": "string — event title",
  "date": "string — ISO date YYYY-MM-DD",
  "time": "string — HH:MM (24h)",
  "duration_minutes": "int — default 45",
  "attendees": ["email1@example.com"]
}
```

- If Gemini returns invalid JSON: retry **once**. If still invalid: abort with error.
- Gemini is used ONLY for NL→JSON parsing, never for prose generation.

## Defaults

| Setting            | Value            |
|--------------------|------------------|
| Timezone           | America/Bogota   |
| Default duration   | 45 minutes       |
| Conflict increment | 15 minutes       |
| Alternative slots  | 3                |

## Environment Variables

```
GEMINI_API_KEY=         # Google AI Studio API key
GOOGLE_CLIENT_ID=       # OAuth 2.0 client ID
GOOGLE_CLIENT_SECRET=   # OAuth 2.0 client secret
```

## Commands

```bash
# Install (editable)
pip install -e .

# Run
calai "Reunión con juan@empresa.com mañana a las 3pm sobre presupuesto"

# Lint (future)
ruff check src/

# Test (future)
pytest tests/
```

## Git Conventions

- Branch: `feat/mvp-cli` for MVP work
- Commits: conventional commits (`feat:`, `fix:`, `chore:`, `docs:`)
- Small, focused commits

## Output Format

```
Agendé <título>, el <DD/MM> a las <HH:MM> (Bogotá) con: <participantes>. Link: <url>
```

## Next Steps (post-MVP)

- `fix/` branches for bug fixes found during testing
- `test/` branch for pytest suite
- Recurring event support
- Multiple calendar support
- i18n for output messages
