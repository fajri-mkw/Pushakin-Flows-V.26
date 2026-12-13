#!/usr/bin/env python3
"""Diagnostic 4: try domain-wide delegation (impersonate in-domain organizer)
to disable driveMembersOnly on the shared drive.

Tries sub=<dokhum2026> and reports result. Key stays in memory only.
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
ORGANIZER = "dokhum2026@uin-antasari.ac.id"


def fetch_settings():
    sql = "SELECT driveServiceAccountKey, driveSharedDriveId FROM settings WHERE id = 'main' LIMIT 1"
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=90)
    return json.loads(out.stdout)[0]["results"][0]


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def mint_access_token(sa_key_json: str, sub: str) -> str:
    key = json.loads(sa_key_json)
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    payload = b64url(json.dumps({
        "iss": key["client_email"],
        "scope": "https://www.googleapis.com/auth/drive",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now, "exp": now + 3600,
        "sub": sub,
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

    print(f"Trying DWD impersonation as {ORGANIZER} ...")
    try:
        token = mint_access_token(s["driveServiceAccountKey"], ORGANIZER)
    except urllib.error.HTTPError as e:
        print(f"  token mint FAILED: HTTP {e.code}")
        print(e.read()[:300])
        sys.exit(1)
    print("  token minted OK")

    # verify who we are
    st, b = http("GET", "https://www.googleapis.com/drive/v3/about?fields=user",
                 {"Authorization": f"Bearer {token}"})
    print(f"about -> HTTP {st}: {json.loads(b)['user']['emailAddress'] if st == 200 else b[:200]}")

    # check my role on the shared drive
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}?fields=id,name",
        {"Authorization": f"Bearer {token}"})
    print(f"drives.get -> HTTP {st}: {b[:200] if st != 200 else json.loads(b).get('name')}")

    # try updating the restriction
    print("\n=== PATCH driveMembersOnly=false (as delegated organizer) ===")
    st, b = http("PATCH",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}?fields=id,name,restrictions",
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json.dumps({"restrictions": {"driveMembersOnly": False}}).encode())
    print(f"HTTP {st}")
    print(b[:500])

    # final state
    print("\n=== Final shared drive restrictions ===")
    st, b = http("GET",
        f"https://www.googleapis.com/drive/v3/drives/{drive_id}?fields=name,restrictions",
        {"Authorization": f"Bearer {token}"})
    print(b[:500])


if __name__ == "__main__":
    main()
