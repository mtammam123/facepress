"""FacePress — Audit Log Sanitization & Writer (F2.4).

Menjamin tidak ada data biometrik, embedding, gambar, kata sandi, atau token
yang pernah tersimpan dalam ``audit_logs.detail``.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.ops import AuditLog

FORBIDDEN_DETAIL_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "embedding",
        "embeddings",
        "ciphertext",
        "nonce",
        "image",
        "photo",
        "token",
        "access_token",
        "refresh_token",
    }
)


def sanitize_audit_detail(detail: dict[str, Any] | None) -> dict[str, Any] | None:
    """Hapus kunci sensitif secara rekursif sebelum disimpan ke audit log."""
    if detail is None:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in detail.items():
        if key.lower() in FORBIDDEN_DETAIL_KEYS:
            cleaned[key] = "[REDACTED]"
        elif isinstance(value, dict):
            cleaned[key] = sanitize_audit_detail(value)
        else:
            cleaned[key] = value
    return cleaned


def record_audit(
    session: Session,
    *,
    action: str,
    entity_type: str,
    actor_user_id: uuid.UUID | None = None,
    entity_id: str | None = None,
    detail: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AuditLog:
    """Tambahkan baris audit log append-only pada transaksi aktif."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        detail=sanitize_audit_detail(detail),
        ip=ip,
        occurred_at=datetime.now(UTC),
    )
    session.add(entry)
    return entry
