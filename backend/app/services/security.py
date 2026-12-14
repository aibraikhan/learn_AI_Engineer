from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse

from fastapi import Request

from ..db.engine import DEFAULT_OWNER_ID
from . import audit

SESSION_COOKIE_NAME = "forge_session"
SESSION_TTL_SECONDS = 12 * 3600
MIN_PROD_PASSWORD_LEN = 12


def is_production() -> bool:
    return os.environ.get("FORGE_ENV", "local").strip().lower() == "production"


def get_owner_password() -> str:
    return os.environ.get("FORGE_OWNER_PASSWORD", "").strip()


def is_auth_required() -> bool:
    return is_production() or bool(get_owner_password())


def check_production_readiness() -> str | None:
    if not is_production():
        return None
    pwd = get_owner_password()
    if len(pwd) < MIN_PROD_PASSWORD_LEN:
        return (
            "Server misconfigured: FORGE_OWNER_PASSWORD (>= 12 characters) "
            "is required when FORGE_ENV=production."
        )
    return None


def verify_owner_password(candidate: str, salt: bytes) -> bool:
    expected = get_owner_password()
    if not expected or not candidate:
        return False
    h_expected = hashlib.pbkdf2_hmac("sha256", expected.encode("utf-8"), salt, 310_000)
    h_candidate = hashlib.pbkdf2_hmac("sha256", candidate.encode("utf-8"), salt, 310_000)
    return hmac.compare_digest(h_candidate, h_expected)


def hash_user_password(password: str) -> tuple[str, str]:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return digest.hex(), salt.hex()


