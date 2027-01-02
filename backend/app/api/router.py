"""FacePress — Root API v1 Router (F2.1)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.health import router as health_router


def build_api_router() -> APIRouter:
    """Rangkai seluruh router API v1."""
    api_router = APIRouter()
    api_router.include_router(health_router)
    return api_router
