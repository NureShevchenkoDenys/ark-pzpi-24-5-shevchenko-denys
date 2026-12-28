"""Адміністрування: користувачі, параметри, журнал, копії, сертифікат."""

from __future__ import annotations

from flask import Blueprint, current_app, g, request
from sqlalchemy import func, select

from ..database import get_session
from ..errors import ConflictError, ValidationError
from ..i18n import alphabetical_key
from ..models import Alert, AuditRecord, Measurement, Role, Stand, TestRun, User
from ..security import require_role
from ..serializers import audit_to_dict, user_to_dict
from ..services.audit import record_action
from ..services.backup import create_backup, list_backups, restore_backup
from ..services.certificates import describe_certificate, issue_self_signed
from ..services.settings import load_settings, save_setting
from ..services.transfer import export_configuration, import_configuration
from ..validation import RequestData
from .common import get_or_404, paginate

blueprint = Blueprint("admin", __name__, url_prefix="/admin")

COUNTED_MODELS = {
    "users": User,
    "stands": Stand,
    "runs": TestRun,
    "measurements": Measurement,
    "alerts": Alert,
}


def ensure_administrator_remains(user: User) -> None:
    """Не дозволяє залишити систему без активного адміністратора."""
    if user.role != Role.ADMINISTRATOR.value or not user.is_active:
        return
    active = get_session().scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == Role.ADMINISTRATOR.value, User.is_active.is_(True))
    )
    if active <= 1:
        raise ConflictError("last_administrator")


@blueprint.get("/users")
@require_role(Role.ADMINISTRATOR)
def list_users():
    users = get_session().scalars(select(User)).all()
    ordered = sorted(users, key=lambda user: alphabetical_key(user.full_name))
    return {"items": [user_to_dict(user) for user in ordered]}


@blueprint.patch("/users/<int:user_id>")
@require_role(Role.ADMINISTRATOR)
def update_user(user_id: int):
    user = get_or_404(User, user_id)
    data = RequestData.from_request()
    role = data.choice("role", [role.value for role in Role], user.role)
    is_active = data.boolean("is_active", user.is_active)
    if role != Role.ADMINISTRATOR.value or not is_active:
        ensure_administrator_remains(user)
    user.role = role
    user.is_active = is_active
    record_action(get_session(), g.user, "update_access", "user", user.id)
    get_session().commit()
    return user_to_dict(user)


@blueprint.delete("/users/<int:user_id>")
@require_role(Role.ADMINISTRATOR)
def delete_user(user_id: int):
    session = get_session()
    user = get_or_404(User, user_id)
    ensure_administrator_remains(user)
    author = None if g.user is user else g.user
    record_action(session, author, "delete", "user", user_id)
    session.delete(user)
    session.commit()
    return "", 204


@blueprint.get("/settings")
@require_role(Role.ADMINISTRATOR)
def read_settings():
    return load_settings(get_session())


@blueprint.patch("/settings")
@require_role(Role.ADMINISTRATOR)
def update_settings():
    payload = request.get_json(silent=True)
    data = RequestData(payload)
    session = get_session()
    for key in payload:
        save_setting(session, key, data.number(key))
        record_action(session, g.user, "update", "setting", key)
    session.commit()
    return load_settings(session)


@blueprint.get("/audit")
@require_role(Role.ADMINISTRATOR)
def list_audit():
    statement = select(AuditRecord).order_by(AuditRecord.id.desc())
    if request.args.get("action"):
        statement = statement.where(AuditRecord.action == request.args["action"])
    return paginate(statement, audit_to_dict)


@blueprint.get("/statistics")
@require_role(Role.ADMINISTRATOR)
def read_statistics():
    session = get_session()
    return {
        name: session.scalar(select(func.count()).select_from(model))
        for name, model in COUNTED_MODELS.items()
    }


@blueprint.get("/backups")
@require_role(Role.ADMINISTRATOR)
def read_backups():
    return {"items": list_backups(current_app.config["COOLBENCH"].backup_dir)}


@blueprint.post("/backups")
@require_role(Role.ADMINISTRATOR)
def make_backup():
    session = get_session()
    record_action(session, g.user, "backup", "database")
    session.commit()
    path = create_backup(
        current_app.extensions["engine"], current_app.config["COOLBENCH"].backup_dir
    )
    return {"name": path.name, "size_bytes": path.stat().st_size}, 201


@blueprint.post("/backups/<name>/restore")
@require_role(Role.ADMINISTRATOR)
def restore_database(name: str):
    # Перед заміною вмісту бази сеанс потрібно від'єднати від неї.
    get_session().close()
    safety_copy = restore_backup(
        current_app.extensions["engine"],
        current_app.config["COOLBENCH"].backup_dir,
        name,
    )
    session = get_session()
    # Користувач, який відновлює дані, може бути відсутнім у старій копії.
    record_action(session, session.get(User, g.user.id), "restore", "database", name)
    session.commit()
    return {"restored": name, "safety_copy": safety_copy.name}


@blueprint.get("/export")
@require_role(Role.ADMINISTRATOR)
def export_data():
    return export_configuration(get_session())


@blueprint.post("/import")
@require_role(Role.ADMINISTRATOR)
def import_data():
    session = get_session()
    result = import_configuration(session, request.get_json(silent=True), g.user)
    record_action(session, g.user, "import", "configuration")
    session.commit()
    return result


@blueprint.get("/certificate")
@require_role(Role.ADMINISTRATOR)
def read_certificate():
    return describe_certificate(current_app.config["COOLBENCH"].certificate_path)


@blueprint.post("/certificate")
@require_role(Role.ADMINISTRATOR)
def renew_certificate():
    host = RequestData.from_request().text("host", "localhost", max_length=64)
    if not host.isascii() or not host.replace("-", "").replace(".", "").isalnum():
        raise ValidationError("field_invalid", field="host")
    path = current_app.config["COOLBENCH"].certificate_path
    issue_self_signed(path, host)
    record_action(get_session(), g.user, "renew", "certificate", host)
    get_session().commit()
    return {**describe_certificate(path), "restart_required": True}, 201
