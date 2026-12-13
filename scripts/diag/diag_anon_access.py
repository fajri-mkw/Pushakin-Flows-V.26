#!/usr/bin/env python3
"""Diagnostic 5: verify anonymous link access to files in the shared drive.

  1. List files inside the PILIHAN folder (via SA).
  2. For the first file, test ANONYMOUS access (no auth) to webContentLink /
     uc?export=download — proves/disproves whether link sharing is effective.
  3. Also check the `inherited` flag of the anyone-permission on PILIHAN.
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
PILIHAN_ID = "1dsO3HAPVufSMZIktlS1ZTu4Cv-KxHrj5"


def fetch_settings():
    sql = "SELECT driveServiceAccountKey, driveSharedDriveId FROM settings WHERE id = 'main' LIMIT 1"
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=90)
    return json.loads(out.stdout)[0]["results"][0]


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


def http(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    s = fetch_settings()
    token = mint_access_token(s["driveServiceAccountKey"])
    auth = {"Authorization": f"Bearer {token}"}

    # 1. List files in PILIHAN
    print("=== Files inside PILIHAN folder ===")
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/files?q=%27{PILIHAN_ID}%27+in+parents+and+trashed%3Dfalse"
        "&fields=files(id,name,mimeType,webViewLink,webContentLink,permissions(id,type,role))&pageSize=10&supportsAllDrives=true"
        "&includeItemsFromAllDrives=true", auth)
    print(f"HTTP {st}")
    files = json.loads(b).get("files", []) if st == 200 else []
    print(f"{len(files)} file(s)")
    test_file = None
    for f in files:
        print(f"  {f.get('name')}  id={f.get('id')}")
        print(f"    perms={[(p.get('type'), p.get('role')) for p in (f.get('permissions') or [])]}")
        test_file = test_file or f

    # 2. inherited flag on PILIHAN's anyone permission
    print("\n=== PILIHAN anyone-permission inherited flag ===")
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/files/{PILIHAN_ID}/permissions"
        "?fields=permissions(id,type,role,inherited)&supportsAllDrives=true", auth)
    if st == 200:
        for p in json.loads(b).get("permissions", []):
            print(f"  type={p.get('type')} role={p.get('role')} inherited={p.get('inherited')}")

    # 3. Anonymous access test
    if test_file:
        fid = test_file["id"]
        print(f"\n=== ANONYMOUS access test for file {test_file.get('name')} ===")
        # webViewLink
        st, b = http("GET", f"https://drive.google.com/file/d/{fid}/view", {})
        print(f"  GET /file/d/{fid}/view (no auth) -> HTTP {st}")
        # webContentLink style download
        st, b = http("GET", f"https://drive.google.com/uc?export=download&id={fid}", {})
        snippet = b[:150].decode("utf-8", "replace")
        print(f"  GET uc?export=download (no auth) -> HTTP {st}")
        print(f"  body starts: {snippet[:120]!r}")

    print("\nDiagnostic complete.")


if __name__ == "__main__":
    main()
