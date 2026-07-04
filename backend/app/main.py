"""
Capstone Group Matcher — FastAPI Application Entry Point.

Initializes the application, database pool, middleware,
and mounts all API routers.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_pool, close_pool
from app.routers import users, lobbies


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown events."""
    # ── Startup ──────────────────────────────────────────────────
    await init_pool()
    yield
    # ── Shutdown ─────────────────────────────────────────────────
    await close_pool()


settings = get_settings()

app = FastAPI(
    title="Capstone Group Matcher",
    description=(
        "Automated team formation platform for 4th-year IT students. "
        "Facilitates capstone group matching aligned with the 17 UN SDGs."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS Middleware ──────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount Routers ────────────────────────────────────────────────

app.include_router(users.router)
app.include_router(lobbies.router)


# ── Health Check ─────────────────────────────────────────────────

@app.get("/health", tags=["system"])
async def health_check():
    return {"status": "healthy"}
