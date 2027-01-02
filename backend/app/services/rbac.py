"""FacePress — RBAC & Permission Helpers (F2.4).

Tidak mengimpor FastAPI agar logika otorisasi dapat diuji sebagai unit murni.
"""

from __future__ import annotations

import uuid

ROLE_SUPER_ADMIN = "super_admin"
ROLE_ACADEMIC_ADMIN = "academic_admin"
ROLE_LECTURER = "lecturer"
ROLE_STUDENT = "student"
ROLE_DEMO_TESTER = "demo_tester"

PRODUCTION_ROLES = frozenset({ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN, ROLE_LECTURER, ROLE_STUDENT})


class AuthorizationError(PermissionError):
    """Dilempar bila peran atau kepemilikan sumber daya tidak mencukupi."""


def ensure_roles(actor_role: str, allowed_roles: set[str] | frozenset[str]) -> None:
    """Pastikan ``actor_role`` termasuk dalam ``allowed_roles``."""
    if actor_role not in allowed_roles:
        raise AuthorizationError("Anda tidak memiliki izin untuk melakukan tindakan ini.")


def ensure_lecturer_owns_class(
    *,
    actor_role: str,
    actor_lecturer_id: uuid.UUID | None,
    class_lecturer_id: uuid.UUID,
) -> None:
    """Dosen hanya boleh mengakses kelas miliknya sendiri; SA/AA diperbolehkan."""
    if actor_role in {ROLE_SUPER_ADMIN, ROLE_ACADEMIC_ADMIN}:
        return
    if actor_role == ROLE_LECTURER and actor_lecturer_id == class_lecturer_id:
        return
    raise AuthorizationError("Anda tidak memiliki akses ke kelas ini.")
