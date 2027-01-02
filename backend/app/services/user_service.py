"""FacePress — User & Password Management Service (F2.3–F2.4).

Tidak mengimpor FastAPI. Menegakkan aturan RBAC:
- ``super_admin`` mengelola seluruh peran produksi (termasuk admin lain).
- ``academic_admin`` hanya mengelola akun ``lecturer`` dan ``student``
  serta tidak boleh menaikkan peran menjadi admin.
- ``DELETE`` bersifat soft delete (``is_active = False``) untuk menjaga
  integritas riwayat presensi dan jejak audit.
"""

from __future__ import annotations

import secrets
import uuid

from sqlalchemy.orm import Session

from app.core.security import hash_password, validate_password_strength, verify_password
from app.models.identity import User
from app.repositories.user_repo import UserRepository
from app.services.audit_service import record_audit
from app.services.rbac import (
    ROLE_ACADEMIC_ADMIN,
    ROLE_LECTURER,
    ROLE_STUDENT,
    ROLE_SUPER_ADMIN,
    AuthorizationError,
)

SA_MANAGEABLE_ROLES = frozenset(
    {ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN, ROLE_LECTURER, ROLE_STUDENT}
)
AA_MANAGEABLE_ROLES = frozenset({ROLE_LECTURER, ROLE_STUDENT})


