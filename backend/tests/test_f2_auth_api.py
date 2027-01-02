"""FacePress — Functional API Tests F2.3–F2.4: Auth, CSRF, Rate Limit, RBAC & Audit Log.

Catatan penting:
Pengujian HTTP & transaksi service ini memakai database SQLite in-memory
**khusus unit/API test** (tabel ``users``, ``refresh_tokens``, ``audit_logs``)
karena kredensial PostgreSQL lokal tidak tersedia di environment otomatis.
Migrasi PostgreSQL nyata (`alembic upgrade/downgrade`) tetap wajib diuji
terhadap `facepress_test` saat kredensial tersedia.
"""

from __future__ import annotations

import base64
import os
import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models.identity import RefreshToken, User
from app.models.ops import AuditLog
from app.services.rbac import ROLE_LECTURER, ROLE_SUPER_ADMIN


def _make_settings() -> Settings:
    return Settings(
        app_env="test",
        database_url="postgresql+psycopg://u:p@localhost:5432/facepress_test",
        jwt_secret="t" * 48,
        embedding_key=base64.b64encode(os.urandom(32)).decode("ascii"),
        cors_origins="http://localhost:5173",
        liveness_mode="off",
    )


def _create_sqlite_test_schema(engine) -> None:  # type: ignore[no-untyped-def]
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE users (
                    id CHAR(32) PRIMARY KEY,
                    username VARCHAR(128) NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL,
                    is_active BOOLEAN NOT NULL DEFAULT 1,
                    must_change_password BOOLEAN NOT NULL DEFAULT 0,
                    last_login_at DATETIME NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(text("CREATE UNIQUE INDEX uq_users_username_lower ON users (lower(username))"))
        conn.execute(
            text(
                """
                CREATE TABLE refresh_tokens (
                    id CHAR(32) PRIMARY KEY,
                    user_id CHAR(32) NOT NULL,
                    token_hash VARCHAR(128) NOT NULL UNIQUE,
                    family_id CHAR(32) NOT NULL,
                    expires_at DATETIME NOT NULL,
                    revoked_at DATETIME NULL,
                    created_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE audit_logs (
                    id CHAR(32) PRIMARY KEY,
                    actor_user_id CHAR(32) NULL,
                    action VARCHAR(128) NOT NULL,
                    entity_type VARCHAR(128) NOT NULL,
                    entity_id VARCHAR(128) NULL,
                    detail JSON NULL,
                    ip VARCHAR(64) NULL,
                    occurred_at DATETIME NOT NULL
                )
                """
            )
        )


@pytest.fixture
def test_ctx() -> Generator[tuple[TestClient, sessionmaker[Session], Settings], None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    _create_sqlite_test_schema(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)

    cfg = _make_settings()
    app = create_app(cfg)
    app.state.session_factory = factory
    app.state.auth_rate_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=60)

    with factory() as seed:
        seed.add(
            User(
                id=uuid.uuid4(),
                username="admin",
                password_hash=hash_password("AdminPass#2027"),
                role=ROLE_SUPER_ADMIN,
                is_active=True,
                must_change_password=False,
            )
        )
        seed.add(
            User(
                id=uuid.uuid4(),
                username="dosen01",
                password_hash=hash_password("DosenPass#2027"),
                role=ROLE_LECTURER,
                is_active=True,
                must_change_password=False,
            )
        )
        seed.add(
            User(
                id=uuid.uuid4(),
                username="nonaktif",
                password_hash=hash_password("InactivePass#27"),
                role=ROLE_LECTURER,
                is_active=False,
                must_change_password=False,
            )
        )
        seed.commit()

    with TestClient(app) as client:
        yield client, factory, cfg

    engine.dispose()


def test_login_success_and_me_without_password_hash(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, _ = test_ctx
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass#2027"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["csrf_token"]
    assert "password_hash" not in body["user"]
    assert body["user"]["username"] == "admin"
    assert "refresh_token" in resp.cookies
    assert "csrf_token" in resp.cookies

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    me_body = me_resp.json()
    assert me_body["username"] == "admin"
    assert "password_hash" not in me_body

    with factory() as db:
        actions = [r.action for r in db.query(AuditLog).all()]
        assert "auth.login" in actions


def test_login_wrong_password_and_inactive_user(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, _ = test_ctx

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "WrongPassword!"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"

    inactive = client.post(
        "/api/v1/auth/login",
        json={"username": "nonaktif", "password": "InactivePass#27"},
    )
    assert inactive.status_code == 401
    assert inactive.json()["error"]["code"] == "INVALID_CREDENTIALS"

    with factory() as db:
        failed = [r for r in db.query(AuditLog).all() if r.action == "auth.login_failed"]
        assert len(failed) == 2
        for row in failed:
            assert row.detail is not None
            assert "password" not in row.detail


def test_login_rate_limiting(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, _, _ = test_ctx
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
        assert r.status_code == 401

    limited = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"


def test_invalid_and_expired_access_token_rejected(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, cfg = test_ctx

    missing = client.get("/api/v1/auth/me")
    assert missing.status_code == 401

    invalid = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert invalid.status_code == 401

    with factory() as db:
        admin = db.query(User).filter(User.username == "admin").one()
        expired_tok = create_access_token(
            subject=str(admin.id),
            role=admin.role,
            secret=cfg.jwt_secret,
            expires_minutes=-5,
        )

    expired = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_tok}"})
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_refresh_rotation_csrf_and_reuse_detection(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, _ = test_ctx
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass#2027"},
    )
    assert login_resp.status_code == 200
    old_refresh = login_resp.cookies["refresh_token"]
    csrf = login_resp.cookies["csrf_token"]

    # Tanpa CSRF header -> 403
    no_csrf = client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403

    # Dengan CSRF header -> rotasi berhasil
    ref_resp = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert ref_resp.status_code == 200
    new_refresh = ref_resp.cookies["refresh_token"]
    new_csrf = ref_resp.cookies["csrf_token"]
    assert new_refresh != old_refresh

    # Reuse token lama -> ditolak & seluruh keluarga token dicabut
    client.cookies.set("refresh_token", old_refresh, path="/api/v1/auth")
    client.cookies.set("csrf_token", new_csrf, path="/api/v1/auth")
    reuse_resp = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": new_csrf})
    assert reuse_resp.status_code == 401

    with factory() as db:
        all_tokens = db.query(RefreshToken).all()
        assert len(all_tokens) == 2
        assert all(t.revoked_at is not None for t in all_tokens)
        assert any(r.action == "auth.refresh_reuse_detected" for r in db.query(AuditLog).all())


def test_logout_revokes_session_and_clears_cookies(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, _ = test_ctx
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "dosen01", "password": "DosenPass#2027"},
    )
    csrf = login_resp.cookies["csrf_token"]

    # Logout tanpa CSRF -> 403
    assert client.post("/api/v1/auth/logout").status_code == 403

    out_resp = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert out_resp.status_code == 204

    with factory() as db:
        tokens = db.query(RefreshToken).all()
        assert len(tokens) == 1
        assert tokens[0].revoked_at is not None
        assert any(r.action == "auth.logout" for r in db.query(AuditLog).all())


def test_refresh_expired_token_rejected(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, factory, _ = test_ctx
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass#2027"},
    )
    csrf = login_resp.cookies["csrf_token"]

    with factory() as db:
        row = db.query(RefreshToken).one()
        row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()

    resp = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_rbac_audit_logs_readonly_super_admin_only(
    test_ctx: tuple[TestClient, sessionmaker[Session], Settings],
) -> None:
    client, _, _ = test_ctx

    # 1. Tanpa token -> 401
    assert client.get("/api/v1/audit-logs").status_code == 401

    # 2. Dosen -> 403
    dosen_login = client.post(
        "/api/v1/auth/login",
        json={"username": "dosen01", "password": "DosenPass#2027"},
    )
    dosen_tok = dosen_login.json()["access_token"]
    assert (
        client.get(
            "/api/v1/audit-logs", headers={"Authorization": f"Bearer {dosen_tok}"}
        ).status_code
        == 403
    )

    # 3. Super admin -> 200
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass#2027"},
    )
    admin_tok = admin_login.json()["access_token"]
    audit_resp = client.get(
        "/api/v1/audit-logs?page=1&page_size=10",
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert audit_resp.status_code == 200
    data = audit_resp.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2

    # 4. Audit log tidak boleh dimodifikasi via API (method tidak diizinkan)
    assert (
        client.post(
            "/api/v1/audit-logs",
            json={},
            headers={"Authorization": f"Bearer {admin_tok}"},
        ).status_code
        == 405
    )
    assert client.delete(
        f"/api/v1/audit-logs/{data['items'][0]['id']}",
        headers={"Authorization": f"Bearer {admin_tok}"},
    ).status_code in {404, 405}
