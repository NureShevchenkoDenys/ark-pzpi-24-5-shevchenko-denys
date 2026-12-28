"""Інтерфейс для IoT-пристроїв, які розпізнаються за ключем."""

from __future__ import annotations

from flask import Blueprint, g

from ..database import get_session
from ..models import Measurement, utc_now
from ..security import require_device
from ..services.run_lifecycle import (
    accept_measurements,
    find_unfinished_run,
    finish_run,
    get_device_run,
    next_sequence,
)
from ..services.settings import load_settings
from ..validation import RequestData

blueprint = Blueprint("device", __name__)

MAX_BATCH_SIZE = 200


def _read_measurement(item: RequestData) -> Measurement:
    """Перевіряє фізичну допустимість одного вимірювання."""
    return Measurement(
        sequence=item.integer("sequence"),
        elapsed_seconds=item.number("elapsed_seconds", minimum=0),
        temperature=item.number("temperature", minimum=-40, maximum=125),
        humidity=item.number("humidity", minimum=0, maximum=100),
        current=item.number("current", minimum=0, maximum=10),
        fan_rpm=item.integer("fan_rpm", maximum=30_000),
        duty=item.number("duty", minimum=0, maximum=100),
    )


@blueprint.get("/device/assignment")
@require_device
def read_assignment():
    """Повідомляє пристрою його завдання або про відсутність завдань."""
    session = get_session()
    stand = g.stand
    stand.last_seen_at = utc_now()
    run = find_unfinished_run(session, stand)
    settings = load_settings(session)
    session.commit()

    response = {
        "max_temperature": stand.max_temperature,
        "supply_voltage": stand.supply_voltage,
        "report_interval_seconds": settings["report_interval_seconds"],
        "run": None,
    }
    if run is not None:
        profile = run.profile
        # Пристрій завжди отримує метричні значення без локалізації.
        response["run"] = {
            "id": run.id,
            "duration_seconds": run.duration_seconds,
            "next_sequence": next_sequence(session, run),
            "mode": profile.mode,
            "target_temperature": profile.target_temperature,
            "fixed_duty": profile.fixed_duty,
            "hysteresis": profile.hysteresis,
            "kp": profile.kp,
            "ki": profile.ki,
            "kd": profile.kd,
            "min_duty": profile.min_duty,
            "max_duty": profile.max_duty,
        }
    return response


@blueprint.post("/device/runs/<int:run_id>/measurements")
@require_device
def receive_measurements(run_id: int):
    session = get_session()
    items = RequestData.from_request().items("measurements", max_items=MAX_BATCH_SIZE)
    accepted = accept_measurements(
        session,
        get_device_run(session, g.stand, run_id),
        [_read_measurement(item) for item in items],
        load_settings(session),
    )
    session.commit()
    return {"accepted": accepted, "received": len(items)}


@blueprint.post("/device/runs/<int:run_id>/finish")
@require_device
def finish_device_run(run_id: int):
    session = get_session()
    aborted = RequestData.from_request().boolean("aborted", False)
    run = get_device_run(session, g.stand, run_id)
    finish_run(run, aborted=aborted)
    session.commit()
    return {"status": run.status}
