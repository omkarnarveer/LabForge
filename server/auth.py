"""Production local authentication (scrypt + HMAC-SHA256 session cookies + audit identity)."""
import hashlib
import hmac
import secrets
import time
from typing import Optional

from .security import sign_payload, verify_signed_token

COOKIE_NAME = "labforge_session"
SESSION_TTL = 12 * 3600  # 12 hours


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    try:
        salt = bytes.fromhex(parts[1])
        expected = bytes.fromhex(parts[2])
    except ValueError:
        return False
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return hmac.compare_digest(dk, expected)


def issue_session_token(username: str, role: str = "admin") -> str:
    return sign_payload({
        "typ": "session",
        "sub": username,
        "role": role,
        "exp": int(time.time() + SESSION_TTL),
    })


def verify_session_token(token: Optional[str]) -> Optional[dict]:
    if not token:
        return None
    payload = verify_signed_token(token)
    if not payload or payload.get("typ") != "session":
        return None
    return payload
