"""Реєстрація, вхід і власний профіль користувача."""

from __future__ import annotations

import re

from flask import Blueprint, g
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from ..database import get_session
from ..errors import AuthenticationError, ConflictError, ValidationError
from ..models import User, utc_now
from ..security import issue_token, require_role
from ..serializers import user_to_dict
from ..services.audit import record_action
from ..validation import RequestData

blueprint = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128


def read_email(data: RequestData) -> str:
    """Перевіряє адресу та приводить її до нижнього регістру."""
    email = data.text("email", max_length=254).lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValidationError("field_invalid", field="email")
    return email


def read_password(data: RequestData) -> str:
    return data.text(
        "password", min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH
    )


@blueprint.post("/auth/register")
def register():
    data = RequestData.from_request()
    email = read_email(data)
    password = read_password(data)
    full_name = data.text("full_name", min_length=2, max_length=120)
    if not data.boolean("consent", False):
        raise ValidationError("consent_required")

    session = get_session()
    if session.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("email_taken")
    user = User(
        email=email,
        full_name=full_name,
        password_hash=generate_password_hash(password),
        locale=data.choice("locale", ("uk", "en"), "uk"),
        consent_at=utc_now(),
    )
    session.add(user)
    session.flush()
    record_action(session, user, "register", "user", user.id)
    session.commit()
    return user_to_dict(user), 201


@blueprint.post("/auth/login")
def login():
    data = RequestData.from_request()
    email = read_email(data)
    password = data.text("password", max_length=MAX_PASSWORD_LENGTH)

    session = get_session()
    user = session.scalar(select(User).where(User.email == email))
    # Однакове повідомлення не розкриває, чи існує обліковий запис.
    if (
        user is None
        or not user.is_active
        or not check_password_hash(user.password_hash, password)
    ):
        raise AuthenticationError("credentials_invalid")
    record_action(session, user, "login", "user", user.id)
    session.commit()
    return {"token": issue_token(user), "user": user_to_dict(user)}


@blueprint.get("/auth/me")
@require_role()
def read_current_user():
    return user_to_dict(g.user)


@blueprint.patch("/auth/me")
@require_role()
def update_current_user():
    data = RequestData.from_request()
    user = g.user
    user.full_name = data.text(
        "full_name", user.full_name, min_length=2, max_length=120
    )
    user.locale = data.choice("locale", ("uk", "en"), user.locale)
    user.unit_system = data.choice(
        "unit_system", ("metric", "imperial"), user.unit_system
    )
    user.time_zone = data.text("time_zone", user.time_zone, max_length=64)
    if data.has("password"):
        user.password_hash = generate_password_hash(read_password(data))
        # Зміна пароля анулює всі раніше видані маркери.
        user.token_version += 1
    record_action(get_session(), user, "update", "user", user.id)
    get_session().commit()
    return user_to_dict(user)
