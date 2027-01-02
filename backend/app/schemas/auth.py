"""FacePress — Auth & Audit Log Pydantic Schemas (F2.3–F2.4)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    """Payload permintaan login."""

    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=256)


class UserPublic(BaseModel):
    """Representasi publik akun pengguna (tanpa ``password_hash``)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    role: str
    is_active: bool
    must_change_password: bool
    last_login_at: datetime | None


class TokenResponse(BaseModel):
    """Respons autentikasi setelah login atau refresh token berhasil."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    csrf_token: str
    user: UserPublic


class AuditLogPublic(BaseModel):
    """Representasi read-only satu baris audit log."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: str | None
    detail: dict[str, Any] | None
    ip: str | None
    occurred_at: datetime


class AuditLogListResponse(BaseModel):
    """Respons daftar audit log terpaginasi."""

    items: list[AuditLogPublic]
    page: int
    page_size: int
    total: int
