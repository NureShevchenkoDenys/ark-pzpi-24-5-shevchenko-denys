"""Реалізація прав суб'єкта персональних даних згідно з GDPR."""

from __future__ import annotations

from flask import Blueprint, g
from sqlalchemy import select
from werkzeug.security import check_password_hash

from ..database import get_session
from ..errors import AuthenticationError
from ..models import AuditRecord, TestRun
from ..security import require_role
from ..serializers import audit_to_dict, run_to_dict, user_to_dict
from ..services.audit import record_action
from ..validation import RequestData
from .admin import ensure_administrator_remains

blueprint = Blueprint("privacy", __name__, url_prefix="/privacy")


@blueprint.get("/export")
@require_role()
def export_personal_data():
    """Право на доступ і перенесення даних (статті 15 і 20)."""
    session = get_session()
    runs = session.scalars(select(TestRun).where(TestRun.started_by_id == g.user.id))
    audit = session.scalars(
        select(AuditRecord).where(AuditRecord.user_id == g.user.id)
    )
    return {
        "account": user_to_dict(g.user),
        "runs": [run_to_dict(run) for run in runs],
        "activity": [audit_to_dict(record) for record in audit],
    }


@blueprint.delete("/account")
@require_role()
def erase_account():
    """Право на забуття (стаття 17): технічні дані стають знеособленими."""
    password = RequestData.from_request().text("password", max_length=128)
    if not check_password_hash(g.user.password_hash, password):
        raise AuthenticationError("credentials_invalid")
    ensure_administrator_remains(g.user)
    session = get_session()
    # Зовнішні ключі користувача отримують значення NULL (ON DELETE SET NULL).
    session.delete(g.user)
    record_action(session, None, "erase", "user")
    session.commit()
    return "", 204
