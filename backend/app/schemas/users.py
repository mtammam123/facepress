"""FacePress — User Management & Password Schemas (F2.3–F2.4)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.auth import UserPublic

AssignableRole = Literal["super_admin", "academic_admin", "lecturer", "student"]


class UserCreateRequest(BaseModel):
    """Payload pembuatan akun pengguna baru."""

    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=10, max_length=256)
    role: AssignableRole
    must_change_password: bool = True


class UserUpdateRequest(BaseModel):
    """Payload pembaruan akun pengguna."""

    username: str | None = Field(default=None, min_length=3, max_length=128)
    role: AssignableRole | None = None
    is_active: bool | None = None
    must_change_password: bool | None = None


class UserListResponse(BaseModel):
    """Respons daftar pengguna terpaginasi."""

    items: list[UserPublic]
    page: int
    page_size: int
    total: int


class ChangePasswordRequest(BaseModel):
    """Payload ganti kata sandi oleh pengguna sendiri."""

    old_password: str = Field(..., min_length=1, max_length=256)
    new_password: str = Field(..., min_length=10, max_length=256)


class ResetPasswordRequest(BaseModel):
    """Payload reset kata sandi oleh admin (opsional: kata sandi sementara eksplisit)."""

    temporary_password: str | None = Field(default=None, min_length=10, max_length=256)


class ResetPasswordResponse(BaseModel):
    """Respons reset kata sandi (mengembalikan ``temporary_password`` satu kali)."""

    user: UserPublic
    temporary_password: str
    sessions_revoked: int


class MessageResponse(BaseModel):
    """Respons konfirmasi sederhana."""

    message: str
