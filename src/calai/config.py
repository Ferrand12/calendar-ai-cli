"""Configuration loader from environment variables."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
_env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_env_path)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

TIMEZONE = "America/Bogota"
DEFAULT_DURATION_MINUTES = 45
CONFLICT_INCREMENT_MINUTES = 15
ALTERNATIVE_SLOTS = 3

TOKEN_PATH = Path(__file__).resolve().parents[2] / "token.json"
SCOPES = ["https://www.googleapis.com/auth/calendar"]


def get_gemini_api_key() -> str:
    """Return GEMINI_API_KEY (getter enables easier mocking in tests)."""
    return GEMINI_API_KEY


def validate():
    """Check that required env vars are set. Exit with message if not."""
    missing = []
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if not GOOGLE_CLIENT_ID:
        missing.append("GOOGLE_CLIENT_ID")
    if not GOOGLE_CLIENT_SECRET:
        missing.append("GOOGLE_CLIENT_SECRET")
    if missing:
        print(f"Error: faltan variables de entorno: {', '.join(missing)}")
        print("Copia .env.example a .env y completa los valores.")
        sys.exit(1)
