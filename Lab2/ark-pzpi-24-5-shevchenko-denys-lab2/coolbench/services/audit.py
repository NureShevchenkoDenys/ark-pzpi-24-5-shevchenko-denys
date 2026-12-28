"""Журнал дій користувачів."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import AuditRecord, User


def record_action(
    session: Session, user: User | None, action: str, entity: str, entity_id: object = ""
) -> None:
    """Додає запис до журналу в межах поточної транзакції."""
    session.add(
        AuditRecord(
            user_id=user.id if user else None,
            action=action,
            entity=entity,
            entity_id=str(entity_id),
        )
    )
