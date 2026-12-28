"""Аналіз випробувань, порівняння профілів і рекомендації."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict

from flask import Blueprint, Response, request
from sqlalchemy import select

from ..database import get_session
from ..errors import ConflictError, ValidationError
from ..i18n import (
    localize_temperature,
    localize_temperature_difference,
    temperature_unit,
    translate,
)
from ..models import RunStatus, Stand, TestRun
from ..security import require_role
from ..services.recommendation import (
    RankedProfile,
    Weights,
    rank_profiles,
    summarize_profile,
)
from ..services.settings import load_settings
from ..services.thermal_analysis import RunMetrics, analyze_run
from ..services.transfer import measurements_to_csv
from .common import get_or_404

blueprint = Blueprint("analytics", __name__)

MAX_COMPARED_RUNS = 50
ABSOLUTE_FIELDS = ("mean_temperature", "peak_temperature")
DIFFERENCE_FIELDS = (
    "temperature_deviation",
    "tracking_error",
    "min_condensation_margin",
)
FRACTION_DIGITS = 4


def _analyze(run: TestRun, settings: dict[str, float]) -> RunMetrics:
    return analyze_run(
        run.measurements,
        voltage=run.stand.supply_voltage,
        target=run.profile.target_temperature,
        settling_band=settings["settling_band"],
    )


def _metrics_to_dict(metrics: RunMetrics) -> dict:
    """Округлює показники та переводить температури в одиниці користувача."""
    result = {
        key: round(value, FRACTION_DIGITS) if isinstance(value, float) else value
        for key, value in asdict(metrics).items()
    }
    for field in ABSOLUTE_FIELDS:
        result[field] = localize_temperature(getattr(metrics, field))
    for field in DIFFERENCE_FIELDS:
        result[field] = localize_temperature_difference(getattr(metrics, field))
    result["temperature_unit"] = temperature_unit()
    return result


def _ranked_to_dict(item: RankedProfile) -> dict:
    summary = item.summary
    interval = summary.power_interval
    return {
        "profile_id": summary.profile_id,
        "profile_name": summary.profile_name,
        "run_count": summary.run_count,
        "score": round(item.score, FRACTION_DIGITS),
        "is_pareto_optimal": item.is_pareto_optimal,
        "saving_percent": round(item.saving_percent, 1),
        "average_power": round(summary.power, FRACTION_DIGITS),
        "power_interval_95": None if interval is None else round(interval, 4),
        "tracking_error": localize_temperature_difference(summary.error),
        "settling_seconds": round(summary.settling, 1),
        "peak_temperature": localize_temperature(summary.peak),
    }


def _compare(runs: list[TestRun]) -> dict:
    """Групує випробування за профілями та ранжує профілі."""
    settings = load_settings(get_session())
    names: dict[int, str] = {}
    groups: dict[int, list[RunMetrics]] = defaultdict(list)
    for run in runs:
        names[run.profile_id] = run.profile.name
        groups[run.profile_id].append(_analyze(run, settings))
    summaries = [
        summarize_profile(profile_id, names[profile_id], metrics)
        for profile_id, metrics in groups.items()
    ]
    ranking = rank_profiles(summaries, Weights.from_settings(settings))
    return {
        "temperature_unit": temperature_unit(),
        "ranking": [_ranked_to_dict(item) for item in ranking],
        "explanation": _explain(ranking),
    }


def _explain(ranking: list[RankedProfile]) -> list[str]:
    """Формує пояснення лише з обчислених показників."""
    if len(ranking) < 2:
        return [translate("advice.single")]
    best = ranking[0]
    most_powerful = max(ranking, key=lambda item: item.summary.power)
    sentences = [
        translate(
            "advice.best",
            profile=best.summary.profile_name,
            score=best.score,
            power=best.summary.power,
            error=localize_temperature_difference(best.summary.error),
            unit=temperature_unit(),
        )
    ]
    if best is not most_powerful:
        sentences.append(
            translate(
                "advice.saving",
                profile=most_powerful.summary.profile_name,
                saving=best.saving_percent,
            )
        )
    return sentences


def _parse_run_ids() -> list[int]:
    parts = request.args.get("run_ids", "").split(",")
    if not all(part.strip().isdecimal() for part in parts):
        raise ValidationError("field_invalid", field="run_ids")
    identifiers = sorted({int(part) for part in parts})
    if len(identifiers) > MAX_COMPARED_RUNS:
        raise ValidationError("field_invalid", field="run_ids")
    return identifiers


@blueprint.get("/runs/<int:run_id>/metrics")
@require_role()
def read_metrics(run_id: int):
    settings = load_settings(get_session())
    return _metrics_to_dict(_analyze(get_or_404(TestRun, run_id), settings))


@blueprint.get("/runs/<int:run_id>/measurements.csv")
@require_role()
def export_measurements(run_id: int):
    run = get_or_404(TestRun, run_id)
    encoding = request.args.get("encoding", "utf-8")
    content = measurements_to_csv(run.measurements, encoding)
    return Response(
        content,
        content_type=f"text/csv; charset={encoding}",
        headers={"Content-Disposition": f"attachment; filename=run-{run.id}.csv"},
    )


@blueprint.get("/analytics/comparison")
@require_role()
def compare_runs():
    runs = [get_or_404(TestRun, run_id) for run_id in _parse_run_ids()]
    if len({run.stand_id for run in runs}) != 1:
        raise ConflictError("runs_incompatible")
    return _compare(runs)


@blueprint.get("/analytics/stands/<int:stand_id>/recommendation")
@require_role()
def recommend_profile(stand_id: int):
    get_or_404(Stand, stand_id)
    runs = get_session().scalars(
        select(TestRun)
        .where(
            TestRun.stand_id == stand_id,
            TestRun.status == RunStatus.COMPLETED.value,
        )
        .order_by(TestRun.id.desc())
        .limit(MAX_COMPARED_RUNS)
    )
    runs = list(runs)
    if not runs:
        raise ConflictError("not_enough_data")
    return _compare(runs)
