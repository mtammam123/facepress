"""FacePress — Unit Tests F2.2: ORM Metadata, Constraints & Schema Integrity."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, Index, UniqueConstraint

import app.models  # noqa: F401
from app.core.database import Base

EXPECTED_TABLES = {
    "users",
    "refresh_tokens",
    "students",
    "lecturers",
    "faculties",
    "study_programs",
    "academic_years",
    "semesters",
    "courses",
    "classes",
    "enrollments",
    "schedules",
    "attendance_sessions",
    "attendances",
    "attendance_corrections",
    "consents",
    "face_enrollments",
    "face_samples",
    "models",
    "deletion_requests",
    "audit_logs",
    "settings",
}


def test_all_expected_tables_registered() -> None:
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))


def test_no_raw_photo_columns_in_biometric_tables() -> None:
    forbidden = {"photo", "image", "raw_image", "avatar", "face_photo"}
    for tbl_name in ("face_enrollments", "face_samples", "consents", "deletion_requests"):
        cols = set(Base.metadata.tables[tbl_name].columns.keys())
        assert cols.isdisjoint(forbidden), f"Kolom foto terlarang ditemukan di {tbl_name}: {cols}"


def test_partial_unique_indexes_present() -> None:
    def _index_names(table_name: str) -> set[str]:
        tbl = Base.metadata.tables[table_name]
        return {idx.name for idx in tbl.indexes if isinstance(idx, Index) and idx.name}

    assert "uq_active_enrollment" in _index_names("face_enrollments")
    assert "uq_active_consent" in _index_names("consents")
    assert "uq_active_session" in _index_names("attendance_sessions")
    assert "uq_users_username_lower" in _index_names("users")


def test_critical_constraints_present() -> None:
    att = Base.metadata.tables["attendances"]
    unique_names = {c.name for c in att.constraints if isinstance(c, UniqueConstraint)}
    check_names = {c.name for c in att.constraints if isinstance(c, CheckConstraint)}
    assert "uq_attendance_session_student" in unique_names
    assert "ck_attendances_status" in check_names

    corr = Base.metadata.tables["attendance_corrections"]
    corr_checks = {c.name for c in corr.constraints if isinstance(c, CheckConstraint)}
    assert "ck_correction_reason_nonempty" in corr_checks

    sched = Base.metadata.tables["schedules"]
    sched_checks = {c.name for c in sched.constraints if isinstance(c, CheckConstraint)}
    assert "ck_schedules_time" in sched_checks
    assert "ck_schedules_weekday" in sched_checks

    samples = Base.metadata.tables["face_samples"]
    assert "ciphertext" in samples.columns
    assert "nonce" in samples.columns
    assert "key_version" in samples.columns
