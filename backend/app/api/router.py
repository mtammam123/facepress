"""FacePress — Root API v1 Router (F2.1)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.users import router as users_router


def build_api_router() -> APIRouter:
    """Rangkai seluruh router API v1."""
    api_router = APIRouter()
    api_router.include_router(health_router)
    api_router.include_router(auth_router)
    api_router.include_router(users_router)
    api_router.include_router(audit_router)
    return api_router
