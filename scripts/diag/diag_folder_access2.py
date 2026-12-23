#!/usr/bin/env python3
"""Diagnostic 2: compare problem folder vs working folders in the shared drive.

Checks:
  1. Shared drive restrictions (domainUsersOnly, etc.)
  2. Parent folder chain permissions (PILIHAN -> user subfolder -> raw -> project)
  3. Other folders of the same user (UMUM etc.)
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
PROJECT_ID = "PRJ-128829"
USER_ID = "cmpl0xwff0000l504aqdddxi2"


def fetch_settings():
    sql = ("SELECT driveServiceAccountKey, driveMode, driveSharedDriveId, "
           "driveAdminEmail FROM settings WHERE id = 'main' LIMIT 1")
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=90)
    if out.returncode != 0:
        print("wrangler2 stderr:", out.stderr[:500]); raise SystemExit(1)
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


def show_folder(token, fid, label):
    auth = {"Authorization": f"Bearer {token}"}
    st, b = http("GET", f"https://www.googleapis.com/drive/v3/files/{fid}"
        "?fields=id,name,parents,driveId,permissionIds,shared&supportsAllDrives=true", auth)
    print(f"\n[{label}] GET files/{fid}")
    if st != 200:
        print(f"  -> HTTP {st}: {b[:200]}"); return
    meta = json.loads(b)
    print(f"  -> name={meta.get('name')} parents={meta.get('parents')} driveId={meta.get('driveId')}")
    st, b = http("GET", f"https://www.googleapis.com/drive/v3/files/{fid}/permissions"
        "?fields=permissions(id,type,role,emailAddress,allowFileDiscovery)&supportsAllDrives=true", auth)
    if st == 200:
        perms = json.loads(b).get("permissions", [])
        print(f"  -> {len(perms)} permissions:")
        for p in perms:
            print(f"     type={p.get('type')} role={p.get('role')} allowFileDiscovery={p.get('allowFileDiscovery')} email={p.get('emailAddress','-')}")
    else:
        print(f"  -> permissions HTTP {st}")


def main():
    s = fetch_settings()
    token = mint_access_token(s["driveServiceAccountKey"])
    auth = {"Authorization": f"Bearer {token}"}

    # 1. Shared drive restrictions
    print("=== Shared Drive restrictions ===")
    st, b = http("GET", f"https://www.googleapis.com/drive/v3/drives/{s['driveSharedDriveId']}"
        "?fields=id,name,restrictions", auth)
    if st == 200:
        d = json.loads(b)
        print(f"name={d.get('name')}")
        print(f"restrictions={json.dumps(d.get('restrictions', {}), indent=2)}")
    else:
        print(f"HTTP {st}: {b[:300]}")

    # 2. All folders for this user in this project (from DB)
    print(f"\n=== drive_folders for {PROJECT_ID} / user suffix {USER_ID[-8:]} ===")
    sql = (f"SELECT folderId, name, link FROM drive_folders WHERE projectId='{PROJECT_ID}' "
           f"AND folderId LIKE '%{USER_ID}%'")
    out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=90)
    rows = json.loads(out.stdout)[0]["results"]
    print(f"{len(rows)} folder rows for this user")
    for r in rows:
        print(f"  {r['folderId']} -> {r['name']} : {r['link']}")

    # 3. Parent folders (raw + main project folder)
    sql2 = (f"SELECT folderId, name, link FROM drive_folders WHERE projectId='{PROJECT_ID}' "
            f"AND parentFolderId IS NULL")
    out = subprocess.run(DB_CMD + ["--command", sql2], capture_output=True, text=True, timeout=90)
    parents = json.loads(out.stdout)[0]["results"]
    print(f"\n=== parent folders of project {PROJECT_ID} ===")
    for r in parents:
        print(f"  {r['folderId']} -> {r['name']} : {r['link']}")

    # 4. Show permission details for key folders
    print("\n=== permission details ===")
    # PILIHAN
    show_folder(token, PILIHAN_ID, "PILIHAN (problem)")
    # user subfolder (parent of PILIHAN)
    show_folder(token, "1eCOn0_7X7PQFuAkdaXcQh49ZnkA8iret", "USER SUBFOLDER (parent)")
    # raw folder of project — parse drive id from its link
    for r in parents:
        if r['folderId'] == 'raw':
            import re
            m = re.search(r'/folders/([a-zA-Z0-9_-]+)', r['link'])
            if m:
                show_folder(token, m.group(1), "RAW parent folder")

    print("\nDiagnostic complete.")


if __name__ == "__main__":
    main()
