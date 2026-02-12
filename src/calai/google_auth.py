"""Google OAuth 2.0 local flow and token management."""

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from calai.config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, SCOPES, TOKEN_PATH


def get_credentials() -> Credentials:
    """Get valid Google OAuth credentials, running local auth flow if needed.

    Loads cached token from TOKEN_PATH. If expired, refreshes it.
    If no token exists, launches a local OAuth flow in the browser.

    Returns:
        Valid Google OAuth Credentials object.
    """
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)
    elif not creds or not creds.valid:
        creds = _run_local_flow()
        _save_token(creds)

    return creds


def _run_local_flow() -> Credentials:
    """Run the OAuth installed-app flow using client ID/secret from env."""
    client_config = {
        "installed": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(port=0)
    return creds


def _save_token(creds: Credentials) -> None:
    """Persist credentials to TOKEN_PATH."""
    TOKEN_PATH.write_text(creds.to_json())
