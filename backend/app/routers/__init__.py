from __future__ import annotations

from . import admin, ai, auth, boss, health, lessons, notebook, reviews, roadmap, security

ALL_ROUTERS = (
    health.router,
    auth.router,
    admin.router,
    security.router,
    roadmap.router,
    lessons.router,
    notebook.router,
    reviews.router,
    boss.router,
    ai.router,
)

__all__ = ["ALL_ROUTERS"]
