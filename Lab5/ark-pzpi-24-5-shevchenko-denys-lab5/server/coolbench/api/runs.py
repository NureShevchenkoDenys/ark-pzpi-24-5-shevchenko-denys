"""Випробування профілів і перегляд вимірювань."""

from __future__ import annotations

from flask import Blueprint, g, request
from sqlalchemy import select

from ..database import get_session
from ..models import CoolingProfile, Measurement, Role, Stand, TestRun
from ..security import require_role
from ..serializers import measurement_to_dict, run_to_dict
from ..services.audit import record_action
from ..services.run_lifecycle import finish_run, plan_run
from ..validation import RequestData
from .common import get_or_404, paginate, query_integer

blueprint = Blueprint("runs", __name__)

MIN_DURATION_SECONDS = 60
MAX_DURATION_SECONDS = 24 * 60 * 60


@blueprint.get("/runs")
@require_role()
def list_runs():
    statement = select(TestRun).order_by(TestRun.id.desc())
    stand_id = query_integer("stand_id", 0, 1, 2**31 - 1)
    if stand_id:
        statement = statement.where(TestRun.stand_id == stand_id)
    if request.args.get("status"):
        statement = statement.where(TestRun.status == request.args["status"])
    return paginate(statement, run_to_dict)


@blueprint.post("/runs")
@require_role()
def create_run():
    data = RequestData.from_request()
    session = get_session()
    run = plan_run(
        session,
        stand=get_or_404(Stand, data.integer("stand_id")),
        profile=get_or_404(CoolingProfile, data.integer("profile_id")),
        author=g.user,
        duration_seconds=data.integer(
            "duration_seconds",
            600,
            minimum=MIN_DURATION_SECONDS,
            maximum=MAX_DURATION_SECONDS,
        ),
        note=data.text("note", "", max_length=1000),
    )
    record_action(session, g.user, "create", "run", run.id)
    session.commit()
    return run_to_dict(run), 201


@blueprint.get("/runs/<int:run_id>")
@require_role()
def read_run(run_id: int):
    return run_to_dict(get_or_404(TestRun, run_id))


@blueprint.patch("/runs/<int:run_id>")
@require_role()
def update_run_note(run_id: int):
    run = get_or_404(TestRun, run_id)
    run.note = RequestData.from_request().text("note", max_length=1000)
    record_action(get_session(), g.user, "update", "run", run.id)
    get_session().commit()
    return run_to_dict(run)


@blueprint.post("/runs/<int:run_id>/stop")
@require_role()
def stop_run(run_id: int):
    run = get_or_404(TestRun, run_id)
    finish_run(run, aborted=True)
    record_action(get_session(), g.user, "stop", "run", run.id)
    get_session().commit()
    return run_to_dict(run)


@blueprint.delete("/runs/<int:run_id>")
@require_role(Role.ENGINEER)
def delete_run(run_id: int):
    session = get_session()
    session.delete(get_or_404(TestRun, run_id))
    record_action(session, g.user, "delete", "run", run_id)
    session.commit()
    return "", 204


@blueprint.get("/runs/<int:run_id>/measurements")
@require_role()
def list_measurements(run_id: int):
    get_or_404(TestRun, run_id)
    statement = (
        select(Measurement)
        .where(Measurement.run_id == run_id)
        .order_by(Measurement.sequence)
    )
    return paginate(statement, measurement_to_dict)
