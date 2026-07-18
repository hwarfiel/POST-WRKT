"""FastAPI application entrypoint.

Wires the feature routers together, exposes a health check, and (for local dev)
creates tables on startup. In production the schema is managed by Alembic and the
``init_db`` call is a harmless no-op against an already-migrated database.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import (
    admin,
    auth,
    discover,
    feed,
    notifications,
    posts,
    profiles,
    social,
)

_settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: ensure tables exist. Production relies on Alembic.
    init_db()
    yield


app = FastAPI(
    title="POST-WRKT API",
    version="0.1.0",
    summary="Daily photo-based fitness social app. 'BeReal for fitness.'",
    lifespan=lifespan,
)

# CORS: the web frontend is served from a different origin and calls this API
# from the browser. Auth uses Bearer tokens (not cookies), so credentials are off
# and a wildcard origin is safe; set CORS_ORIGINS to lock it down per environment.
_cors = _settings.cors_origins.strip()
_allow_origins = ["*"] if _cors == "*" else [o.strip() for o in _cors.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth, profiles, posts, feed, social, discover, notifications, admin):
    app.include_router(r.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    """Liveness probe with the active environment name."""
    return {"status": "ok", "env": _settings.env}


@app.get("/onboarding/definition", tags=["meta"])
def natty_definition() -> dict:
    """One-line NATTY/NOT-NATTY definition shown on first launch.

    Required by the brand decision: the label is a *proxy* for authenticity, not
    proof — in-app capture can be spoofed, so it is not marketed as tamper-proof.
    """
    return {
        "natty": "NATTY = shot live in-app (green tag).",
        "not_natty": "NOT-NATTY = uploaded from your camera roll (red tag).",
        "disclaimer": (
            "The badge is a proxy for authenticity, not proof. In-app capture "
            "can be spoofed; it is not tamper-proof."
        ),
    }
