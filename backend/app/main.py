"""FacePress — FastAPI Application Factory (F2.1).

Memisahkan pembuatan instance ``FastAPI`` melalui ``create_app(settings)``
sehingga aman diuji tanpa efek samping global.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import build_api_router
from app.core.config import Settings, get_settings
from app.core.errors import RequestIDMiddleware, register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import SlidingWindowRateLimiter


def create_app(settings: Settings | None = None) -> FastAPI:
    """Buat dan konfigurasikan instance FastAPI FacePress."""
    configure_logging()
    cfg = settings or get_settings()

    is_prod = cfg.app_env == "production"
    app = FastAPI(
        title=cfg.app_name,
        version="0.1.0",
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )
    app.state.settings = cfg
    app.state.auth_rate_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60)

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(build_api_router(), prefix=cfg.api_prefix)
    return app
