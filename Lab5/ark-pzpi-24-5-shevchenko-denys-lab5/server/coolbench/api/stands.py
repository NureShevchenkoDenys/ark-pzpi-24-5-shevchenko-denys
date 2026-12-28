"""Керування сенсорними стендами."""

from __future__ import annotations

from flask import Blueprint, g
from sqlalchemy import select

from ..database import get_session
from ..i18n import alphabetical_key
from ..models import Role, Stand
from ..security import generate_device_key, hash_device_key, require_role
from ..serializers import stand_to_dict
from ..services.audit import record_action
from ..validation import RequestData
from .common import get_or_404

blueprint = Blueprint("stands", __name__)

MIN_LIMIT_TEMPERATURE = 30
MAX_LIMIT_TEMPERATURE = 90


def _read_fields(data: RequestData, stand: Stand) -> None:
    """Переносить до моделі перевірені поля; наявні значення є запасними."""
    is_new = stand.id is None
    if is_new or data.has("name"):
        stand.name = data.text("name", min_length=2, max_length=100)
    if is_new or data.has("serial_number"):
        stand.serial_number = data.text("serial_number", min_length=3, max_length=40)
    stand.location = data.text("location", stand.location or "")
    stand.supply_voltage = data.number(
        "supply_voltage", stand.supply_voltage or 12.0, minimum=3, maximum=24
    )
    stand.max_temperature = data.number(
        "max_temperature",
        stand.max_temperature or 60.0,
        minimum=MIN_LIMIT_TEMPERATURE,
        maximum=MAX_LIMIT_TEMPERATURE,
    )


@blueprint.get("/stands")
@require_role()
def list_stands():
    stands = get_session().scalars(select(Stand)).all()
    ordered = sorted(stands, key=lambda stand: alphabetical_key(stand.name))
    return {"items": [stand_to_dict(stand) for stand in ordered]}


@blueprint.post("/stands")
@require_role(Role.ENGINEER)
def create_stand():
    session = get_session()
    device_key = generate_device_key()
    stand = Stand(device_key_hash=hash_device_key(device_key))
    _read_fields(RequestData.from_request(), stand)
    session.add(stand)
    session.flush()
    record_action(session, g.user, "create", "stand", stand.id)
    session.commit()
    # Ключ показується лише один раз: у базі даних є тільки його геш.
    return {**stand_to_dict(stand), "device_key": device_key}, 201


@blueprint.get("/stands/<int:stand_id>")
@require_role()
def read_stand(stand_id: int):
    return stand_to_dict(get_or_404(Stand, stand_id))


@blueprint.patch("/stands/<int:stand_id>")
@require_role(Role.ENGINEER)
def update_stand(stand_id: int):
    stand = get_or_404(Stand, stand_id)
    _read_fields(RequestData.from_request(), stand)
    record_action(get_session(), g.user, "update", "stand", stand.id)
    get_session().commit()
    return stand_to_dict(stand)


@blueprint.post("/stands/<int:stand_id>/device-key")
@require_role(Role.ENGINEER)
def rotate_device_key(stand_id: int):
    stand = get_or_404(Stand, stand_id)
    device_key = generate_device_key()
    stand.device_key_hash = hash_device_key(device_key)
    record_action(get_session(), g.user, "rotate_key", "stand", stand.id)
    get_session().commit()
    return {"device_key": device_key}


@blueprint.delete("/stands/<int:stand_id>")
@require_role(Role.ENGINEER)
def delete_stand(stand_id: int):
    session = get_session()
    session.delete(get_or_404(Stand, stand_id))
    record_action(session, g.user, "delete", "stand", stand_id)
    session.commit()
    return "", 204
