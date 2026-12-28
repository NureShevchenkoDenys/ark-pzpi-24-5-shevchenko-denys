"""Спільні допоміжні функції модулів API."""

from __future__ import annotations

from typing import TypeVar

from flask import request
from sqlalchemy import Select, func, select

from ..database import get_session
from ..errors import NotFoundError, ValidationError
from ..models import Base

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 500

ModelType = TypeVar("ModelType", bound=Base)


def get_or_404(model: type[ModelType], identifier: object) -> ModelType:
    """Завантажує об'єкт або повідомляє про його відсутність."""
    item = get_session().get(model, identifier)
    if item is None:
        raise NotFoundError("not_found")
    return item


def query_integer(name: str, default: int, minimum: int, maximum: int) -> int:
    """Зчитує ціле число з рядка запиту."""
    raw = request.args.get(name)
    if raw is None:
        return default
    if not raw.isdecimal() or not minimum <= int(raw) <= maximum:
        raise ValidationError("field_invalid", field=name)
    return int(raw)


def paginate(statement: Select, serializer) -> dict:
    """Повертає одну сторінку результатів разом із загальною кількістю."""
    session = get_session()
    page = query_integer("page", 1, 1, 1_000_000)
    size = query_integer("page_size", DEFAULT_PAGE_SIZE, 1, MAX_PAGE_SIZE)
    total = session.scalar(
        select(func.count()).select_from(statement.order_by(None).subquery())
    )
    rows = session.scalars(statement.limit(size).offset((page - 1) * size))
    return {
        "items": [serializer(row) for row in rows],
        "page": page,
        "page_size": size,
        "total": total,
    }
