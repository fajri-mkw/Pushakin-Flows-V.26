#!/usr/bin/env python3
"""Diagnostic 3: shared drive members + try to disable driveMembersOnly.

Steps:
  1. List permissions ON the shared drive (shows membership incl. inherited).
  2. Try drives.update restrictions.driveMembersOnly=false (as SA).
  3. If that fails with 403, report what's needed.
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


def fetch_settings():
    sql = ("SELECT driveServiceAccountKey, driveSharedDriveId FROM settings WHERE id = 'main' LIMIT 1")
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
    drive_id = s["driveSharedDriveId"]
    token = mint_access_token(s["driveServiceAccountKey"])
    auth = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # 1. Who are the shared drive members (permissions on the drive object)?
    print("=== Shared drive permissions (members) ===")
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}/permissions"
        "?fields=permissions(id,type,role,emailAddress)&useDomainAdminAccess=false", auth)
    print(f"HTTP {st}")
    if st == 200:
        for p in json.loads(b).get("permissions", []):
            print(f"  type={p.get('type')} role={p.get('role')} email={p.get('emailAddress','-')}")
    else:
        print(b[:300])

    # 2. Try to update restrictions: driveMembersOnly=false
    print("\n=== TRY drives.update driveMembersOnly=false ===")
    payload = {"restrictions": {"driveMembersOnly": False}}
    st, b = http("PATCH",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}"
        "?fields=id,name,restrictions", auth, json.dumps(payload).encode())
    print(f"HTTP {st}")
    print(b[:400])

    # 3. Confirm current state
    print("\n=== Final shared drive state ===")
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}?fields=name,restrictions", auth)
    print(f"HTTP {st}")
    print(b[:400])


if __name__ == "__main__":
    main()
