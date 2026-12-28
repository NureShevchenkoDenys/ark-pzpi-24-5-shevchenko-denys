"""Команди керування серверною частиною CoolBench."""

from __future__ import annotations

import argparse
import getpass
import logging
import os

from sqlalchemy import select
from werkzeug.security import generate_password_hash

from coolbench.app import create_app
from coolbench.models import (
    ControlMode,
    CoolingProfile,
    ProfileStatus,
    Role,
    Stand,
    User,
    utc_now,
)
from coolbench.security import hash_device_key
from coolbench.services.certificates import issue_self_signed, key_path_for

# Облікові дані призначені тільки для локальної демонстрації.
DEMO_PASSWORD = "CoolBench-2026"
DEMO_DEVICE_KEY = "demo-device-key-stand-1"
DEMO_USERS = (
    ("admin@coolbench.test", "Адміністратор системи", Role.ADMINISTRATOR),
    ("engineer@coolbench.test", "Інженер стенда", Role.ENGINEER),
    ("operator@coolbench.test", "Оператор стенда", Role.OPERATOR),
)
DEMO_PROFILES = (
    {"name": "Максимальний обдув", "mode": ControlMode.FIXED, "fixed_duty": 100.0},
    {"name": "Гістерезис 1,5 °C", "mode": ControlMode.HYSTERESIS, "hysteresis": 1.5},
    {
        "name": "ПІД-регулятор",
        "mode": ControlMode.PID,
        "kp": 12.0,
        "ki": 0.15,
        "kd": 5.0,
        "min_duty": 15.0,
    },
)
DEMO_TARGET_TEMPERATURE = 35.0


def create_administrator(session, email: str, password: str) -> None:
    """Додає обліковий запис першого адміністратора."""
    session.add(
        User(
            email=email.lower(),
            full_name="Адміністратор системи",
            password_hash=generate_password_hash(password),
            role=Role.ADMINISTRATOR.value,
            consent_at=utc_now(),
        )
    )
    session.commit()


def seed_demo_data(session) -> bool:
    """Заповнює порожню базу демонстраційними даними."""
    if session.scalar(select(User.id).limit(1)):
        return False
    password_hash = generate_password_hash(DEMO_PASSWORD)
    for email, full_name, role in DEMO_USERS:
        session.add(
            User(
                email=email,
                full_name=full_name,
                password_hash=password_hash,
                role=role.value,
                consent_at=utc_now(),
            )
        )
    session.add(
        Stand(
            name="Стенд № 1",
            location="Лабораторія, стіл 4",
            serial_number="CB-ESP32-0001",
            device_key_hash=hash_device_key(DEMO_DEVICE_KEY),
        )
    )
    for fields in DEMO_PROFILES:
        session.add(
            CoolingProfile(
                **{**fields, "mode": fields["mode"].value},
                target_temperature=DEMO_TARGET_TEMPERATURE,
                status=ProfileStatus.APPROVED.value,
            )
        )
    session.commit()
    return True


def run_server(app, host: str, port: int, use_https: bool) -> None:
    """Запускає багатопотоковий сервер, за потреби з TLS."""
    ssl_context = None
    if use_https:
        certificate = app.config["COOLBENCH"].certificate_path
        if not certificate.is_file():
            issue_self_signed(certificate)
        ssl_context = (str(certificate), str(key_path_for(certificate)))
    app.run(host=host, port=port, ssl_context=ssl_context, threaded=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Керування сервером CoolBench")
    commands = parser.add_subparsers(dest="command", required=True)
    administrator = commands.add_parser(
        "create-admin", help="створити першого адміністратора"
    )
    administrator.add_argument("email")
    commands.add_parser("seed-demo", help="додати демонстраційні дані")
    run = commands.add_parser("run", help="запустити сервер")
    run.add_argument("--host", default="127.0.0.1")
    run.add_argument("--port", type=int, default=8080)
    run.add_argument("--https", action="store_true", help="увімкнути TLS")
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    arguments = build_parser().parse_args()
    app = create_app()
    if arguments.command == "run":
        run_server(app, arguments.host, arguments.port, arguments.https)
        return
    with app.extensions["session_factory"]() as session:
        if arguments.command == "create-admin":
            password = os.environ.get("COOLBENCH_ADMIN_PASSWORD") or getpass.getpass(
                "Пароль адміністратора: "
            )
            create_administrator(session, arguments.email, password)
            print("Адміністратора створено.")
        elif seed_demo_data(session):
            print(f"Демонстраційні дані додано. Пароль: {DEMO_PASSWORD}")
        else:
            print("База вже містить дані, зміни не внесено.")


if __name__ == "__main__":
    main()
