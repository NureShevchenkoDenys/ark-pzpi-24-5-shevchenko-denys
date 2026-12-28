"""Перетворення моделей на словники для відповідей API."""

from __future__ import annotations

from datetime import datetime

from .i18n import localize_temperature, localize_temperature_difference, translate
from .models import Alert, AuditRecord, CoolingProfile, Measurement, Stand, TestRun, User


def format_moment(moment: datetime | None) -> str | None:
    """Подає час у форматі ISO 8601 (UTC); місцевий час обчислює клієнт."""
    return None if moment is None else moment.isoformat(timespec="seconds")


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "locale": user.locale,
        "unit_system": user.unit_system,
        "time_zone": user.time_zone,
        "is_active": user.is_active,
        "consent_at": format_moment(user.consent_at),
        "created_at": format_moment(user.created_at),
    }


def stand_to_dict(stand: Stand) -> dict:
    return {
        "id": stand.id,
        "name": stand.name,
        "location": stand.location,
        "serial_number": stand.serial_number,
        "supply_voltage": stand.supply_voltage,
        "max_temperature": localize_temperature(stand.max_temperature),
        "last_seen_at": format_moment(stand.last_seen_at),
        "created_at": format_moment(stand.created_at),
    }


def profile_to_dict(profile: CoolingProfile) -> dict:
    return {
        "id": profile.id,
        "name": profile.name,
        "mode": profile.mode,
        "target_temperature": localize_temperature(profile.target_temperature),
        "hysteresis": localize_temperature_difference(profile.hysteresis),
        "fixed_duty": profile.fixed_duty,
        "kp": profile.kp,
        "ki": profile.ki,
        "kd": profile.kd,
        "min_duty": profile.min_duty,
        "max_duty": profile.max_duty,
        "status": profile.status,
        "author_id": profile.author_id,
        "approved_by_id": profile.approved_by_id,
        "created_at": format_moment(profile.created_at),
    }


def run_to_dict(run: TestRun) -> dict:
    return {
        "id": run.id,
        "stand_id": run.stand_id,
        "stand_name": run.stand.name,
        "profile_id": run.profile_id,
        "profile_name": run.profile.name,
        "started_by_id": run.started_by_id,
        "status": run.status,
        "duration_seconds": run.duration_seconds,
        "note": run.note,
        "created_at": format_moment(run.created_at),
        "started_at": format_moment(run.started_at),
        "finished_at": format_moment(run.finished_at),
    }


def measurement_to_dict(measurement: Measurement) -> dict:
    return {
        "sequence": measurement.sequence,
        "elapsed_seconds": measurement.elapsed_seconds,
        "temperature": localize_temperature(measurement.temperature),
        "humidity": measurement.humidity,
        "current": measurement.current,
        "fan_rpm": measurement.fan_rpm,
        "duty": measurement.duty,
    }


def alert_to_dict(alert: Alert) -> dict:
    return {
        "id": alert.id,
        "run_id": alert.run_id,
        "kind": alert.kind,
        "message": translate(f"alert.{alert.kind}"),
        "value": alert.value,
        "created_at": format_moment(alert.created_at),
        "acknowledged_at": format_moment(alert.acknowledged_at),
    }


def audit_to_dict(record: AuditRecord) -> dict:
    return {
        "id": record.id,
        "user_id": record.user_id,
        "action": record.action,
        "entity": record.entity,
        "entity_id": record.entity_id,
        "created_at": format_moment(record.created_at),
    }
