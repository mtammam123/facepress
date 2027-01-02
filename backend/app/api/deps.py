"""FacePress — FastAPI Dependencies (DB Session, Auth, RBAC) (F2.3–F2.4)."""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.database import build_engine, build_session_factory, session_dependency
from app.core.errors import AppError
from app.models.identity import User
from app.services.auth_service import AuthenticationError, AuthService
from app.services.rbac import AuthorizationError, ensure_roles


def get_auth_service(request: Request) -> AuthService:
    settings = request.app.state.settings
    return AuthService(
        jwt_secret=settings.jwt_secret,
        access_token_expire_minutes=settings.access_token_expire_minutes,
        refresh_token_expire_days=settings.refresh_token_expire_days,
    )


def get_db(request: Request) -> Generator[Session, None, None]:
    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        settings = request.app.state.settings
        engine = build_engine(settings.database_url)
        factory = build_session_factory(engine)
        request.app.state.engine = engine
        request.app.state.session_factory = factory
    yield from session_dependency(factory)


DbSession = Annotated[Session, Depends(get_db)]
AuthSvc = Annotated[AuthService, Depends(get_auth_service)]


def extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "").strip()
    if not auth_header.startswith("Bearer "):
        raise AppError(
            code="TOKEN_EXPIRED",
            message="Header Authorization Bearer diperlukan.",
            status_code=401,
        )
    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise AppError(
            code="TOKEN_EXPIRED",
            message="Access token kosong.",
            status_code=401,
        )
    return token


def get_current_user(request: Request, db: DbSession, auth_service: AuthSvc) -> User:
    token = extract_bearer_token(request)
    try:
        return auth_service.authenticate_access_token(db, token=token)
    except AuthenticationError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=401) from exc


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*allowed_roles: str) -> Callable[[CurrentUser], User]:
    """Factory dependency FastAPI untuk pembatasan akses berbasis peran (RBAC)."""
    allowed = frozenset(allowed_roles)

    def _checker(user: CurrentUser) -> User:
        try:
            ensure_roles(user.role, allowed)
        except AuthorizationError as exc:
            raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
        return user

    return _checker
