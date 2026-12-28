"""Керування профілями охолодження та їх погодження."""

from __future__ import annotations

from flask import Blueprint, g, request
from sqlalchemy import select

from ..database import get_session
from ..errors import ConflictError, ValidationError
from ..i18n import alphabetical_key
from ..models import ControlMode, CoolingProfile, ProfileStatus, Role
from ..security import require_role
from ..serializers import profile_to_dict
from ..services.audit import record_action
from ..validation import RequestData
from .common import get_or_404

blueprint = Blueprint("profiles", __name__)

# Допустимі межі числових параметрів: назва -> (за замовчуванням, мін., макс.).
NUMERIC_FIELDS = {
    "target_temperature": (30.0, 15, 60),
    "fixed_duty": (100.0, 0, 100),
    "hysteresis": (1.0, 0.1, 10),
    "kp": (0.0, 0, 1000),
    "ki": (0.0, 0, 100),
    "kd": (0.0, 0, 1000),
    "min_duty": (0.0, 0, 100),
    "max_duty": (100.0, 0, 100),
}


def apply_profile_fields(data: RequestData, profile: CoolingProfile) -> None:
    """Перевіряє параметри профілю та записує їх до моделі."""
    profile.name = data.text(
        "name", *([profile.name] if profile.name else []), min_length=2, max_length=100
    )
    profile.mode = data.choice(
        "mode",
        [mode.value for mode in ControlMode],
        *([profile.mode] if profile.mode else []),
    )
    for field, (default, minimum, maximum) in NUMERIC_FIELDS.items():
        current = getattr(profile, field)
        fallback = default if current is None else current
        value = data.number(field, fallback, minimum=minimum, maximum=maximum)
        setattr(profile, field, value)
    if profile.min_duty > profile.max_duty:
        raise ValidationError("field_invalid", field="min_duty")


def _require_draft(profile: CoolingProfile) -> None:
    """Захищає погоджені профілі: від них залежать результати випробувань."""
    if profile.status != ProfileStatus.DRAFT.value:
        raise ConflictError("profile_locked")


@blueprint.get("/profiles")
@require_role()
def list_profiles():
    statement = select(CoolingProfile)
    status = request.args.get("status")
    if status:
        statement = statement.where(CoolingProfile.status == status)
    profiles = sorted(
        get_session().scalars(statement), key=lambda item: alphabetical_key(item.name)
    )
    return {"items": [profile_to_dict(profile) for profile in profiles]}


@blueprint.post("/profiles")
@require_role(Role.ENGINEER)
def create_profile():
    session = get_session()
    profile = CoolingProfile(author_id=g.user.id)
    apply_profile_fields(RequestData.from_request(), profile)
    session.add(profile)
    session.flush()
    record_action(session, g.user, "create", "profile", profile.id)
    session.commit()
    return profile_to_dict(profile), 201


@blueprint.get("/profiles/<int:profile_id>")
@require_role()
def read_profile(profile_id: int):
    return profile_to_dict(get_or_404(CoolingProfile, profile_id))


@blueprint.patch("/profiles/<int:profile_id>")
@require_role(Role.ENGINEER)
def update_profile(profile_id: int):
    profile = get_or_404(CoolingProfile, profile_id)
    _require_draft(profile)
    apply_profile_fields(RequestData.from_request(), profile)
    record_action(get_session(), g.user, "update", "profile", profile.id)
    get_session().commit()
    return profile_to_dict(profile)


@blueprint.post("/profiles/<int:profile_id>/approve")
@require_role(Role.ENGINEER)
def approve_profile(profile_id: int):
    profile = get_or_404(CoolingProfile, profile_id)
    _require_draft(profile)
    profile.status = ProfileStatus.APPROVED.value
    profile.approved_by_id = g.user.id
    record_action(get_session(), g.user, "approve", "profile", profile.id)
    get_session().commit()
    return profile_to_dict(profile)


@blueprint.post("/profiles/<int:profile_id>/archive")
@require_role(Role.ENGINEER)
def archive_profile(profile_id: int):
    profile = get_or_404(CoolingProfile, profile_id)
    profile.status = ProfileStatus.ARCHIVED.value
    record_action(get_session(), g.user, "archive", "profile", profile.id)
    get_session().commit()
    return profile_to_dict(profile)


@blueprint.delete("/profiles/<int:profile_id>")
@require_role(Role.ENGINEER)
def delete_profile(profile_id: int):
    session = get_session()
    profile = get_or_404(CoolingProfile, profile_id)
    _require_draft(profile)
    session.delete(profile)
    record_action(session, g.user, "delete", "profile", profile_id)
    session.commit()
    return "", 204
