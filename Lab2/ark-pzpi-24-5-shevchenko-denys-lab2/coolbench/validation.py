"""Перевірка вхідних даних HTTP-запитів."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping

from flask import request

from .errors import ValidationError

REQUIRED = object()


class RequestData:
    """Надає перевірені значення полів JSON-об'єкта."""

    def __init__(self, payload: object) -> None:
        if not isinstance(payload, Mapping):
            raise ValidationError("field_invalid", field="body")
        self._payload = payload

    @classmethod
    def from_request(cls) -> RequestData:
        return cls(request.get_json(silent=True))

    def has(self, name: str) -> bool:
        return name in self._payload

    def _value(self, name: str, default: object) -> object:
        value = self._payload.get(name, default)
        if value is REQUIRED:
            raise ValidationError("field_required", field=name)
        return value

    def text(
        self,
        name: str,
        default: object = REQUIRED,
        *,
        min_length: int = 0,
        max_length: int = 150,
    ) -> str:
        value = self._value(name, default)
        if not isinstance(value, str):
            raise ValidationError("field_invalid", field=name)
        value = value.strip()
        if not min_length <= len(value) <= max_length:
            raise ValidationError("field_invalid", field=name)
        return value

    def number(
        self,
        name: str,
        default: object = REQUIRED,
        *,
        minimum: float = -math.inf,
        maximum: float = math.inf,
    ) -> float:
        value = self._value(name, default)
        # Тип bool є підтипом int, тому його потрібно відхилити окремо.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError("field_invalid", field=name)
        if not math.isfinite(value) or not minimum <= value <= maximum:
            raise ValidationError("field_invalid", field=name)
        return float(value)

    def integer(
        self,
        name: str,
        default: object = REQUIRED,
        *,
        minimum: int = 0,
        maximum: int = 2**31 - 1,
    ) -> int:
        value = self.number(name, default, minimum=minimum, maximum=maximum)
        if not value.is_integer():
            raise ValidationError("field_invalid", field=name)
        return int(value)

    def boolean(self, name: str, default: object = REQUIRED) -> bool:
        value = self._value(name, default)
        if not isinstance(value, bool):
            raise ValidationError("field_invalid", field=name)
        return value

    def choice(
        self, name: str, options: Iterable[str], default: object = REQUIRED
    ) -> str:
        value = self._value(name, default)
        if value not in tuple(options):
            raise ValidationError("field_invalid", field=name)
        return value

    def items(self, name: str, *, max_items: int) -> list[RequestData]:
        """Повертає непорожній список вкладених об'єктів."""
        value = self._value(name, REQUIRED)
        if not isinstance(value, list) or not 0 < len(value) <= max_items:
            raise ValidationError("field_invalid", field=name)
        return [RequestData(item) for item in value]
