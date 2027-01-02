"""FacePress — Authentication Business Logic Service (F2.3).

Tidak mengimpor FastAPI agar seluruh alur login, rotasi refresh token,
deteksi reuse token, dan pencabutan sesi dapat diuji sebagai unit murni.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_token,
    verify_password,
)
from app.models.identity import User
from app.repositories.auth_repo import AuthRepository
from app.services.audit_service import record_audit


class AuthenticationError(Exception):
    """Kredensial salah, token tidak valid, kedaluwarsa, atau pengguna nonaktif."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class AuthTokens:
    """Hasil autentikasi internal sebelum dibentuk menjadi HTTP response + cookie."""

    access_token: str
    refresh_token: str
    csrf_token: str
    expires_in: int
    user: User


class AuthService:
    """Orkestrasi autentikasi berbasis Argon2id, JWT, dan rotasi refresh token."""

    def __init__(
        self,
        *,
        jwt_secret: str,
        access_token_expire_minutes: int = 15,
        refresh_token_expire_days: int = 7,
    ) -> None:
        self.jwt_secret = jwt_secret
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days

    def _issue_session(
        self,
        session: Session,
        repo: AuthRepository,
        user: User,
        *,
        family_id: uuid.UUID | None = None,
    ) -> AuthTokens:
        now = datetime.now(UTC)
        access_token = create_access_token(
            subject=str(user.id),
            role=user.role,
            secret=self.jwt_secret,
            expires_minutes=self.access_token_expire_minutes,
        )
        raw_refresh = generate_opaque_token()
        csrf_token = generate_opaque_token()
        expires_at = now + timedelta(days=self.refresh_token_expire_days)
        repo.store_refresh_token(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            family_id=family_id or uuid.uuid4(),
            expires_at=expires_at,
        )
        return AuthTokens(
            access_token=access_token,
            refresh_token=raw_refresh,
            csrf_token=csrf_token,
            expires_in=self.access_token_expire_minutes * 60,
            user=user,
        )

    def login(
        self,
        session: Session,
        *,
        username: str,
        password: str,
        ip: str | None = None,
    ) -> AuthTokens:
        repo = AuthRepository(session)
        user = repo.get_user_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            record_audit(
                session,
                action="auth.login_failed",
                entity_type="user",
                actor_user_id=user.id if user is not None else None,
                entity_id=str(user.id) if user is not None else None,
                detail={"username": username.strip().lower(), "reason": "invalid_credentials"},
                ip=ip,
            )
            session.commit()
            raise AuthenticationError("INVALID_CREDENTIALS", "Username atau kata sandi salah.")

        if not user.is_active:
            record_audit(
                session,
                action="auth.login_failed",
                entity_type="user",
                actor_user_id=user.id,
                entity_id=str(user.id),
                detail={"username": user.username, "reason": "inactive_user"},
                ip=ip,
            )
            session.commit()
            raise AuthenticationError("INVALID_CREDENTIALS", "Akun pengguna tidak aktif.")

        user.last_login_at = datetime.now(UTC)
        tokens = self._issue_session(session, repo, user)
        record_audit(
            session,
            action="auth.login",
            entity_type="user",
            actor_user_id=user.id,
            entity_id=str(user.id),
            detail={"username": user.username, "role": user.role},
            ip=ip,
        )
        session.commit()
        return tokens

    def refresh(
        self,
        session: Session,
        *,
        raw_refresh_token: str | None,
        ip: str | None = None,
    ) -> AuthTokens:
        if not raw_refresh_token:
            raise AuthenticationError("TOKEN_EXPIRED", "Refresh token tidak ditemukan.")

        repo = AuthRepository(session)
        token_row = repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
        if token_row is None:
            raise AuthenticationError("TOKEN_EXPIRED", "Refresh token tidak valid.")

        now = datetime.now(UTC)
        if token_row.revoked_at is not None:
            # Deteksi pemakaian ulang refresh token -> cabut seluruh keluarga token.
            repo.revoke_token_family(token_row.family_id)
            record_audit(
                session,
                action="auth.refresh_reuse_detected",
                entity_type="refresh_token",
                actor_user_id=token_row.user_id,
                entity_id=str(token_row.family_id),
                detail={"reason": "revoked_token_reused"},
                ip=ip,
            )
            session.commit()
            raise AuthenticationError("TOKEN_EXPIRED", "Sesi refresh telah dicabut.")

        expires_at = token_row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= now:
            token_row.revoked_at = now
            session.commit()
            raise AuthenticationError("TOKEN_EXPIRED", "Refresh token sudah kedaluwarsa.")

        user = repo.get_user_by_id(token_row.user_id)
        if user is None or not user.is_active:
            repo.revoke_token_family(token_row.family_id)
            session.commit()
            raise AuthenticationError("TOKEN_EXPIRED", "Akun pengguna tidak aktif.")

        token_row.revoked_at = now
        tokens = self._issue_session(session, repo, user, family_id=token_row.family_id)
        record_audit(
            session,
            action="auth.refresh",
            entity_type="user",
            actor_user_id=user.id,
            entity_id=str(user.id),
            detail={"rotated": True},
            ip=ip,
        )
        session.commit()
        return tokens

    def logout(
        self,
        session: Session,
        *,
        raw_refresh_token: str | None,
        actor_user_id: uuid.UUID | None = None,
        ip: str | None = None,
    ) -> None:
        repo = AuthRepository(session)
        resolved_actor = actor_user_id
        if raw_refresh_token:
            token_row = repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
            if token_row is not None:
                repo.revoke_token_family(token_row.family_id)
                resolved_actor = resolved_actor or token_row.user_id

        record_audit(
            session,
            action="auth.logout",
            entity_type="user",
            actor_user_id=resolved_actor,
            entity_id=str(resolved_actor) if resolved_actor is not None else None,
            detail={"session_revoked": raw_refresh_token is not None},
            ip=ip,
        )
        session.commit()

    def authenticate_access_token(self, session: Session, *, token: str) -> User:
        try:
            payload = decode_access_token(token, self.jwt_secret)
            user_id = uuid.UUID(str(payload["sub"]))
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationError("TOKEN_EXPIRED", "Access token telah kedaluwarsa.") from exc
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise AuthenticationError("TOKEN_EXPIRED", "Access token tidak valid.") from exc

        repo = AuthRepository(session)
        user = repo.get_user_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("TOKEN_EXPIRED", "Akun pengguna tidak aktif.")
        return user
