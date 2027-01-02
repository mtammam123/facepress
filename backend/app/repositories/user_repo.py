"""FacePress — User Management Repository (F2.3–F2.4).

Satu-satunya lapisan query database untuk operasi CRUD pengguna dan
pencabutan seluruh sesi refresh token milik satu pengguna.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.identity import RefreshToken, User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(func.lower(User.username) == username.strip().lower())
        return self.session.execute(stmt).scalar_one_or_none()

    def list_users(
        self,
        *,
        allowed_roles: frozenset[str],
        role: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        filters = [User.role.in_(allowed_roles)]
        if role is not None:
            filters.append(User.role == role)
        if is_active is not None:
            filters.append(User.is_active.is_(is_active))
        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            filters.append(func.lower(User.username).like(term))

        count_stmt = select(func.count()).select_from(User).where(*filters)
        total = int(self.session.execute(count_stmt).scalar_one())

        offset = (page - 1) * page_size
        list_stmt = (
            select(User)
            .where(*filters)
            .order_by(User.username.asc())
            .offset(offset)
            .limit(page_size)
        )
        items = list(self.session.execute(list_stmt).scalars().all())
        return items, total

    def create(
        self,
        *,
        username: str,
        password_hash: str,
        role: str,
        must_change_password: bool = True,
    ) -> User:
        user = User(
            username=username.strip(),
            password_hash=password_hash,
            role=role,
            is_active=True,
            must_change_password=must_change_password,
        )
        self.session.add(user)
        self.session.flush()
        return user

    def revoke_all_user_sessions(self, user_id: uuid.UUID) -> int:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        result = self.session.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
