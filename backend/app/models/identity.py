"""FacePress — Identity & Access ORM Models (F2.2)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import UUID_PK_DEFAULT, Base, TimestampMixin, UuidType, utcnow

USER_ROLES = ("super_admin", "academic_admin", "lecturer", "student", "demo_tester")
STUDENT_STATUSES = ("active", "graduated", "withdrawn")


class User(TimestampMixin, Base):
    """Akun pengguna sistem FacePress."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('super_admin', 'academic_admin', 'lecturer', 'student', 'demo_tester')",
            name="ck_users_role",
        ),
        Index("uq_users_username_lower", text("lower(username)"), unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RefreshToken(Base):
    """Refresh token yang dirotasi dan disimpan hanya dalam bentuk hash."""

    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    family_id: Mapped[uuid.UUID] = mapped_column(UuidType, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        nullable=False,
        server_default=func.now(),
    )


class Student(TimestampMixin, Base):
    """Data master mahasiswa."""

    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'graduated', 'withdrawn')",
            name="ck_students_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    nim: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    study_program_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("study_programs.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, default="active", nullable=False)


class Lecturer(TimestampMixin, Base):
    """Data master dosen."""

    __tablename__ = "lecturers"

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    employee_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
