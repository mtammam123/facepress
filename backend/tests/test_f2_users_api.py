"""FacePress — API Tests F2.3–F2.4: User Management CRUD & Password Management."""

from __future__ import annotations

import base64
import os
import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import hash_password
from app.main import create_app
from app.models.identity import RefreshToken, User
from app.models.ops import AuditLog
from app.services.rbac import (
    ROLE_ACADEMIC_ADMIN,
    ROLE_LECTURER,
    ROLE_STUDENT,
    ROLE_SUPER_ADMIN,
)


def _create_sqlite_schema(engine) -> None:  # type: ignore[no-untyped-def]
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


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_ctx() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    _create_sqlite_schema(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)

    cfg = Settings(
        app_env="test",
        database_url="postgresql+psycopg://u:p@localhost:5432/facepress_test",
        jwt_secret="u" * 48,
        embedding_key=base64.b64encode(os.urandom(32)).decode("ascii"),
        cors_origins="http://localhost:5173",
        liveness_mode="off",
    )
    app = create_app(cfg)
    app.state.session_factory = factory
    app.state.auth_rate_limiter = SlidingWindowRateLimiter(max_requests=100, window_seconds=60)

    with factory() as seed:
        for uname, pw, role in (
            ("superadmin", "SuperPass#2027", ROLE_SUPER_ADMIN),
            ("akademik", "AkademikPass#27", ROLE_ACADEMIC_ADMIN),
            ("dosen01", "DosenPass#2027", ROLE_LECTURER),
            ("mhs01", "StudentPass#27", ROLE_STUDENT),
        ):
            seed.add(
                User(
                    id=uuid.uuid4(),
                    username=uname,
                    password_hash=hash_password(pw),
                    role=role,
                    is_active=True,
                    must_change_password=False,
                )
            )
        seed.commit()

    with TestClient(app) as client:
        yield client, factory

    engine.dispose()


