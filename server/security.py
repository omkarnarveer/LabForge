"""Cryptographic tokens, MAC normalization, and 3-layer Wipe safety guardrails."""
import base64
import hashlib
import hmac
import json
import re
import time
from typing import Iterable, List, Optional, Tuple

from .config import HOST_MAC, SECRET_KEY

_MAC_RE = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")


def normalize_mac(raw: str) -> str:
    if not raw:
        return ""
    cleaned = re.sub(r"[^0-9A-Fa-f]", "", raw).upper()
    if len(cleaned) != 12:
        return raw.strip().upper()
    return ":".join(cleaned[i : i + 2] for i in range(0, 12, 2))


def is_valid_mac(mac: str) -> bool:
    return bool(_MAC_RE.match(normalize_mac(mac)))


def _b64enc(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64dec(data: str) -> bytes:
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad)


def sign_payload(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    body = _b64enc(raw)
    sig = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64enc(sig)}"


def verify_signed_token(token: str) -> Optional[dict]:
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    body, sig_b64 = parts
    expected = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64enc(expected), sig_b64):
        return None
    try:
        payload = json.loads(_b64dec(body).decode("utf-8"))
    except Exception:
        return None
    exp = payload.get("exp")
    if exp is not None and time.time() > float(exp):
        return None
    return payload


def issue_boot_token(job_id: str, mac: str, ttl_seconds: int = 3600) -> str:
    return sign_payload({
        "typ": "boot",
        "job": job_id,
        "mac": normalize_mac(mac),
        "exp": int(time.time() + ttl_seconds),
    })


def get_excluded_macs(conn) -> set:
    rows = conn.execute("SELECT mac_address FROM exclusion_list").fetchall()
    macs = {normalize_mac(r["mac_address"]) for r in rows}
    macs.add(normalize_mac(HOST_MAC))
    prot_rows = conn.execute("SELECT mac_address FROM machines WHERE is_protected = 1").fetchall()
    macs.update(normalize_mac(r["mac_address"]) for r in prot_rows)
    return macs


def is_mac_excluded(conn, mac: str) -> Tuple[bool, str]:
    nm = normalize_mac(mac)
    if nm == normalize_mac(HOST_MAC):
        return True, "Control Server host MAC (immutable)"
    row = conn.execute(
        "SELECT label FROM exclusion_list WHERE mac_address = ?", (nm,)
    ).fetchone()
    if row:
        return True, f"Exclusion list: {row['label']}"
    mrow = conn.execute(
        "SELECT protect_reason FROM machines WHERE mac_address = ? AND is_protected = 1", (nm,)
    ).fetchone()
    if mrow:
        return True, mrow["protect_reason"] or "Protected workstation"
    return False, ""


def issue_wipe_challenge(
    conn, lab_id: str, lab_name: str, typed_name: str, target_macs: Iterable[str]
) -> Tuple[bool, dict]:
    if typed_name.strip() != lab_name.strip():
        return False, {"error": f"Lab name confirmation mismatch. Type exactly: {lab_name}"}

    normalized = [normalize_mac(m) for m in target_macs if m and m.strip() != "*"]
    if not normalized:
        return False, {"error": "Explicit non-empty MAC allowlist required (wildcards rejected)."}

    excluded_set = get_excluded_macs(conn)
    allowed: List[str] = []
    skipped: List[str] = []
    for mac in dict.fromkeys(normalized):
        if mac in excluded_set:
            skipped.append(mac)
        else:
            allowed.append(mac)

    if not allowed:
        return False, {"error": "All selected targets are protected/excluded. Nothing to wipe."}

    digest = hashlib.sha256(",".join(sorted(allowed)).encode("utf-8")).hexdigest()[:16]
    exp = int(time.time() + 120)
    token = sign_payload({
        "typ": "wipe_confirm",
        "lab_id": lab_id,
        "lab_name": lab_name,
        "macs_hash": digest,
        "count": len(allowed),
        "exp": exp,
    })
    return True, {
        "challengeToken": token,
        "expiresAt": exp,
        "allowedMacs": allowed,
        "excludedMacs": skipped,
        "macsHash": digest,
    }


def verify_wipe_execution(
    conn,
    challenge_token: str,
    lab_id: str,
    lab_name: str,
    acknowledged: bool,
    target_macs: Iterable[str],
) -> Tuple[bool, dict]:
    if not acknowledged:
        return False, {"error": "Destructive acknowledgement checkbox must be confirmed."}

    payload = verify_signed_token(challenge_token)
    if not payload or payload.get("typ") != "wipe_confirm":
        return False, {"error": "Invalid or expired wipe confirmation token (120s TTL)."}

    if payload.get("lab_id") != lab_id or payload.get("lab_name") != lab_name:
        return False, {"error": "Challenge token does not match target lab."}

    normalized = list(dict.fromkeys(normalize_mac(m) for m in target_macs if m and m.strip() != "*"))
    if not normalized:
        return False, {"error": "Explicit MAC allowlist required."}

    excluded_set = get_excluded_macs(conn)
    violating = [m for m in normalized if m in excluded_set]
    if violating:
        return False, {"error": f"Blocked protected/excluded MAC(s): {', '.join(violating)}"}

    digest = hashlib.sha256(",".join(sorted(normalized)).encode("utf-8")).hexdigest()[:16]
    if digest != payload.get("macs_hash"):
        return False, {"error": "Target MAC list changed after confirmation challenge."}

    return True, {"verifiedMacs": normalized, "proofHash": digest}
