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

## Known Fixes (`fix/bugs` branch)

1. **Timezone correctness** — `format_for_display` and `format_bogota` call `to_bogota()` before formatting; `parse_event_datetime` raises `ValueError` with user-friendly message
2. **Free/Busy correctness** — `calendar_api.get_busy_periods()` added for batch retrieval with safe `.get()` access; `scheduler._find_free_alternatives()` fetches a 4-hour window in one API call
3. **JSON parsing hardening** — `gemini.parse_event()` wraps API calls in try/except; `_validate_schema()` coerces `duration_minutes` from string to int, defaults missing fields
4. **OAuth/token storage** — `get_credentials()` handles corrupted `token.json`, `RefreshError`, and OAuth flow failures with Spanish stderr messages
5. **CLI UX** — joins `sys.argv[1:]` for unquoted multi-word input; asks one question if no attendees; uses `datetime.fromisoformat()` for confirmation output

## Output Format

```
Agendé <título>, el <DD/MM> a las <HH:MM> (Bogotá) con: <participantes>. Link: <url>
```

## Next Steps (post-MVP)

- Recurring event support
- Multiple calendar support
- i18n for output messages
