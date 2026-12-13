#!/usr/bin/env python3
"""Diagnostic: why is a Drive folder link inaccessible ("Can't access item")?

Fetches Drive settings from the production D1, mints SA access tokens, and:
  1. Shows current drive settings (mode, admin email, shared drive id)
  2. GET file metadata for the problem folder (name, parents, driveId)
  3. LIST permissions on the problem folder (who can access it)
  4. GET "about" for the token (who the token acts as)

The SA key is only kept in memory — never printed or written to disk.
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

TOKEN = os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or ""
DB_CMD = ["./node_modules/.bin/wrangler2", "d1", "execute", "pushakin-db", "--remote", "--json"]
# Problem folder from user's screenshot (task proof link)
FOLDER_ID = "1dsO3HAPVufSMZIktlS1ZTu4Cv-KxHrj5"


def fetch_settings():
    sql = ("SELECT driveServiceAccountKey, driveMode, driveSharedDriveId, "
           "driveFolderId, driveParentFolderId, driveAdminEmail FROM settings WHERE id = 'main' LIMIT 1")
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=90)
    if out.returncode != 0:
        print("wrangler2 stderr:", out.stderr[:500])
        raise SystemExit("failed to query D1")
    data = json.loads(out.stdout)
    return data[0]["results"][0]


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def mint_access_token(sa_key_json: str, sub: str = None) -> str:
    key = json.loads(sa_key_json)
    client_email = key["client_email"]
    private_key = key["private_key"]
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    payload = {
        "iss": client_email,
        "scope": "https://www.googleapis.com/auth/drive",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now,
        "exp": now + 3600,
    }
    if sub:
        payload["sub"] = sub
    body = b64url(json.dumps(payload).encode())
    signing_input = f"{header}.{body}".encode()

    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    private_pem = serialization.load_pem_private_key(private_key.encode(), password=None)
    signature = private_pem.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    jwt = f"{header}.{body}.{b64url(signature)}"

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
    print(f"driveMode         = {s['driveMode']}")
    print(f"driveSharedDriveId= {s['driveSharedDriveId']}")
    print(f"driveFolderId     = {s['driveFolderId']}")
    print(f"driveParentFolder = {s['driveParentFolderId']}")
    print(f"driveAdminEmail   = {s.get('driveAdminEmail', '(none)')}")
    if not s.get("driveServiceAccountKey"):
        print("ERROR: no service account key configured"); sys.exit(1)

    admin = s.get("driveAdminEmail") or None
    delegated = s.get("driveMode") == "folder" and admin

    print(f"\nMinting access token (delegated={bool(delegated)})...")
    token = mint_access_token(s["driveServiceAccountKey"], sub=admin if delegated else None)
    print("access token OK")
    auth = {"Authorization": f"Bearer {token}"}

    # --- TEST 1: who is the token acting as ---
    print("\n[TEST 1] GET /drive/v3/about (who am I)")
    st, _, b = http("GET", "https://www.googleapis.com/drive/v3/about?fields=user", auth)
    print(f"  -> HTTP {st}")
    try:
        print(f"  -> user = {json.loads(b)['user']['emailAddress']}")
    except Exception:
        print(f"  -> {b[:200]}")

    # --- TEST 2: problem folder metadata ---
    print(f"\n[TEST 2] GET files/{FOLDER_ID} metadata")
    st, _, b = http("GET",
        f"https://www.googleapis.com/drive/v3/files/{FOLDER_ID}"
        "?fields=id,name,mimeType,parents,driveId,webViewLink,owners&supportsAllDrives=true", auth)
    print(f"  -> HTTP {st}")
    if st == 200:
        meta = json.loads(b)
        print(f"  -> name={meta.get('name')}")
        print(f"  -> mimeType={meta.get('mimeType')}")
        print(f"  -> parents={meta.get('parents')}")
        print(f"  -> driveId={meta.get('driveId')}")
        print(f"  -> owners={[(o.get('emailAddress')) for o in meta.get('owners', [])]}")
    else:
        print(f"  -> {b[:300]}")
        print("  (folder may not exist or SA has no access)")

    # --- TEST 3: permissions on the folder ---
    print(f"\n[TEST 3] LIST permissions on {FOLDER_ID}")
    st, _, b = http("GET",
        f"https://www.googleapis.com/drive/v3/files/{FOLDER_ID}/permissions"
        "?fields=permissions(id,type,role,emailAddress)&supportsAllDrives=true", auth)
    print(f"  -> HTTP {st}")
    if st == 200:
        perms = json.loads(b).get("permissions", [])
        print(f"  -> {len(perms)} permission(s):")
        for p in perms:
            print(f"     type={p.get('type')} role={p.get('role')} email={p.get('emailAddress','-')}")
    else:
        print(f"  -> {b[:300]}")

    print("\nDiagnostic complete.")


if __name__ == "__main__":
    main()
