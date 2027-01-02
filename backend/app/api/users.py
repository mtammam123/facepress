"""FacePress — User Management & Password Reset HTTP Endpoints (F2.3–F2.4).

Endpoint:
- GET    /api/v1/users
- GET    /api/v1/users/{id}
- POST   /api/v1/users
- PATCH  /api/v1/users/{id}
- DELETE /api/v1/users/{id} (soft delete)
- POST   /api/v1/users/{id}/reset-password
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.deps import DbSession, require_roles
from app.core.errors import AppError
from app.models.identity import User
from app.schemas.auth import UserPublic
from app.schemas.users import (
    ResetPasswordRequest,
    ResetPasswordResponse,
    UserCreateRequest,
    UserListResponse,
    UserUpdateRequest,
)
from app.services.rbac import ROLE_ACADEMIC_ADMIN, ROLE_SUPER_ADMIN, AuthorizationError
from app.services.user_service import UserService, UserServiceError

router = APIRouter(prefix="/users", tags=["users"])

AdminUser = Annotated[User, Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN))]


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


def _get_user_service() -> UserService:
    return UserService()


UserSvc = Annotated[UserService, Depends(_get_user_service)]


@router.get("", response_model=UserListResponse)
def list_users(
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    q: str | None = Query(default=None, max_length=128),
) -> UserListResponse:
    try:
        items, total = svc.list_users(
            db,
            actor=actor,
            role=role,
            is_active=is_active,
            search=q,
            page=page,
            page_size=page_size,
        )
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc

    return UserListResponse(
        items=[UserPublic.model_validate(u) for u in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{user_id}", response_model=UserPublic)
def get_user(
    user_id: uuid.UUID,
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
) -> UserPublic:
    try:
        target = svc.get_user(db, actor=actor, user_id=user_id)
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
    return UserPublic.model_validate(target)


@router.post("", response_model=UserPublic, status_code=201)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
) -> UserPublic:
    try:
        created = svc.create_user(
            db,
            actor=actor,
            username=payload.username,
            password=payload.password,
            role=payload.role,
            must_change_password=payload.must_change_password,
            ip=_client_ip(request),
        )
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
    return UserPublic.model_validate(created)


@router.patch("/{user_id}", response_model=UserPublic)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
) -> UserPublic:
    try:
        updated = svc.update_user(
            db,
            actor=actor,
            user_id=user_id,
            username=payload.username,
            role=payload.role,
            is_active=payload.is_active,
            must_change_password=payload.must_change_password,
            ip=_client_ip(request),
        )
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
    return UserPublic.model_validate(updated)


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: uuid.UUID,
    request: Request,
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
) -> Response:
    try:
        svc.deactivate_user(db, actor=actor, user_id=user_id, ip=_client_ip(request))
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
    return Response(status_code=204)


@router.post("/{user_id}/reset-password", response_model=ResetPasswordResponse)
def reset_password(
    user_id: uuid.UUID,
    request: Request,
    db: DbSession,
    actor: AdminUser,
    svc: UserSvc,
    payload: ResetPasswordRequest | None = None,
) -> ResetPasswordResponse:
    temp_pw = payload.temporary_password if payload is not None else None
    try:
        target, issued_password, revoked = svc.reset_password(
            db,
            actor=actor,
            user_id=user_id,
            temporary_password=temp_pw,
            ip=_client_ip(request),
        )
    except UserServiceError as exc:
        raise AppError(code=exc.code, message=exc.message, status_code=exc.status_code) from exc
    except AuthorizationError as exc:
        raise AppError(code="FORBIDDEN", message=str(exc), status_code=403) from exc
    return ResetPasswordResponse(
        user=UserPublic.model_validate(target),
        temporary_password=issued_password,
        sessions_revoked=revoked,
    )
