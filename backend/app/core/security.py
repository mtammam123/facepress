"""FacePress — Security Primitives (Argon2id, JWT, Refresh & CSRF Tokens) (F2.3)."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_hasher = PasswordHasher()
_JWT_ALGORITHM = "HS256"


def hash_password(plain_password: str) -> str:
    """Hash kata sandi menggunakan Argon2id."""
    return _hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifikasi kata sandi terhadap hash Argon2id."""
    try:
        return _hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def validate_password_strength(plain_password: str) -> None:
    """Validasi kebijakan panjang minimum kata sandi (SECURITY_AND_PRIVACY.md: min 10 karakter)."""
    if len(plain_password) < 10:
        raise ValueError("Kata sandi minimal 10 karakter.")


def create_access_token(
    *,
    subject: str,
    role: str,
    secret: str,
    expires_minutes: int = 15,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Buat JWT access token berumur pendek."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, secret, algorithm=_JWT_ALGORITHM)


def decode_access_token(token: str, secret: str) -> dict[str, Any]:
    """Decode dan validasi JWT access token. Raises ``jwt.PyJWTError`` bila tidak valid."""
    payload = jwt.decode(token, secret, algorithms=[_JWT_ALGORITHM])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Tipe token bukan access token.")
    return dict(payload)


def generate_opaque_token() -> str:
    """Buat token acak kriptografis (untuk refresh token / CSRF token)."""
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    """Simpan refresh token hanya dalam bentuk SHA-256 hex digest."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def verify_csrf_token(cookie_token: str | None, header_token: str | None) -> bool:
    """Verifikasi double-submit CSRF token dengan perbandingan constant-time."""
    if not cookie_token or not header_token:
        return False
    return secrets.compare_digest(cookie_token, header_token)
