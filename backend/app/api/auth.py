"""FacePress — Authentication HTTP Endpoints (F2.3).

Endpoint:
- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- POST /api/v1/auth/logout
- GET  /api/v1/auth/me
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.api.deps import AuthSvc, CurrentUser, DbSession
from app.core.errors import AppError
from app.core.security import verify_csrf_token
from app.schemas.auth import LoginRequest, TokenResponse, UserPublic
from app.schemas.users import ChangePasswordRequest, MessageResponse
from app.services.auth_service import AuthenticationError
from app.services.user_service import UserService, UserServiceError

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "refresh_token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


def _set_auth_cookies(
    response: Response,
    *,
    refresh_token: str,
    csrf_token: str,
    max_age_seconds: int,
    secure: bool,
) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age_seconds,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age_seconds,
        httponly=False,
        secure=secure,
        samesite="strict",
        path="/api/v1/auth",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/api/v1/auth")


def _require_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get(CSRF_HEADER_NAME)
    if not verify_csrf_token(cookie_token, header_token):
        raise AppError(
            code="FORBIDDEN",
            message="Validasi CSRF token gagal.",
            status_code=403,
        )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    auth_service: AuthSvc,
) -> TokenResponse:
    """Autentikasi username/password, terbitkan access token dan refresh cookie."""
    limiter = request.app.state.auth_rate_limiter
    ip = _client_ip(request)
    rate_key = f"login:{ip or 'unknown'}:{payload.username.strip().lower()}"
    if not limiter.allow(rate_key):
        raise AppError(
            code="RATE_LIMITED",
            message="Terlalu banyak percobaan login. Silakan coba lagi nanti.",
            status_code=429,
        )

    try:
        tokens = auth_service.login(
            db,
            username=payload.username,
            password=payload.password,
            ip=ip,
        )
    except AuthenticationError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=401) from exc

    settings = request.app.state.settings
    _set_auth_cookies(
        response,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        max_age_seconds=settings.refresh_token_expire_days * 86400,
        secure=settings.app_env == "production",
    )
    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        csrf_token=tokens.csrf_token,
        user=UserPublic.model_validate(tokens.user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    auth_service: AuthSvc,
) -> TokenResponse:
    """Rotasi refresh token dan terbitkan access token baru (wajib CSRF header)."""
    _require_csrf(request)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    try:
        tokens = auth_service.refresh(db, raw_refresh_token=raw_refresh, ip=_client_ip(request))
    except AuthenticationError as exc:
        _clear_auth_cookies(response)
        raise AppError(code=exc.code, message=exc.message, status_code=401) from exc

    settings = request.app.state.settings
    _set_auth_cookies(
        response,
        refresh_token=tokens.refresh_token,
        csrf_token=tokens.csrf_token,
        max_age_seconds=settings.refresh_token_expire_days * 86400,
        secure=settings.app_env == "production",
    )
    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        csrf_token=tokens.csrf_token,
        user=UserPublic.model_validate(tokens.user),
    )


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    db: DbSession,
    auth_service: AuthSvc,
) -> Response:
    """Cabut sesi refresh token dan hapus cookie autentikasi (wajib CSRF header)."""
    _require_csrf(request)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    auth_service.logout(db, raw_refresh_token=raw_refresh, ip=_client_ip(request))
    _clear_auth_cookies(response)
    response.status_code = 204
    return response


@router.get("/me", response_model=UserPublic)
def get_me(current_user: CurrentUser) -> UserPublic:
    """Kembalikan profil akun pengguna yang sedang login (tanpa data sensitif)."""
    return UserPublic.model_validate(current_user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    db: DbSession,
    current_user: CurrentUser,
) -> MessageResponse:
    """Ubah kata sandi pengguna aktif dan cabut seluruh refresh token lama."""
    svc = UserService()
    try:
        svc.change_password(
            db,
            user=current_user,
            old_password=payload.old_password,
            new_password=payload.new_password,
            ip=_client_ip(request),
        )
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    _clear_auth_cookies(response)
    return MessageResponse(message="Kata sandi berhasil diperbarui. Silakan login kembali.")
