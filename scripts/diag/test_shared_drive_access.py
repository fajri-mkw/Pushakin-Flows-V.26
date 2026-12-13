#!/usr/bin/env python3
"""Test whether the SA can access the shared drive itself."""
import json
import os
import subprocess
import urllib.request
import urllib.error
import time
import base64
import urllib.parse

TOKEN = os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or ""
DB_CMD = ["npx", "wrangler", "d1", "execute", "pushakin-db", "--remote", "--json"]
SHARED_DRIVE_ID = "0AKO0Spyn13ozUk9PVA"


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def mint_access_token(sa_key_json: str) -> str:
    key = json.loads(sa_key_json)
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    payload = b64url(json.dumps({
        "iss": key["client_email"],
        "scope": "https://www.googleapis.com/auth/drive",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now, "exp": now + 3600,
    }).encode())
    signing_input = f"{header}.{payload}".encode()
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    pem = serialization.load_pem_private_key(key["private_key"].encode(), password=None)
    sig = pem.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    jwt = f"{header}.{payload}.{b64url(sig)}"
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=urllib.parse.urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": jwt}).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["access_token"]


sql = ("SELECT driveServiceAccountKey, driveSharedDriveId, driveFolderId, driveMode, "
       "driveAdminEmail FROM settings WHERE id = 'main' LIMIT 1")
out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=60)
s = json.loads(out.stdout)[0]["results"][0]
key_info = json.loads(s["driveServiceAccountKey"])
print(f"SA client_email : {key_info['client_email']}")
print(f"SA project_id   : {key_info.get('project_id', '(n/a)')}")
token = mint_access_token(s["driveServiceAccountKey"])
print("token OK\n")


def test(label, url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read()
            print(f"OK  {label}")
            return json.loads(body)
    except urllib.error.HTTPError as e:
        print(f"ERR {e.code} {label}: {e.read()[:200]}")
        return None


# 1. Access the shared drive itself
d = test("GET /drives/{sharedDriveId}", 
    f"https://www.googleapis.com/drive/v3/drives/{SHARED_DRIVE_ID}?supportsAllDrives=true")
if d:
    print(f"     → name={d.get('name')}")

# 2. List the shared drive ROOT contents
files = test("GET files in shared drive root",
    f"https://www.googleapis.com/drive/v3/files"
    f"?corpora=drive&driveId={SHARED_DRIVE_ID}&includeItemsFromAllDrives=true"
    f"&supportsAllDrives=true&pageSize=15"
    f"&q=%27{SHARED_DRIVE_ID}%27%20in%20parents%20and%20trashed%3Dfalse"
    f"&fields=files(id,name,mimeType)")
if files:
    for f in files.get("files", []):
        print(f"     → {f['name']}")

# 3. List ALL drives the SA knows about
drives = test("GET /drives (list all drives SA can see)",
    "https://www.googleapis.com/drive/v3/drives?pageSize=25&fields=drives(id,name)")
if drives:
    for dr in drives.get("drives", []):
        print(f"     → {dr.get('name')} ({dr.get('id')})")

# 4. Also test the older folder-mode folder if configured
print(f"\ndriveFolderId setting = {s.get('driveFolderId')}")
if s.get("driveFolderId"):
    test("GET files/{driveFolderId}",
        f"https://www.googleapis.com/drive/v3/files/{s['driveFolderId']}"
        "?fields=id,name&supportsAllDrives=true")
