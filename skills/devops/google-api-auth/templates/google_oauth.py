#!/usr/bin/env python3
"""
Google API OAuth PKCE flow for headless servers.
Usage:
  python3 google_oauth.py                # prints auth URL (run first)
  python3 google_oauth.py exchange CODE  # exchange code for token
"""

import os, json, pickle, sys, requests
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

BASE = os.path.dirname(os.path.abspath(__file__))
SECRET_FILE = os.path.join(BASE, "client_secret.json")
TOKEN_FILE = os.path.join(BASE, "token.pickle")
VERIFIER_FILE = os.path.join(BASE, "code_verifier.txt")
REDIRECT_URI = 'urn:ietf:wg:oauth:2.0:oob'

# 👇 EDIT THIS to match your API
SCOPES = ['https://www.googleapis.com/auth/blogger']


def exchange(code_verifier, auth_code):
    """Exchange auth code for tokens via manual POST."""
    with open(SECRET_FILE) as f:
        cfg = json.load(f)["installed"]

    r = requests.post(cfg["token_uri"], data={
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "code": auth_code,
        "code_verifier": code_verifier,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    })
    data = r.json()

    if "error" in data:
        raise RuntimeError(f"OAuth error: {data.get('error')}")

    creds = Credentials(
        token=data["access_token"],
        refresh_token=data.get("refresh_token"),
        token_uri=cfg["token_uri"],
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
        scopes=SCOPES,
    )
    # NOTE: YouTube uploaders expect JSON (not pickle).
    # For YouTube, use json.dump() instead:
    #   with open(TOKEN_FILE.replace('.pickle','.json'), 'w') as f:
    #       json.dump({"token": creds.token, "refresh_token": creds.refresh_token, ...}, f)
    with open(TOKEN_FILE, "wb") as f:
        pickle.dump(creds, f)
    print("✅ Token saved")
    return creds


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "exchange":
        code = sys.argv[2] if len(sys.argv) > 2 else input("Auth code: ").strip()
        with open(VERIFIER_FILE) as f:
            verifier = f.read().strip()
        exchange(verifier, code)
        os.remove(VERIFIER_FILE)
    else:
        flow = InstalledAppFlow.from_client_secrets_file(
            SECRET_FILE, SCOPES, redirect_uri=REDIRECT_URI)
        url, _ = flow.authorization_url(prompt='consent', access_type='offline')
        with open(VERIFIER_FILE, "w") as f:
            f.write(flow.code_verifier)
        print("=" * 60)
        print("  Google OAuth — open this URL in your browser")
        print("=" * 60)
        print()
        print(url)
        print()
        print("After approving, paste the auth code:")
        print(f"  python3 {sys.argv[0]} exchange [CODE]")
