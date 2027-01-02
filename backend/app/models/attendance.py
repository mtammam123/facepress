"""FacePress — Attendance ORM Models (F2.2)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import UUID_PK_DEFAULT, Base, CreatedAtMixin, TimestampMixin, UuidType


class AttendanceSession(TimestampMixin, Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('TERJADWAL', 'AKTIF', 'DITUTUP', 'DIBATALKAN')",
            name="ck_attendance_sessions_status",
        ),
        CheckConstraint("ends_at > starts_at", name="ck_attendance_sessions_time"),
        Index(
            "uq_active_session",
            "class_id",
            unique=True,
            postgresql_where=text("status = 'AKTIF'"),
        ),
        Index("ix_session_class", "class_id", text("starts_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    schedule_id: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("schedules.id", ondelete="SET NULL"), nullable=True
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    late_tolerance_min: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    status: Mapped[str] = mapped_column(Text, default="TERJADWAL", nullable=False)
    opened_by: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Attendance(TimestampMixin, Base):
    __tablename__ = "attendances"
    __table_args__ = (
        UniqueConstraint("session_id", "student_id", name="uq_attendance_session_student"),
        CheckConstraint(
            "status IN ('HADIR', 'TERLAMBAT', 'IZIN', 'SAKIT', 'TIDAK_HADIR')",
            name="ck_attendances_status",
        ),
        Index("ix_att_student", "student_id", text("recorded_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("attendance_sessions.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("students.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_id: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("models.id", ondelete="SET NULL"), nullable=True
    )
    liveness_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class AttendanceCorrection(CreatedAtMixin, Base):
    """Riwayat koreksi presensi (append-only)."""

    __tablename__ = "attendance_corrections"
    __table_args__ = (
        CheckConstraint("length(trim(reason)) > 0", name="ck_correction_reason_nonempty"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("attendances.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    old_status: Mapped[str] = mapped_column(Text, nullable=False)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_by: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
