"""Initial FacePress schema (22 tables + env constraint ck_source_env).

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2027-01-02
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op
from app.core.config import get_settings

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid_pk() -> sa.Column[object]:
    return sa.Column(
        "id",
        sa.Uuid(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )


def _timestamps() -> list[sa.Column[object]]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    app_env = get_settings().app_env
    if app_env == "demo":
        source_check_sql = "source = 'upload_simulation'"
    else:
        source_check_sql = "source IN ('live_camera', 'manual', 'system')"

    # --- Identity & Access ---
    op.create_table(
        "users",
        _uuid_pk(),
        sa.Column("username", sa.String(128), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "role IN ('super_admin', 'academic_admin', 'lecturer', 'student', 'demo_tester')",
            name="ck_users_role",
        ),
    )
    op.create_index("uq_users_username_lower", "users", [sa.text("lower(username)")], unique=True)

    op.create_table(
        "refresh_tokens",
        _uuid_pk(),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(128), nullable=False, unique=True),
        sa.Column("family_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])

    # --- Academic ---
    op.create_table(
        "faculties",
        _uuid_pk(),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        *_timestamps(),
    )

    op.create_table(
        "study_programs",
        _uuid_pk(),
        sa.Column(
            "faculty_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("faculties.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        *_timestamps(),
    )

    op.create_table(
        "academic_years",
        _uuid_pk(),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("ends_on > starts_on", name="ck_academic_years_dates"),
    )

    op.create_table(
        "semesters",
        _uuid_pk(),
        sa.Column(
            "academic_year_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("academic_years.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("term", sa.String(32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        *_timestamps(),
        sa.UniqueConstraint("academic_year_id", "term", name="uq_semester_year_term"),
    )

    op.create_table(
        "students",
        _uuid_pk(),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
            unique=True,
        ),
        sa.Column("nim", sa.String(64), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column(
            "study_program_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("study_programs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False, server_default="active"),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('active', 'graduated', 'withdrawn')",
            name="ck_students_status",
        ),
    )

    op.create_table(
        "lecturers",
        _uuid_pk(),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column("employee_no", sa.String(64), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        *_timestamps(),
    )

    op.create_table(
        "courses",
        _uuid_pk(),
        sa.Column(
            "study_program_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("study_programs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("credits > 0", name="ck_courses_credits"),
    )

    op.create_table(
        "classes",
        _uuid_pk(),
        sa.Column(
            "course_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("courses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "semester_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("semesters.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "lecturer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("lecturers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(64), nullable=False),
        *_timestamps(),
        sa.UniqueConstraint("course_id", "semester_id", "name", name="uq_class_course_sem_name"),
    )

    op.create_table(
        "enrollments",
        _uuid_pk(),
        sa.Column(
            "class_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("classes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        *_timestamps(),
        sa.UniqueConstraint("class_id", "student_id", name="uq_enrollment_pair"),
    )

    op.create_table(
        "schedules",
        _uuid_pk(),
        sa.Column(
            "class_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("classes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("room", sa.String(128), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("end_time > start_time", name="ck_schedules_time"),
        sa.CheckConstraint("weekday BETWEEN 1 AND 7", name="ck_schedules_weekday"),
    )

    # --- Model Registry & Biometric ---
    op.create_table(
        "models",
        _uuid_pk(),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("file_sha256", sa.String(64), nullable=False, unique=True),
        sa.Column("license", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        *_timestamps(),
    )

    op.create_table(
        "consents",
        _uuid_pk(),
        sa.Column(
            "student_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("text_version", sa.String(64), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("document_ref", sa.Text(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("purpose IN ('attendance', 'research')", name="ck_consents_purpose"),
    )
    op.create_index(
        "uq_active_consent",
        "consents",
        ["student_id", "purpose"],
        unique=True,
        postgresql_where=sa.text("withdrawn_at IS NULL"),
    )

    op.create_table(
        "face_enrollments",
        _uuid_pk(),
        sa.Column(
            "student_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False, server_default="draft"),
        sa.Column(
            "model_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("models.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("status IN ('draft', 'active')", name="ck_face_enrollments_status"),
    )
    op.create_index(
        "uq_active_enrollment",
        "face_enrollments",
        ["student_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        "face_samples",
        _uuid_pk(),
        sa.Column(
            "enrollment_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("face_enrollments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pose", sa.Text(), nullable=False),
        sa.Column("ciphertext", sa.LargeBinary(), nullable=False),
        sa.Column("nonce", sa.LargeBinary(), nullable=False),
        sa.Column("key_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("quality", sa.Float(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "pose IN ('front', 'left', 'right', 'up', 'down')",
            name="ck_face_samples_pose",
        ),
        sa.UniqueConstraint("enrollment_id", "pose", name="uq_face_sample_enrollment_pose"),
    )

    op.create_table(
        "deletion_requests",
        _uuid_pk(),
        sa.Column(
            "student_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False, server_default="pending"),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "processed_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('pending', 'done', 'rejected')",
            name="ck_deletion_requests_status",
        ),
    )

    # --- Attendance ---
    op.create_table(
        "attendance_sessions",
        _uuid_pk(),
        sa.Column(
            "class_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("classes.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "schedule_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("schedules.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("late_tolerance_min", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("status", sa.Text(), nullable=False, server_default="TERJADWAL"),
        sa.Column(
            "opened_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('TERJADWAL', 'AKTIF', 'DITUTUP', 'DIBATALKAN')",
            name="ck_attendance_sessions_status",
        ),
        sa.CheckConstraint("ends_at > starts_at", name="ck_attendance_sessions_time"),
    )
    op.create_index(
        "uq_active_session",
        "attendance_sessions",
        ["class_id"],
        unique=True,
        postgresql_where=sa.text("status = 'AKTIF'"),
    )
    op.create_index(
        "ix_session_class",
        "attendance_sessions",
        ["class_id", sa.text("starts_at DESC")],
    )

    op.create_table(
        "attendances",
        _uuid_pk(),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("attendance_sessions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("similarity", sa.Float(), nullable=True),
        sa.Column("threshold", sa.Float(), nullable=True),
        sa.Column(
            "model_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("models.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("liveness_result", sa.Text(), nullable=True),
        sa.Column(
            "recorded_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        *_timestamps(),
        sa.UniqueConstraint("session_id", "student_id", name="uq_attendance_session_student"),
        sa.CheckConstraint(
            "status IN ('HADIR', 'TERLAMBAT', 'IZIN', 'SAKIT', 'TIDAK_HADIR')",
            name="ck_attendances_status",
        ),
        sa.CheckConstraint(source_check_sql, name="ck_source_env"),
    )
    op.create_index(
        "ix_att_student",
        "attendances",
        ["student_id", sa.text("recorded_at DESC")],
    )

    op.create_table(
        "attendance_corrections",
        _uuid_pk(),
        sa.Column(
            "attendance_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("attendances.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("old_status", sa.Text(), nullable=False),
        sa.Column("new_status", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "corrected_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("length(trim(reason)) > 0", name="ck_correction_reason_nonempty"),
    )
    op.create_index(
        "ix_attendance_corrections_attendance_id",
        "attendance_corrections",
        ["attendance_id"],
    )

    # --- Operational ---
    op.create_table(
        "audit_logs",
        _uuid_pk(),
        sa.Column(
            "actor_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("action", sa.String(128), nullable=False),
        sa.Column("entity_type", sa.String(128), nullable=False),
        sa.Column("entity_id", sa.String(128), nullable=True),
        sa.Column("detail", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip", sa.String(64), nullable=True),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_audit_time", "audit_logs", [sa.text("occurred_at DESC")])

    op.create_table(
        "settings",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "updated_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("settings")
    op.drop_index("ix_audit_time", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_attendance_corrections_attendance_id", table_name="attendance_corrections")
    op.drop_table("attendance_corrections")
    op.drop_index("ix_att_student", table_name="attendances")
    op.drop_table("attendances")
    op.drop_index("ix_session_class", table_name="attendance_sessions")
    op.drop_index("uq_active_session", table_name="attendance_sessions")
    op.drop_table("attendance_sessions")
    op.drop_table("deletion_requests")
    op.drop_table("face_samples")
    op.drop_index("uq_active_enrollment", table_name="face_enrollments")
    op.drop_table("face_enrollments")
    op.drop_index("uq_active_consent", table_name="consents")
    op.drop_table("consents")
    op.drop_table("models")
    op.drop_table("schedules")
    op.drop_table("enrollments")
    op.drop_table("classes")
    op.drop_table("courses")
    op.drop_table("lecturers")
    op.drop_table("students")
    op.drop_table("semesters")
    op.drop_table("academic_years")
    op.drop_table("study_programs")
    op.drop_table("faculties")
    op.drop_index("ix_refresh_tokens_family_id", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
