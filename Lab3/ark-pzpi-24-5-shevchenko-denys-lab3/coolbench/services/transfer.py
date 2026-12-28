"""Експорт та імпорт налаштувань, профілів і вимірювань."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..api.profiles import NUMERIC_FIELDS, apply_profile_fields
from ..errors import ValidationError
from ..models import CoolingProfile, Measurement, User
from ..validation import RequestData
from .settings import load_settings, save_setting

FORMAT_VERSION = 1
MAX_IMPORTED_PROFILES = 500
CSV_COLUMNS = (
    "sequence",
    "elapsed_seconds",
    "temperature",
    "humidity",
    "current",
    "fan_rpm",
    "duty",
)
# Кодування Windows-1251 потрібне для старих версій табличних процесорів.
CSV_ENCODINGS = {"utf-8": "utf-8-sig", "windows-1251": "cp1251"}


def export_configuration(session: Session) -> dict:
    """Готує параметри системи та профілі до перенесення."""
    fields = ("name", "mode", *NUMERIC_FIELDS)
    profiles = session.scalars(select(CoolingProfile).order_by(CoolingProfile.id))
    return {
        "format_version": FORMAT_VERSION,
        "settings": load_settings(session),
        "profiles": [
            {field: getattr(profile, field) for field in fields} for profile in profiles
        ],
    }


def import_configuration(session: Session, payload: object, author: User) -> dict:
    """Імпортує параметри та нові профілі; наявні профілі не змінюються."""
    data = RequestData(payload)
    if data.integer("format_version") != FORMAT_VERSION:
        raise ValidationError("import_invalid")
    settings = payload.get("settings", {})
    if not isinstance(settings, dict):
        raise ValidationError("import_invalid")
    reader = RequestData(settings)
    for key in settings:
        save_setting(session, key, reader.number(key))

    known = set(session.scalars(select(CoolingProfile.name)))
    created = 0
    profiles = (
        data.items("profiles", max_items=MAX_IMPORTED_PROFILES)
        if payload.get("profiles")
        else []
    )
    for item in profiles:
        # Імпортований профіль є чернеткою та потребує окремого погодження.
        profile = CoolingProfile(author_id=author.id)
        apply_profile_fields(item, profile)
        if profile.name not in known:
            known.add(profile.name)
            session.add(profile)
            created += 1
    return {"settings": len(settings), "profiles_created": created}


def measurements_to_csv(rows: Iterable[Measurement], encoding: str) -> bytes:
    """Формує CSV-файл у вибраній кодовій таблиці."""
    if encoding not in CSV_ENCODINGS:
        raise ValidationError("field_invalid", field="encoding")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(CSV_COLUMNS)
    for row in rows:
        writer.writerow([getattr(row, column) for column in CSV_COLUMNS])
    return buffer.getvalue().encode(CSV_ENCODINGS[encoding])
