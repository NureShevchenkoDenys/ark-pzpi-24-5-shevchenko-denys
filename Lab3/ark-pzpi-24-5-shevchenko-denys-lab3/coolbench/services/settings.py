"""Системні параметри зі значеннями за замовчуванням і допустимими межами."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from ..errors import ValidationError
from ..models import SystemSetting


@dataclass(frozen=True)
class SettingRule:
    default: float
    minimum: float
    maximum: float


RULES = {
    "weight_power": SettingRule(0.40, 0, 1),
    "weight_error": SettingRule(0.30, 0, 1),
    "weight_settling": SettingRule(0.15, 0, 1),
    "weight_peak": SettingRule(0.15, 0, 1),
    "settling_band": SettingRule(1.0, 0.1, 5),
    "condensation_margin": SettingRule(2.0, 0, 10),
    "stall_duty": SettingRule(30.0, 5, 100),
    "report_interval_seconds": SettingRule(5.0, 1, 60),
}


def load_settings(session: Session) -> dict[str, float]:
    """Поєднує значення за замовчуванням зі збереженими змінами."""
    values = {key: rule.default for key, rule in RULES.items()}
    values.update({row.key: row.value for row in session.query(SystemSetting)})
    return values


def save_setting(session: Session, key: str, value: float) -> None:
    """Зберігає параметр, якщо він відомий і належить дозволеному діапазону."""
    rule = RULES.get(key)
    if rule is None or not rule.minimum <= value <= rule.maximum:
        raise ValidationError("field_invalid", field=key)
    session.merge(SystemSetting(key=key, value=value))
