"""FacePress — Read-Only Audit Log Endpoint (F2.4).

Hanya dapat diakses oleh ``super_admin``. Tidak menyediakan endpoint
POST/PUT/PATCH/DELETE sehingga jejak audit bersifat append-only via API.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.deps import DbSession, require_roles
from app.models.identity import User
from app.models.ops import AuditLog
from app.schemas.auth import AuditLogListResponse, AuditLogPublic
from app.services.rbac import ROLE_SUPER_ADMIN

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    db: DbSession,
    _admin: Annotated[User, Depends(require_roles(ROLE_SUPER_ADMIN))],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AuditLogListResponse:
    """Daftar jejak audit terpaginasi terbaru (khusus ``super_admin``)."""
    total = int(db.execute(select(func.count()).select_from(AuditLog)).scalar_one())
    offset = (page - 1) * page_size
    rows = (
        db.execute(
            select(AuditLog).order_by(AuditLog.occurred_at.desc()).offset(offset).limit(page_size)
        )
        .scalars()
        .all()
    )
    return AuditLogListResponse(
        items=[AuditLogPublic.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )
