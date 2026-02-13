# calendar-ai-cli

## Architecture

```
src/calai/
├── __init__.py
├── cli.py          # CLI entrypoint (calai command)
├── config.py       # .env loader, settings
├── gemini.py       # Gemini client → strict JSON parsing (google-genai SDK)
├── datetime_utils.py  # Timezone normalization (America/Bogota)
├── google_auth.py  # OAuth local flow, token management
├── calendar_api.py # Google Calendar: freebusy + create event
└── scheduler.py    # Conflict check, alternative slot suggestions
```

## Branch Architecture

```
main                   # Project scaffold, stable base
 └── feat/mvp-cli      # MVP implementation (CLI + all modules)
      └── fix/bugs     # Bug fixes applied on top of MVP
           └── test/coverage  # Test suite + test docs
```

### Branch Rules

| Branch | Purpose | Allowed prefixes |
|--------|---------|-----------------|
| `main` | Stable scaffold / releases | `chore:` |
| `feat/mvp-cli` | MVP feature work | `feat:`, `chore:`, `docs:` |
| `fix/bugs` | Bug fixes only | `fix:` |
| `test/coverage` | Tests + test docs | `test:`, `chore:` (test deps), `docs:` (test docs) |

### Workflow

- **feat** = build new functionality
- **fix** = repair broken behavior
- **test** = validate correctness

### Adding Future Features

1. Branch from `feat/mvp-cli`: `git checkout -b feat/<name> feat/mvp-cli`
2. Keep commits focused — one concern per commit
3. When stable, merge into a release branch or `main`
4. Bug fixes for the new feature go in `fix/<name>`
5. Tests go in `test/<name>`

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

# Lint
ruff check .

# Test
pytest -q
```

## CI

GitHub Actions runs on push/PR to `main` (`.github/workflows/ci.yml`):
- **test** — `pytest -q` on Python 3.12 + 3.13
- **lint** — `ruff check .`

## Git Conventions

- Commits: conventional commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`)
- Small, focused commits — one concern per commit
- Branch names: `<type>/<scope>` (e.g., `feat/recurring-events`, `fix/timezone-edge-cases`)
- Never commit `.env`, `token.json`, or `__pycache__/`

## Output Format

```
Agendé <título>, el <DD/MM> a las <HH:MM> (Bogotá) con: <participantes>. Link: <url>
```

## Known Issues / Fixes (`fix/bugs` branch)

### 1. Timezone correctness
- `format_for_display` and `format_bogota` now call `to_bogota()` before formatting, ensuring all printed times are in America/Bogota regardless of the source datetime's timezone.
- `parse_event_datetime` raises `ValueError` with a user-friendly message on bad date/time input instead of a raw Python traceback.

### 2. Free/Busy correctness
- `calendar_api.get_busy_periods()` added for batch busy-period retrieval with safe `.get()` access (no more KeyError on unexpected API responses).
- `scheduler._find_free_alternatives()` now fetches a 4-hour busy window in **one** API call and checks candidates locally, replacing the N+1 per-slot API call pattern.

### 3. JSON parsing hardening
- `gemini.parse_event()` wraps `model.generate_content()` in try/except to catch network/API errors with a clear message.
- `_validate_schema()` coerces `duration_minutes` from string to int (Gemini sometimes returns `"45"` instead of `45`), and defaults missing `attendees`/`duration_minutes` instead of crashing.

### 4. OAuth/token storage
- `google_auth.get_credentials()` catches corrupted `token.json` (deletes and re-auths), `RefreshError` on expired tokens, and OAuth flow failures — all with user-facing Spanish messages on stderr.

### 5. CLI UX
- `cli.py` joins all `sys.argv[1:]` so unquoted multi-word input works.
- If no attendee emails are detected, asks ONE question and continues.
- Confirmation output uses `datetime.fromisoformat()` on the API response instead of fragile string slicing.
- Error messages go to stderr; all displayed times show "(Bogotá)".

## Next Steps (post-MVP)

- Recurring event support
- Multiple calendar support
- i18n for output messages
