from __future__ import annotations

import os
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]


def get_frontend_dist() -> Path:
    override = os.environ.get("FORGE_FRONTEND_DIST", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (WORKSPACE_ROOT / "frontend" / "dist").resolve()