class UserServiceError(Exception):
    """Error domain manajemen pengguna yang dipetakan ke HTTP status oleh layer API."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _manageable_roles_for(actor_role: str) -> frozenset[str]:
    if actor_role == ROLE_SUPER_ADMIN:
        return SA_MANAGEABLE_ROLES
    if actor_role == ROLE_ACADEMIC_ADMIN:
        return AA_MANAGEABLE_ROLES
    raise AuthorizationError("Anda tidak memiliki izin mengelola akun pengguna.")


def _generate_temporary_password() -> str:
    return f"Fp-{secrets.token_urlsafe(12)}"


class UserService:
    """Orkestrasi CRUD pengguna (soft delete), change password, dan reset password."""

    def list_users(
        self,
        session: Session,
        *,
        actor: User,
        role: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        manageable = _manageable_roles_for(actor.role)
        if role is not None and role not in manageable:
            raise AuthorizationError("Anda tidak memiliki izin melihat peran tersebut.")
        repo = UserRepository(session)
        return repo.list_users(
            allowed_roles=manageable,
            role=role,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )

    def get_user(self, session: Session, *, actor: User, user_id: uuid.UUID) -> User:
        manageable = _manageable_roles_for(actor.role)
        repo = UserRepository(session)
        target = repo.get_by_id(user_id)
        if target is None:
            raise UserServiceError("NOT_FOUND", "Pengguna tidak ditemukan.", 404)
        if target.role not in manageable:
            raise AuthorizationError("Anda tidak memiliki izin mengakses pengguna ini.")
        return target

    def create_user(
        self,
        session: Session,
        *,
        actor: User,
        username: str,
        password: str,
        role: str,
        must_change_password: bool = True,
        ip: str | None = None,
    ) -> User:
        manageable = _manageable_roles_for(actor.role)
        if role not in manageable:
            raise AuthorizationError(
                f"Anda tidak memiliki izin membuat pengguna berperan '{role}'."
            )

        cleaned_username = username.strip()
        if not cleaned_username or " " in cleaned_username:
            raise UserServiceError(
                "VALIDATION_ERROR",
                "Username tidak boleh kosong atau mengandung spasi.",
                422,
            )

        try:
            validate_password_strength(password)
        except ValueError as exc:
            raise UserServiceError("VALIDATION_ERROR", str(exc), 422) from exc

        repo = UserRepository(session)
        if repo.get_by_username(cleaned_username) is not None:
            raise UserServiceError(
                "IN_USE",
                f"Username '{cleaned_username}' sudah digunakan.",
                409,
            )

        user = repo.create(
            username=cleaned_username,
            password_hash=hash_password(password),
            role=role,
            must_change_password=must_change_password,
        )
        record_audit(
            session,
            action="user.created",
            entity_type="user",
            actor_user_id=actor.id,
            entity_id=str(user.id),
            detail={"username": user.username, "role": user.role},
            ip=ip,
        )
        session.commit()
        return user

    def update_user(
        self,
        session: Session,
        *,
        actor: User,
        user_id: uuid.UUID,
        username: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
        must_change_password: bool | None = None,
        ip: str | None = None,
    ) -> User:
        manageable = _manageable_roles_for(actor.role)
        repo = UserRepository(session)
        target = repo.get_by_id(user_id)
        if target is None:
            raise UserServiceError("NOT_FOUND", "Pengguna tidak ditemukan.", 404)
        if target.role not in manageable:
            raise AuthorizationError("Anda tidak memiliki izin mengubah pengguna ini.")

        changes: dict[str, object] = {}

        if username is not None:
            cleaned = username.strip()
            if not cleaned or " " in cleaned:
                raise UserServiceError(
                    "VALIDATION_ERROR",
                    "Username tidak boleh kosong atau mengandung spasi.",
                    422,
                )
            existing = repo.get_by_username(cleaned)
            if existing is not None and existing.id != target.id:
                raise UserServiceError("IN_USE", f"Username '{cleaned}' sudah digunakan.", 409)
            if cleaned != target.username:
                changes["username"] = {"old": target.username, "new": cleaned}
                target.username = cleaned

        if role is not None:
            if role not in manageable:
                raise AuthorizationError(f"Anda tidak memiliki izin menetapkan peran '{role}'.")
            if role != target.role:
                changes["role"] = {"old": target.role, "new": role}
                target.role = role

        if is_active is not None:
            if not is_active and target.id == actor.id:
                raise UserServiceError(
                    "CONFLICT",
                    "Tidak dapat menonaktifkan akun sendiri.",
                    409,
                )
            if is_active != target.is_active:
                changes["is_active"] = {"old": target.is_active, "new": is_active}
                target.is_active = is_active
                if not is_active:
                    revoked = repo.revoke_all_user_sessions(target.id)
                    changes["sessions_revoked"] = revoked

        if must_change_password is not None and must_change_password != target.must_change_password:
            changes["must_change_password"] = {
                "old": target.must_change_password,
                "new": must_change_password,
            }
            target.must_change_password = must_change_password

        if changes:
            record_audit(
                session,
                action="user.updated",
                entity_type="user",
                actor_user_id=actor.id,
                entity_id=str(target.id),
                detail=changes,
                ip=ip,
            )
            session.commit()
        return target

    def deactivate_user(
        self,
        session: Session,
        *,
        actor: User,
        user_id: uuid.UUID,
        ip: str | None = None,
    ) -> User:
        """Soft delete akun pengguna (``is_active = False``) dan cabut seluruh sesinya."""
        manageable = _manageable_roles_for(actor.role)
        repo = UserRepository(session)
        target = repo.get_by_id(user_id)
        if target is None:
            raise UserServiceError("NOT_FOUND", "Pengguna tidak ditemukan.", 404)
        if target.role not in manageable:
            raise AuthorizationError("Anda tidak memiliki izin menonaktifkan pengguna ini.")
        if target.id == actor.id:
            raise UserServiceError("CONFLICT", "Tidak dapat menonaktifkan akun sendiri.", 409)

        target.is_active = False
        revoked = repo.revoke_all_user_sessions(target.id)
        record_audit(
            session,
            action="user.deactivated",
            entity_type="user",
            actor_user_id=actor.id,
            entity_id=str(target.id),
            detail={"username": target.username, "soft_delete": True, "sessions_revoked": revoked},
            ip=ip,
        )
        session.commit()
        return target

    def change_password(
        self,
        session: Session,
        *,
        user: User,
        old_password: str,
        new_password: str,
        ip: str | None = None,
    ) -> int:
        """Ubah kata sandi pengguna aktif dan cabut seluruh refresh token lama."""
        if not verify_password(old_password, user.password_hash):
            record_audit(
                session,
                action="auth.change_password_failed",
                entity_type="user",
                actor_user_id=user.id,
                entity_id=str(user.id),
                detail={"reason": "invalid_old_password"},
                ip=ip,
            )
            session.commit()
            raise UserServiceError("INVALID_CREDENTIALS", "Kata sandi lama tidak sesuai.", 401)

        try:
            validate_password_strength(new_password)
        except ValueError as exc:
            raise UserServiceError("VALIDATION_ERROR", str(exc), 422) from exc

        if old_password == new_password:
            raise UserServiceError(
                "VALIDATION_ERROR",
                "Kata sandi baru harus berbeda dari kata sandi lama.",
                422,
            )

        repo = UserRepository(session)
        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        revoked = repo.revoke_all_user_sessions(user.id)
        record_audit(
            session,
            action="auth.change_password",
            entity_type="user",
            actor_user_id=user.id,
            entity_id=str(user.id),
            detail={"sessions_revoked": revoked},
            ip=ip,
        )
        session.commit()
        return revoked

    def reset_password(
        self,
        session: Session,
        *,
        actor: User,
        user_id: uuid.UUID,
        temporary_password: str | None = None,
        ip: str | None = None,
    ) -> tuple[User, str, int]:
        """Reset kata sandi pengguna oleh admin yang berwenang dan cabut seluruh sesinya."""
        manageable = _manageable_roles_for(actor.role)
        repo = UserRepository(session)
        target = repo.get_by_id(user_id)
        if target is None:
            raise UserServiceError("NOT_FOUND", "Pengguna tidak ditemukan.", 404)
        if target.role not in manageable:
            raise AuthorizationError("Anda tidak memiliki izin mereset kata sandi pengguna ini.")

        temp_pw = (
            temporary_password if temporary_password is not None else _generate_temporary_password()
        )
        try:
            validate_password_strength(temp_pw)
        except ValueError as exc:
            raise UserServiceError("VALIDATION_ERROR", str(exc), 422) from exc

        target.password_hash = hash_password(temp_pw)
        target.must_change_password = True
        revoked = repo.revoke_all_user_sessions(target.id)
        record_audit(
            session,
            action="user.password_reset",
            entity_type="user",
            actor_user_id=actor.id,
            entity_id=str(target.id),
            detail={"username": target.username, "sessions_revoked": revoked},
            ip=ip,
        )
        session.commit()
        return target, temp_pw, revoked
