#!/usr/bin/env python3
"""Diagnostic: reproduce the Google Drive 404 on resumable session creation.

Fetches the service account key from the production D1 settings, mints an
access token, and runs 3 controlled tests against the Drive API:
  1. GET file metadata for the target folder (supportsAllDrives)
  2. POST resumable session WITHOUT driveId in metadata (current behavior)
  3. POST resumable session WITH driveId in metadata (candidate fix)

The key is only kept in memory — never printed or written to disk.
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error
import urllib.parse

# --- Config -----------------------------------------------------------------
# Cloudflare API token — read dari env var (CF_API_TOKEN / CLOUDFLARE_API_TOKEN),
# JANGAN hardcode secret di file yang di-commit.
TOKEN = os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or ""
DB_CMD = ["npx", "wrangler", "d1", "execute", "pushakin-db", "--remote", "--json"]
FOLDER_ID = "1v0hSbzGyizDHQpmYbL0evaYWhf_wm985"  # Text (article) — Achmad, PRJ-902667


def fetch_settings():
    sql = ("SELECT driveServiceAccountKey, driveMode, driveSharedDriveId, "
           "driveFolderId, driveAdminEmail FROM settings WHERE id = 'main' LIMIT 1")
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=60)
    data = json.loads(out.stdout)
    return data[0]["results"][0]


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def mint_access_token(sa_key_json: str) -> str:
    key = json.loads(sa_key_json)
    client_email = key["client_email"]
    private_key = key["private_key"]

    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    payload = b64url(json.dumps({
        "iss": client_email,
        "scope": "https://www.googleapis.com/auth/drive",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now,
        "exp": now + 3600,
    }).encode())
    signing_input = f"{header}.{payload}".encode()

    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    private_pem = serialization.load_pem_private_key(private_key.encode(), password=None)
    signature = private_pem.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    jwt = f"{header}.{payload}.{b64url(signature)}"

    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=urllib.parse.urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": jwt,
        }).encode(),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["access_token"]


def http(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def main():
    print("Fetching settings from production D1...")
    s = fetch_settings()
    print(f"driveMode        = {s['driveMode']}")
    print(f"driveSharedDrive = {s['driveSharedDriveId']}")
    print(f"driveFolderId    = {s['driveFolderId']}")
    print(f"driveAdminEmail  = {s.get('driveAdminEmail', '(none)')}")
    if not s.get("driveServiceAccountKey"):
        print("ERROR: no service account key configured"); sys.exit(1)

    print("Minting access token...")
    token = mint_access_token(s["driveServiceAccountKey"])
    print(f"access token OK ({len(token)} chars)")
    auth = {"Authorization": f"Bearer {token}"}
    shared_drive_id = s["driveSharedDriveId"]

    # --- TEST 1: folder metadata ----------------------------------------------
    print("\n[TEST 1] GET files/{folderId}?supportsAllDrives=true")
    status, hdrs, body = http("GET",
        f"https://www.googleapis.com/drive/v3/files/{FOLDER_ID}"
        "?fields=id,name,mimeType,driveId&supportsAllDrives=true", auth)
    print(f"  → HTTP {status}")
    if status == 200:
        meta = json.loads(body)
        print(f"  → name={meta.get('name')}  driveId={meta.get('driveId')}")
    else:
        print(f"  → {body[:300]}")

    # --- TEST 2: resumable session WITHOUT driveId (current code) ------------
    print("\n[TEST 2] POST resumable session WITHOUT driveId (current behavior)")
    init_body = json.dumps({
        "name": "diag-test-no-driveid.txt",
        "mimeType": "text/plain",
        "parents": [FOLDER_ID],
    }).encode()
    status, hdrs, body = http("POST",
        "https://www.googleapis.com/upload/drive/v3/files"
        "?uploadType=resumable&fields=id,name,webViewLink&supportsAllDrives=true",
        {**auth, "Content-Type": "application/json; charset=UTF-8"}, init_body)
    print(f"  → HTTP {status}")
    if status in (200, 201):
        print(f"  → Session created! Location: {hdrs.get('Location', '')[:60]}...")
        # cancel the session to avoid polluting the folder
        if hdrs.get("Location"):
            http("DELETE", hdrs["Location"])
            print("  → (session cancelled)")
    else:
        print(f"  → {body[:400]}")

    # --- TEST 3: resumable session WITH driveId (candidate fix) ----------------
    print("\n[TEST 3] POST resumable session WITH driveId (candidate fix)")
    init_body = json.dumps({
        "name": "diag-test-with-driveid.txt",
        "mimeType": "text/plain",
        "parents": [FOLDER_ID],
        "driveId": shared_drive_id,
    }).encode()
    status, hdrs, body = http("POST",
        "https://www.googleapis.com/upload/drive/v3/files"
        "?uploadType=resumable&fields=id,name,webViewLink&supportsAllDrives=true",
        {**auth, "Content-Type": "application/json; charset=UTF-8"}, init_body)
    print(f"  → HTTP {status}")
    if status in (200, 201):
        print(f"  → Session created! Location: {hdrs.get('Location', '')[:60]}...")
        loc = hdrs.get("Location")
        if loc:
            # Complete the session by uploading a tiny body, then delete the file
            st2, _, b2 = http("PUT", loc, {"Content-Type": "text/plain"}, b"diag")
            print(f"  → PUT to session: HTTP {st2}")
            if st2 in (200, 201):
                d = json.loads(b2)
                print(f"  → Uploaded file id={d.get('id')} name={d.get('name')}")
                if d.get("id"):
                    ds, _, _ = http("DELETE",
                        f"https://www.googleapis.com/drive/v3/files/{d['id']}?supportsAllDrives=true", auth)
                    print(f"  → cleanup delete: HTTP {ds}")
    else:
        print(f"  → {body[:400]}")

    print("\nDiagnostic complete.")


if __name__ == "__main__":
    main()
