"""FacePress — Health Check Endpoint (F2.1)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.errors import get_request_id

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(request: Request) -> dict[str, object]:
    """Kembalikan status hidup layanan, environment, dan konfigurasi runtime non-rahasia."""
    settings = request.app.state.settings
    return {
        "status": "ok",
        "app_env": settings.app_env,
        "ort_provider": settings.ort_provider,
        "liveness_mode": settings.liveness_mode,
        "request_id": get_request_id(request),
    }
