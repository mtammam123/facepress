"""FacePress — Biometric & Model Registry ORM Models (F2.2).

Catatan privasi: tidak ada kolom foto mentah di database.
Embedding disimpan hanya dalam bentuk terenkripsi AES-256-GCM (``ciphertext`` + ``nonce``).
"""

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
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import UUID_PK_DEFAULT, Base, TimestampMixin, UuidType


class ModelRegistry(TimestampMixin, Base):
    """Registri model CV (``models``). Memetakan slug CV ``name`` + ``file_sha256`` ke UUID."""

    __tablename__ = "models"

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    role: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    license: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)


class Consent(TimestampMixin, Base):
    __tablename__ = "consents"
    __table_args__ = (
        CheckConstraint("purpose IN ('attendance', 'research')", name="ck_consents_purpose"),
        Index(
            "uq_active_consent",
            "student_id",
            "purpose",
            unique=True,
            postgresql_where=text("withdrawn_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    text_version: Mapped[str] = mapped_column(String(64), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    document_ref: Mapped[str | None] = mapped_column(Text, nullable=True)


class FaceEnrollment(TimestampMixin, Base):
    __tablename__ = "face_enrollments"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'active')", name="ck_face_enrollments_status"),
        Index(
            "uq_active_enrollment",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, default="draft", nullable=False)
    model_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("models.id", ondelete="RESTRICT"), nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FaceSample(TimestampMixin, Base):
    __tablename__ = "face_samples"
    __table_args__ = (
        CheckConstraint(
            "pose IN ('front', 'left', 'right', 'up', 'down')",
            name="ck_face_samples_pose",
        ),
        UniqueConstraint("enrollment_id", "pose", name="uq_face_sample_enrollment_pose"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("face_enrollments.id", ondelete="CASCADE"), nullable=False
    )
    pose: Mapped[str] = mapped_column(Text, nullable=False)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    key_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    quality: Mapped[float | None] = mapped_column(Float, nullable=True)


class DeletionRequest(TimestampMixin, Base):
    __tablename__ = "deletion_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'done', 'rejected')",
            name="ck_deletion_requests_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, default="pending", nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    processed_by: Mapped[uuid.UUID | None] = mapped_column(
        UuidType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
