"""Перегляд і підтвердження сповіщень."""

from __future__ import annotations

from flask import Blueprint, g, request
from sqlalchemy import select

from ..database import get_session
from ..models import Alert, utc_now
from ..security import require_role
from ..serializers import alert_to_dict
from ..services.audit import record_action
from .common import get_or_404, paginate

blueprint = Blueprint("alerts", __name__)


@blueprint.get("/alerts")
@require_role()
def list_alerts():
    statement = select(Alert).order_by(Alert.id.desc())
    if request.args.get("open") == "true":
        statement = statement.where(Alert.acknowledged_at.is_(None))
    return paginate(statement, alert_to_dict)


@blueprint.post("/alerts/<int:alert_id>/acknowledge")
@require_role()
def acknowledge_alert(alert_id: int):
    alert = get_or_404(Alert, alert_id)
    if alert.acknowledged_at is None:
        alert.acknowledged_at = utc_now()
        alert.acknowledged_by_id = g.user.id
        record_action(get_session(), g.user, "acknowledge", "alert", alert.id)
        get_session().commit()
    return alert_to_dict(alert)
