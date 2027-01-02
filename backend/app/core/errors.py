"""FacePress — Standardized API Errors & Handlers (F2.1).

Menghasilkan format error konsisten sesuai docs/API_SPECIFICATION.md:
``{"error": {"code": "...", "message": "...", "details": null}, "request_id": "..."}``
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Exception aplikasi terstruktur yang dipetakan ke respons HTTP JSON."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


def get_request_id(request: Request) -> str:
    """Ambil request ID aktif dari ``request.state`` atau buat baru."""
    req_id = getattr(request.state, "request_id", None)
    if isinstance(req_id, str) and req_id:
        return req_id
    new_id = str(uuid.uuid4())
    request.state.request_id = new_id
    return new_id


def error_response(
    request: Request,
    *,
    code: str,
    message: str,
    status_code: int,
    details: Any = None,
) -> JSONResponse:
    """Bangun JSONResponse error sesuai kontrak API FacePress."""
    req_id = get_request_id(request)
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            },
            "request_id": req_id,
        },
        headers={"X-Request-ID": req_id},
    )


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Menetapkan ``X-Request-ID`` unik pada setiap permintaan HTTP."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get("X-Request-ID", "").strip()
        req_id = incoming if incoming and len(incoming) <= 128 else str(uuid.uuid4())
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response


def register_exception_handlers(app: FastAPI) -> None:
    """Daftarkan handler exception standar tanpa membocorkan stack trace."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(
            request,
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error_response(
            request,
            code="VALIDATION_ERROR",
            message="Data permintaan tidak valid.",
            status_code=422,
            details=exc.errors(),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        status_to_code = {
            401: "TOKEN_EXPIRED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            413: "FILE_TOO_LARGE",
            415: "UNSUPPORTED_MEDIA",
            429: "RATE_LIMITED",
        }
        code = status_to_code.get(exc.status_code, "HTTP_ERROR")
        message = str(exc.detail) if exc.detail else "Permintaan gagal diproses."
        return error_response(request, code=code, message=message, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = get_request_id(request)
        logger.exception("Unhandled error [request_id=%s]: %s", req_id, type(exc).__name__)
        return error_response(
            request,
            code="INTERNAL_ERROR",
            message="Terjadi kesalahan internal pada server.",
            status_code=500,
        )
