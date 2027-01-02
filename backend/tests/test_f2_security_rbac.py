"""FacePress — Unit Tests F2.3 & F2.4: Security, Rate Limiter, RBAC & Audit Log."""

from __future__ import annotations

import uuid

import jwt
import pytest

from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_csrf_token,
    verify_password,
)
from app.services.audit_service import sanitize_audit_detail
from app.services.rbac import (
    ROLE_ACADEMIC_ADMIN,
    ROLE_LECTURER,
    ROLE_STUDENT,
    ROLE_SUPER_ADMIN,
    AuthorizationError,
    ensure_lecturer_owns_class,
    ensure_roles,
)


def test_argon2id_password_hashing_and_policy() -> None:
    pw = "StrongPass#2027"
    validate_password_strength(pw)
    hashed = hash_password(pw)
    assert hashed.startswith("$argon2id$")
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False

    with pytest.raises(ValueError, match="minimal 10 karakter"):
        validate_password_strength("short123")


def test_jwt_access_token_roundtrip_and_tamper_rejected() -> None:
    secret = "s" * 48
    token = create_access_token(
        subject="user-123",
        role=ROLE_LECTURER,
        secret=secret,
        expires_minutes=15,
    )
    payload = decode_access_token(token, secret)
    assert payload["sub"] == "user-123"
    assert payload["role"] == ROLE_LECTURER
    assert payload["type"] == "access"

    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, "wrong-" + secret)


def test_opaque_token_hash_and_csrf_verification() -> None:
    raw = generate_opaque_token()
    assert len(raw) >= 32
    assert hash_token(raw) != raw
    assert len(hash_token(raw)) == 64
    assert verify_csrf_token(raw, raw) is True
    assert verify_csrf_token(raw, "other") is False
    assert verify_csrf_token(None, raw) is False


def test_sliding_window_rate_limiter() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=10)
    assert limiter.allow("ip-1", now=0.0) is True
    assert limiter.allow("ip-1", now=2.0) is True
    assert limiter.allow("ip-1", now=5.0) is False
    # Setelah jendela waktu lewat, kembali diizinkan
    assert limiter.allow("ip-1", now=11.0) is True


def test_rbac_roles_and_class_ownership() -> None:
    ensure_roles(ROLE_SUPER_ADMIN, {ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN})
    with pytest.raises(AuthorizationError):
        ensure_roles(ROLE_STUDENT, {ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN})

    owner_id = uuid.uuid4()
    other_id = uuid.uuid4()
    ensure_lecturer_owns_class(
        actor_role=ROLE_LECTURER, actor_lecturer_id=owner_id, class_lecturer_id=owner_id
    )
    ensure_lecturer_owns_class(
        actor_role=ROLE_ACADEMIC_ADMIN, actor_lecturer_id=None, class_lecturer_id=owner_id
    )
    with pytest.raises(AuthorizationError):
        ensure_lecturer_owns_class(
            actor_role=ROLE_LECTURER, actor_lecturer_id=other_id, class_lecturer_id=owner_id
        )


def test_audit_detail_sanitization_redacts_secrets() -> None:
    raw = {
        "username": "dosen01",
        "password": "secret",
        "nested": {
            "embedding": [0.1, 0.2],
            "refresh_token": "tok",
            "status": "ok",
        },
    }
    clean = sanitize_audit_detail(raw)
    assert clean is not None
    assert clean["username"] == "dosen01"
    assert clean["password"] == "[REDACTED]"
    assert clean["nested"]["embedding"] == "[REDACTED]"
    assert clean["nested"]["refresh_token"] == "[REDACTED]"
    assert clean["nested"]["status"] == "ok"
