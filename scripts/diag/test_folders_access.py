#!/usr/bin/env python3
"""Test accessibility of multiple Drive folders for PRJ-902667."""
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

FOLDERS = [
    ("ROOT 1.PRODUKSI", "1WuEXcKZnzi3Y2edQu79H_HimpehiLUNi"),
    ("Jamal/PHOTO (parent)", "1YnUhOh8-jG2VvuTid9TOXXMtH1Ltzjuf"),
    ("Jamal/PRIVATE", "13-xtiB4CXa4GDHu_nPyjxuKvjDG-sFoM"),
    ("Jamal/UMUM", "1Gphev6CBTc-aq7ySNIwYW6TsY9D4TL-0"),
    ("ROOT 2.PASCA", "1E2nJacD98caXJ8HGLn2PE6Uns--4SC2v"),
    ("Achmad/EDITORFOTO (parent)", "13dXc3orELS6mN47-P2LVr-uXGrB2B9eB"),
    ("Achmad/Foto (edited)", "1yDOyfhTR21xuO39u_LwMQZbT8Zt11qJ9"),
    ("Achmad/EDITORWEB (parent)", "1z9mSKmXXy6K-ZofGGwNQNQOzmMOpC9rA"),
    ("Achmad/Text (article)", "1v0hSbzGyizDHQpmYbL0evaYWhf_wm985"),
    ("Rahmi/TEMPLATE (parent)", "1RhqVbq4Fr1Qy0xIecwfV0CbUGfNPOWd1"),
    ("Rahmi/Template SM", "1QHLo-JHNa0FL8WJqJKxo9bm_va-j53Vq"),
    ("Fajrianor/REVIEW (parent)", "1rrZ4593B7y76vbvrFspxRWHw6ru1jl-e"),
    ("Fajrianor/Review", "1hbSqfoO8f3CezI2AueGoXGVsqFDcPXN_"),
]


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


sql = "SELECT driveServiceAccountKey FROM settings WHERE id = 'main' LIMIT 1"
out = subprocess.run(DB_CMD + ["--command", sql], capture_output=True, text=True, timeout=60)
sa_key = json.loads(out.stdout)[0]["results"][0]["driveServiceAccountKey"]
token = mint_access_token(sa_key)
print("token OK\n")

ok_count = 0
for label, fid in FOLDERS:
    req = urllib.request.Request(
        f"https://www.googleapis.com/drive/v3/files/{fid}"
        "?fields=id,name,mimeType&supportsAllDrives=true",
        headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            meta = json.loads(resp.read())
            print(f"OK    {label:30} ({meta.get('name')})")
            ok_count += 1
    except urllib.error.HTTPError as e:
        print(f"ERR {e.code} {label:30}")
    except Exception as e:
        print(f"ERR ??  {label:30} {e}")

print(f"\n{ok_count}/{len(FOLDERS)} accessible")