def test_users_crud_pagination_filtering_and_audit(
    user_ctx: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = user_ctx
    sa_headers = _login(client, "superadmin", "SuperPass#2027")

    # Create
    create_resp = client.post(
        "/api/v1/users",
        json={"username": "dosen02", "password": "NewUserPass#2027", "role": ROLE_LECTURER},
        headers=sa_headers,
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["username"] == "dosen02"
    assert created["role"] == ROLE_LECTURER
    assert created["must_change_password"] is True
    assert "password_hash" not in created
    user_id = created["id"]

    # Duplicate username (case-insensitive) -> 409
    dup = client.post(
        "/api/v1/users",
        json={"username": "DOSEN02", "password": "NewUserPass#2027", "role": ROLE_LECTURER},
        headers=sa_headers,
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "IN_USE"

    # Invalid username with space -> 422
    bad_space = client.post(
        "/api/v1/users",
        json={"username": "bad name", "password": "NewUserPass#2027", "role": ROLE_STUDENT},
        headers=sa_headers,
    )
    assert bad_space.status_code == 422

    # List + pagination + search + filter
    page1 = client.get("/api/v1/users?page=1&page_size=2", headers=sa_headers)
    assert page1.status_code == 200
    assert page1.json()["total"] == 5
    assert len(page1.json()["items"]) == 2

    filtered = client.get("/api/v1/users?role=lecturer&q=02", headers=sa_headers)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["username"] == "dosen02"

    # Get by ID
    get_resp = client.get(f"/api/v1/users/{user_id}", headers=sa_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == user_id

    # Update
    upd = client.patch(
        f"/api/v1/users/{user_id}",
        json={"username": "dosen02_upd", "must_change_password": False},
        headers=sa_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["username"] == "dosen02_upd"

    # Soft delete revokes sessions & keeps row
    _login(client, "dosen02_upd", "NewUserPass#2027")
    del_resp = client.delete(f"/api/v1/users/{user_id}", headers=sa_headers)
    assert del_resp.status_code == 204

    with factory() as db:
        row = db.get(User, uuid.UUID(user_id))
        assert row is not None
        assert row.is_active is False
        sessions = db.query(RefreshToken).filter(RefreshToken.user_id == row.id).all()
        assert len(sessions) == 1
        assert sessions[0].revoked_at is not None

        actions = {a.action for a in db.query(AuditLog).all()}
        assert {"user.created", "user.updated", "user.deactivated"}.issubset(actions)


def test_users_rbac_boundaries_and_self_deactivate_blocked(
    user_ctx: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = user_ctx
    aa_headers = _login(client, "akademik", "AkademikPass#27")
    dosen_headers = _login(client, "dosen01", "DosenPass#2027")
    sa_headers = _login(client, "superadmin", "SuperPass#2027")

    # Lecturer cannot access /users
    assert client.get("/api/v1/users", headers=dosen_headers).status_code == 403

    # Academic admin sees only lecturer & student (not superadmin / academic_admin)
    aa_list = client.get("/api/v1/users", headers=aa_headers)
    assert aa_list.status_code == 200
    roles_visible = {item["role"] for item in aa_list.json()["items"]}
    assert roles_visible == {ROLE_LECTURER, ROLE_STUDENT}

    # Academic admin cannot create admin role
    escalate = client.post(
        "/api/v1/users",
        json={"username": "badadmin", "password": "StrongPass#2027", "role": ROLE_SUPER_ADMIN},
        headers=aa_headers,
    )
    assert escalate.status_code == 403

    with factory() as db:
        sa_id = db.query(User).filter(User.username == "superadmin").one().id
        dosen_id = db.query(User).filter(User.username == "dosen01").one().id

    # Academic admin cannot inspect superadmin
    assert client.get(f"/api/v1/users/{sa_id}", headers=aa_headers).status_code == 403
    # Academic admin cannot promote lecturer to admin
    assert (
        client.patch(
            f"/api/v1/users/{dosen_id}",
            json={"role": ROLE_ACADEMIC_ADMIN},
            headers=aa_headers,
        ).status_code
        == 403
    )
    # Super admin cannot deactivate self
    assert client.delete(f"/api/v1/users/{sa_id}", headers=sa_headers).status_code == 409


def test_change_password_revokes_sessions_and_audits_safely(
    user_ctx: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = user_ctx
    headers = _login(client, "mhs01", "StudentPass#27")

    # Wrong old password -> 401
    wrong = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "WrongOldPassword", "new_password": "NewStudentPass#27"},
        headers=headers,
    )
    assert wrong.status_code == 401

    # Same password -> 422
    same = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "StudentPass#27", "new_password": "StudentPass#27"},
        headers=headers,
    )
    assert same.status_code == 422

    # Valid change -> 200 & sessions revoked
    ok = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "StudentPass#27", "new_password": "NewStudentPass#27"},
        headers=headers,
    )
    assert ok.status_code == 200

    with factory() as db:
        mhs = db.query(User).filter(User.username == "mhs01").one()
        assert mhs.must_change_password is False
        sessions = db.query(RefreshToken).filter(RefreshToken.user_id == mhs.id).all()
        assert all(s.revoked_at is not None for s in sessions)
        audits = db.query(AuditLog).filter(AuditLog.action == "auth.change_password").all()
        assert len(audits) == 1
        assert "NewStudentPass#27" not in str(audits[0].detail)

    # Old password fails; new password works
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "mhs01", "password": "StudentPass#27"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "mhs01", "password": "NewStudentPass#27"}
        ).status_code
        == 200
    )


def test_reset_password_rbac_revokes_sessions_and_audits_safely(
    user_ctx: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = user_ctx
    aa_headers = _login(client, "akademik", "AkademikPass#27")
    dosen_headers = _login(client, "dosen01", "DosenPass#2027")
    _login(client, "mhs01", "StudentPass#27")

    with factory() as db:
        mhs_id = db.query(User).filter(User.username == "mhs01").one().id
        sa_id = db.query(User).filter(User.username == "superadmin").one().id

    # Lecturer forbidden
    assert (
        client.post(f"/api/v1/users/{mhs_id}/reset-password", headers=dosen_headers).status_code
        == 403
    )
    # Academic admin cannot reset superadmin
    assert (
        client.post(f"/api/v1/users/{sa_id}/reset-password", headers=aa_headers).status_code == 403
    )

    # Academic admin resets student password -> auto-generated temp password
    reset_resp = client.post(f"/api/v1/users/{mhs_id}/reset-password", headers=aa_headers)
    assert reset_resp.status_code == 200
    body = reset_resp.json()
    temp_pw = body["temporary_password"]
    assert len(temp_pw) >= 10
    assert body["user"]["must_change_password"] is True
    assert body["sessions_revoked"] >= 1
    assert "password_hash" not in body["user"]

    # Temporary password works; audit log never contains plaintext temp password
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "mhs01", "password": temp_pw}
        ).status_code
        == 200
    )
    with factory() as db:
        audits = db.query(AuditLog).filter(AuditLog.action == "user.password_reset").all()
        assert len(audits) == 1
        assert temp_pw not in str(audits[0].detail)
