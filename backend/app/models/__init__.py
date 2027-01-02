"""FacePress — ORM Models Package (F2.2).

Seluruh skema mengikuti ``docs/DATABASE_DESIGN.md``:
- Primary key UUID ``gen_random_uuid()``
- Waktu ``timestamptz`` UTC
- Nilai terbatas memakai ``text`` + ``CHECK``
- Partial unique index untuk enrollment aktif, consent aktif, dan sesi aktif
- Tidak ada kolom foto mentah di database
"""

from app.core.database import Base

from .academic import (
    AcademicYear,
    ClassRoom,
    Course,
    Enrollment,
    Faculty,
    Schedule,
    Semester,
    StudyProgram,
)
from .attendance import Attendance, AttendanceCorrection, AttendanceSession
from .biometric import Consent, DeletionRequest, FaceEnrollment, FaceSample, ModelRegistry
from .identity import Lecturer, RefreshToken, Student, User
from .ops import AuditLog, Setting

__all__ = [
    "AcademicYear",
    "Attendance",
    "AttendanceCorrection",
    "AttendanceSession",
    "AuditLog",
    "Base",
    "ClassRoom",
    "Consent",
    "Course",
    "DeletionRequest",
    "Enrollment",
    "FaceEnrollment",
    "FaceSample",
    "Faculty",
    "Lecturer",
    "ModelRegistry",
    "RefreshToken",
    "Schedule",
    "Semester",
    "Setting",
    "Student",
    "StudyProgram",
    "User",
]
