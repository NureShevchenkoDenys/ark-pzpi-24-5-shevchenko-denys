"""Автентифікація користувачів і пристроїв та перевірка ролей."""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import select

from .database import get_session
from .errors import AuthenticationError, PermissionDeniedError
from .models import Role, Stand, User

DEVICE_KEY_HEADER = "X-Device-Key"
DEVICE_KEY_LENGTH_BYTES = 24
TOKEN_SALT = "coolbench-access-token"
ROLE_LEVELS = {Role.OPERATOR: 1, Role.ENGINEER: 2, Role.ADMINISTRATOR: 3}


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(
        current_app.config["COOLBENCH"].secret_key, salt=TOKEN_SALT
    )


def issue_token(user: User) -> str:
    """Створює підписаний маркер доступу з обмеженим строком дії."""
    return _serializer().dumps({"id": user.id, "version": user.token_version})


def generate_device_key() -> str:
    return secrets.token_urlsafe(DEVICE_KEY_LENGTH_BYTES)


def hash_device_key(device_key: str) -> str:
    """Обчислює геш ключа: сам ключ у базі даних не зберігається."""
    return hashlib.sha256(device_key.encode("utf-8")).hexdigest()


def _authenticate_user() -> User:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("token_invalid")
    lifetime = current_app.config["COOLBENCH"].token_lifetime_seconds
    try:
        payload = _serializer().loads(token, max_age=lifetime)
    except BadSignature as error:
        raise AuthenticationError("token_invalid") from error
    user = get_session().get(User, payload["id"])
    if user is None or not user.is_active or user.token_version != payload["version"]:
        raise AuthenticationError("token_invalid")
    return user


def require_role(minimum: Role = Role.OPERATOR) -> Callable:
    """Декоратор, що допускає користувачів із роллю не нижче заданої."""

    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.user = _authenticate_user()
            if ROLE_LEVELS[Role(g.user.role)] < ROLE_LEVELS[minimum]:
                raise PermissionDeniedError("role_insufficient")
            return view(*args, **kwargs)

        return wrapper

    return decorator


def require_device(view: Callable) -> Callable:
    """Декоратор, що розпізнає стенд за ключем пристрою."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        key_hash = hash_device_key(request.headers.get(DEVICE_KEY_HEADER, ""))
        stand = get_session().scalar(
            select(Stand).where(Stand.device_key_hash == key_hash)
        )
        if stand is None:
            raise AuthenticationError("device_key_invalid")
        g.stand = stand
        return view(*args, **kwargs)

    return wrapper
