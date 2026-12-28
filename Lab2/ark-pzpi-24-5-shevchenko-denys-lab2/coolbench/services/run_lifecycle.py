"""Життєвий цикл випробування: створення, приймання даних, завершення."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..errors import ConflictError, NotFoundError
from ..models import (
    Alert,
    AlertKind,
    CoolingProfile,
    Measurement,
    ProfileStatus,
    RunStatus,
    Stand,
    TestRun,
    User,
    utc_now,
)
from .psychrometrics import condensation_margin

UNFINISHED_STATUSES = (RunStatus.PLANNED.value, RunStatus.RUNNING.value)
STALL_RPM = 100
STALL_SAMPLES = 3


def find_unfinished_run(session: Session, stand: Stand) -> TestRun | None:
    """Шукає заплановане або поточне випробування стенда."""
    return session.scalar(
        select(TestRun).where(
            TestRun.stand_id == stand.id, TestRun.status.in_(UNFINISHED_STATUSES)
        )
    )


def plan_run(
    session: Session,
    stand: Stand,
    profile: CoolingProfile,
    author: User,
    duration_seconds: int,
    note: str,
) -> TestRun:
    """Планує випробування погодженого профілю на вільному стенді."""
    if profile.status != ProfileStatus.APPROVED.value:
        raise ConflictError("profile_not_approved")
    if find_unfinished_run(session, stand) is not None:
        raise ConflictError("stand_busy")
    run = TestRun(
        stand=stand,
        profile=profile,
        started_by_id=author.id,
        duration_seconds=duration_seconds,
        note=note,
    )
    session.add(run)
    session.flush()
    return run


def get_device_run(session: Session, stand: Stand, run_id: int) -> TestRun:
    """Повертає випробування, яке належить саме цьому стенду."""
    run = session.get(TestRun, run_id)
    if run is None or run.stand_id != stand.id:
        raise NotFoundError("not_found")
    return run


def next_sequence(session: Session, run: TestRun) -> int:
    """Визначає номер, з якого пристрій має продовжити передавання."""
    last = session.scalar(
        select(func.max(Measurement.sequence)).where(Measurement.run_id == run.id)
    )
    return 0 if last is None else last + 1


def accept_measurements(
    session: Session,
    run: TestRun,
    measurements: Sequence[Measurement],
    settings: dict[str, float],
) -> int:
    """Зберігає пакет вимірювань і повертає кількість нових записів.

    Повторно передані вимірювання пропускаються, тому пристрій може безпечно
    повторити пакет після обриву зв'язку.
    """
    if run.status == RunStatus.PLANNED.value:
        run.status = RunStatus.RUNNING.value
        run.started_at = utc_now()
    elif run.status != RunStatus.RUNNING.value:
        raise ConflictError("run_state_invalid")

    known = set(
        session.scalars(
            select(Measurement.sequence).where(
                Measurement.run_id == run.id,
                Measurement.sequence.in_([item.sequence for item in measurements]),
            )
        )
    )
    fresh = {item.sequence: item for item in measurements if item.sequence not in known}
    for item in fresh.values():
        item.run_id = run.id
        session.add(item)
    _raise_alerts(session, run, list(fresh.values()), settings)
    run.stand.last_seen_at = utc_now()
    return len(fresh)


def finish_run(run: TestRun, *, aborted: bool) -> None:
    """Переводить незавершене випробування до кінцевого стану."""
    if run.status not in UNFINISHED_STATUSES:
        raise ConflictError("run_state_invalid")
    # Випробування без жодного вимірювання не може вважатися виконаним.
    was_running = run.status == RunStatus.RUNNING.value
    completed = was_running and not aborted
    run.status = (RunStatus.COMPLETED if completed else RunStatus.ABORTED).value
    run.finished_at = utc_now()


def _raise_alerts(
    session: Session,
    run: TestRun,
    measurements: Sequence[Measurement],
    settings: dict[str, float],
) -> None:
    """Створює не більше одного сповіщення кожного виду на випробування."""
    if not measurements:
        return
    ordered = sorted(measurements, key=lambda item: item.sequence)
    # Ознаки зупинки вентилятора можуть бути розподілені між кількома пакетами.
    history = _load_previous(session, run, before=ordered[0].sequence)
    existing = set(session.scalars(select(Alert.kind).where(Alert.run_id == run.id)))
    for kind, value in _detect_hazards([*history, *ordered], run.stand, settings):
        if kind.value not in existing:
            existing.add(kind.value)
            session.add(Alert(run_id=run.id, kind=kind.value, value=round(value, 2)))


def _load_previous(session: Session, run: TestRun, before: int) -> list[Measurement]:
    """Повертає останні збережені вимірювання перед новим пакетом."""
    rows = session.scalars(
        select(Measurement)
        .where(Measurement.run_id == run.id, Measurement.sequence < before)
        .order_by(Measurement.sequence.desc())
        .limit(STALL_SAMPLES - 1)
    )
    return list(rows)[::-1]


def _detect_hazards(
    measurements: Sequence[Measurement], stand: Stand, settings: dict[str, float]
) -> Iterable[tuple[AlertKind, float]]:
    """Послідовно перевіряє вимірювання на три види небезпеки."""
    stalled_samples = 0
    for item in measurements:
        if item.temperature > stand.max_temperature:
            yield AlertKind.OVERHEAT, item.temperature
        margin = condensation_margin(item.temperature, item.humidity)
        if margin < settings["condensation_margin"]:
            yield AlertKind.CONDENSATION, margin
        is_stalled = item.duty >= settings["stall_duty"] and item.fan_rpm < STALL_RPM
        # Кілька вимірювань поспіль відрізняють зупинку від розгону вентилятора.
        stalled_samples = stalled_samples + 1 if is_stalled else 0
        if stalled_samples >= STALL_SAMPLES:
            yield AlertKind.FAN_STALL, item.fan_rpm