def verify_user_password(candidate: str, password_hash: str, password_salt: str) -> bool:
    if not candidate or not password_hash or not password_salt:
        return False
    try:
        salt = bytes.fromhex(password_salt)
        expected = bytes.fromhex(password_hash)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", candidate.encode("utf-8"), salt, 310_000)
    return hmac.compare_digest(actual, expected)


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def create_session(
    conn: sqlite3.Connection,
    client_ip: str,
    user_agent: str,
    *,
    user_id: str = DEFAULT_OWNER_ID,
) -> str:
    secret = audit.get_signing_secret(conn)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=SESSION_TTL_SECONDS)
    now_iso = now.isoformat()
    expires_iso = expires.isoformat()

    conn.execute("DELETE FROM active_sessions WHERE expires_at <= ?", (now_iso,))

    sid = secrets.token_urlsafe(24)
    ip_hash = audit.hash_actor_ip(secret, client_ip)
    conn.execute(
        """
        INSERT INTO active_sessions (sid, user_id, created_at, expires_at, ip_hash, user_agent)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (sid, user_id, now_iso, expires_iso, ip_hash, (user_agent or "")[:120]),
    )

    payload = json.dumps(
        {"sid": sid, "uid": user_id, "exp": int(expires.timestamp())},
        separators=(",", ":"),
    ).encode("utf-8")
    payload_b64 = _b64u_encode(payload)
    sig = hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64u_encode(sig)}"


def verify_session_context(
    conn: sqlite3.Connection,
    cookie_val: str | None,
) -> tuple[str, str] | None:
    if not cookie_val or "." not in cookie_val:
        return None
    parts = cookie_val.split(".", 1)
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts

    secret = audit.get_signing_secret(conn)
    expected_sig = _b64u_encode(
        hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None

    try:
        data = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None

    sid = str(data.get("sid") or "")
    exp_ts = int(data.get("exp") or 0)
    if not sid or exp_ts <= int(time.time()):
        return None

    row = conn.execute(
        "SELECT sid, user_id, expires_at FROM active_sessions WHERE sid = ?", (sid,)
    ).fetchone()
    if row is None:
        return None

    try:
        exp_dt = datetime.fromisoformat(str(row["expires_at"]))
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        if exp_dt <= datetime.now(timezone.utc):
            conn.execute("DELETE FROM active_sessions WHERE sid = ?", (sid,))
            return None
    except ValueError:
        return None

    user_id = str(row["user_id"] or DEFAULT_OWNER_ID)
    return sid, user_id


def verify_session(conn: sqlite3.Connection, cookie_val: str | None) -> str | None:
    ctx = verify_session_context(conn, cookie_val)
    return ctx[0] if ctx is not None else None


def revoke_session(conn: sqlite3.Connection, sid: str) -> None:
    conn.execute("DELETE FROM active_sessions WHERE sid = ?", (sid,))


def revoke_all_sessions(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM active_sessions")


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, bucket: deque[float], cutoff: float) -> None:
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check(self, key: str, max_calls: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            self._prune(bucket, cutoff)
            if len(bucket) >= max_calls:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            return True, 0

    def allow(self, key: str, max_calls: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            self._prune(bucket, cutoff)
            if len(bucket) >= max_calls:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def record(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._buckets[key].append(now)

    def clear(self, key: str) -> None:
        with self._lock:
            self._buckets.pop(key, None)

    def reset_all(self) -> None:
        with self._lock:
            self._buckets.clear()


login_fail_limiter = SlidingWindowLimiter()
exec_limiter = SlidingWindowLimiter()
api_limiter = SlidingWindowLimiter()


def get_client_ip(request: Request) -> str:
    if os.environ.get("FORGE_TRUST_PROXY") == "1":
        fly_ip = request.headers.get("fly-client-ip")
        if fly_ip:
            return fly_ip.strip()
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_allowed_origins() -> list[str]:
    raw = os.environ.get("FORGE_ALLOWED_ORIGINS", "").strip()
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip()]
    if is_production():
        return []
    return [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]


def validate_csrf(request: Request, allowed_origins: list[str]) -> str | None:
    sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    if sec_fetch_site == "cross-site":
        return "CSRF protection: cross-site requests are blocked."

    origin = (request.headers.get("origin") or "").strip()
    if origin:
        parsed_origin = urlparse(origin)
        origin_netloc = parsed_origin.netloc.lower()
        req_host = (request.headers.get("host") or request.url.netloc or "").lower()
        allowed_netlocs = {urlparse(o).netloc.lower() for o in allowed_origins if o}
        if origin_netloc != req_host and origin_netloc not in allowed_netlocs:
            return "CSRF protection: untrusted request Origin."

    marker = (request.headers.get("x-forge-requested-with") or "").strip()
    if marker not in {"ForgeStudio", "XMLHttpRequest"}:
        return "CSRF protection: missing X-Forge-Requested-With header."

    return None


def mask_secret(value: str) -> str:
    clean = (value or "").strip()
    if not clean:
        return ""
    if len(clean) >= 8:
        return f"{clean[:4]}••••{clean[-4:]}"
    return "••••"


_ALWAYS_BLOCKED_HOSTS = {
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
}

_ALWAYS_BLOCKED_CIDRS = [
    ipaddress.ip_network("169.254.0.0/16"),  # AWS/GCP/Azure link-local metadata
    ipaddress.ip_network("100.64.0.0/10"),   # Carrier-grade NAT / Alibaba metadata
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("fe80::/10"),
]


def _check_ip_obj(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address, allow_private: bool) -> str | None:
    if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
        return f"SSRF protection: blocked link-local or unspecified IP ({ip_obj})."
    for net in _ALWAYS_BLOCKED_CIDRS:
        if ip_obj in net:
            return f"SSRF protection: blocked internal metadata CIDR ({ip_obj})."
    if not allow_private and (ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_reserved):
        return (
            f"SSRF protection: private/loopback LLM endpoint ({ip_obj}) is blocked in production "
            "(set FORGE_ALLOW_PRIVATE_LLM_URLS=1 to override)."
        )
    return None


def validate_outbound_llm_url(url: str) -> str | None:
    raw = (url or "").strip()
    if not raw:
        return "Base URL не задан."

    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return "SSRF protection: разрешены только корректные http:// или https:// URL."

    host = parsed.hostname.strip().lower()
    if host in _ALWAYS_BLOCKED_HOSTS:
        return f"SSRF protection: blocked metadata host ({host})."

    allow_private = (not is_production()) or (os.environ.get("FORGE_ALLOW_PRIVATE_LLM_URLS") == "1")
    if not allow_private and (host == "localhost" or host.endswith(".localhost") or host.endswith(".local")):
        return (
            "SSRF protection: localhost LLM URLs are blocked in production "
            "(use Gemini or set FORGE_ALLOW_PRIVATE_LLM_URLS=1)."
        )

    # Check literal IP first
    try:
        ip_literal = ipaddress.ip_address(host)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        return _check_ip_obj(ip_literal, allow_private)

    # Check DNS resolution if hostname resolves locally
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        for info in infos:
            addr = info[4][0]
            try:
                ip_resolved = ipaddress.ip_address(addr.split("%")[0])
            except ValueError:
                continue
            err = _check_ip_obj(ip_resolved, allow_private)
            if err:
                return err
    except socket.gaierror:
        # Unresolvable hosts will fail gracefully in httpx
        pass

    return None
