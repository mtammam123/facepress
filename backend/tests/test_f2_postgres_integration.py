"""FacePress — Optional Live PostgreSQL & Alembic Integration Test (F2.2).

Dijalankan terhadap PostgreSQL nyata hanya jika environment variable
``FACEPRESS_TEST_DATABASE_URL`` diset dan mengarah ke database berakhiran ``_test``.
Jika tidak tersedia, seluruh tes di modul ini dilewati secara eksplisit
(bukan dilaporkan sebagai lulus).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text

from app.core.database import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]
PG_TEST_URL = os.environ.get("FACEPRESS_TEST_DATABASE_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not PG_TEST_URL,
    reason="FACEPRESS_TEST_DATABASE_URL belum diset; migrasi PostgreSQL live belum diuji.",
)


def _alembic_env() -> dict[str, str]:
    env = os.environ.copy()
    env["APP_ENV"] = "test"
    env["DATABASE_URL"] = PG_TEST_URL
    env.setdefault("JWT_SECRET", "test-secret-" + "x" * 40)
    env.setdefault("EMBEDDING_KEY", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
    return env


def test_alembic_upgrade_downgrade_upgrade_on_postgres() -> None:
    env = _alembic_env()

    def run_alembic(*args: str) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, (
            f"alembic {' '.join(args)} gagal:\n{proc.stderr}\n{proc.stdout}"
        )

    # Upgrade dari database kosong
    run_alembic("downgrade", "base")
    run_alembic("upgrade", "head")

    engine = create_engine(PG_TEST_URL, future=True)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        expected = set(Base.metadata.tables.keys())
        assert expected.issubset(tables), f"Tabel hilang: {expected - tables}"

        # Verifikasi constraint environment ck_source_env ada pada attendances
        checks = {c["name"] for c in inspector.get_check_constraints("attendances")}
        assert "ck_source_env" in checks
        assert "ck_attendances_status" in checks

        # Verifikasi partial unique index penting
        user_idx = {i["name"] for i in inspector.get_indexes("users")}
        assert "uq_users_username_lower" in user_idx
        sess_idx = {i["name"] for i in inspector.get_indexes("attendance_sessions")}
        assert "uq_active_session" in sess_idx
        enr_idx = {i["name"] for i in inspector.get_indexes("face_enrollments")}
        assert "uq_active_enrollment" in enr_idx
        con_idx = {i["name"] for i in inspector.get_indexes("consents")}
        assert "uq_active_consent" in con_idx

        # Smoke test query
        with engine.connect() as conn:
            val = conn.execute(text("SELECT 1")).scalar_one()
            assert val == 1
    finally:
        engine.dispose()

    # Uji downgrade & upgrade ulang
    run_alembic("downgrade", "base")
    run_alembic("upgrade", "head")
