"""One-time helper: run on your own computer to get the YouTube refresh token.

    pip install google-auth-oauthlib
    python scripts/get_youtube_token.py client_secret.json

It opens a browser, you sign in to the Google account that owns the
Nattile Kadhakal channel, and it prints the three values to store as GitHub
secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Never commit them."""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]

if __name__ == "__main__":
    secret_file = sys.argv[1] if len(sys.argv) > 1 else "client_secret.json"
    flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    info = json.load(open(secret_file))
    client = info.get("installed") or info.get("web")
    print("\nAdd these as GitHub Actions secrets:\n")
    print("YT_CLIENT_ID     =", client["client_id"])
    print("YT_CLIENT_SECRET =", client["client_secret"])
    print("YT_REFRESH_TOKEN =", creds.refresh_token)
