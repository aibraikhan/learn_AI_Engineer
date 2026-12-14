from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone

_SAFE_REQ_ID = re.compile(r"^[A-Za-z0-9._-]{4,64}$")
logger = logging.getLogger("forge.http")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def resolve_request_id(incoming: str | None) -> str:
    candidate = (incoming or "").strip()
    if candidate and _SAFE_REQ_ID.match(candidate):
        return candidate
    return uuid.uuid4().hex[:16]


def emit_request_log(
    *,
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    latency_ms: float,
    actor_id: str | None = None,
) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": "warning" if status_code >= 400 else "info",
        "request_id": request_id,
        "method": method,
        "path": path,
        "status": status_code,
        "latency_ms": round(latency_ms, 2),
        "actor_id": actor_id or "anonymous",
    }
    logger.info(json.dumps(record, ensure_ascii=False))
