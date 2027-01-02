"""FacePress — Academic ORM Models (F2.2)."""

from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import UUID_PK_DEFAULT, Base, TimestampMixin, UuidType


class Faculty(TimestampMixin, Base):
    __tablename__ = "faculties"

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class StudyProgram(TimestampMixin, Base):
    __tablename__ = "study_programs"

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    faculty_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("faculties.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class AcademicYear(TimestampMixin, Base):
    __tablename__ = "academic_years"
    __table_args__ = (CheckConstraint("ends_on > starts_on", name="ck_academic_years_dates"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)


class Semester(TimestampMixin, Base):
    __tablename__ = "semesters"
    __table_args__ = (UniqueConstraint("academic_year_id", "term", name="uq_semester_year_term"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False
    )
    term: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Course(TimestampMixin, Base):
    __tablename__ = "courses"
    __table_args__ = (CheckConstraint("credits > 0", name="ck_courses_credits"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    study_program_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("study_programs.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    credits: Mapped[int] = mapped_column(Integer, nullable=False)


class ClassRoom(TimestampMixin, Base):
    """Tabel ``classes`` (dinamai ClassRoom agar tidak bentrok dengan keyword ``class``)."""

    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint("course_id", "semester_id", "name", name="uq_class_course_sem_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False
    )
    semester_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False
    )
    lecturer_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("lecturers.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)


class Enrollment(TimestampMixin, Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("class_id", "student_id", name="uq_enrollment_pair"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )


class Schedule(TimestampMixin, Base):
    __tablename__ = "schedules"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_schedules_time"),
        CheckConstraint("weekday BETWEEN 1 AND 7", name="ck_schedules_weekday"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UuidType, primary_key=True, default=uuid.uuid4, server_default=UUID_PK_DEFAULT
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        UuidType, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str] = mapped_column(String(128), nullable=False)
