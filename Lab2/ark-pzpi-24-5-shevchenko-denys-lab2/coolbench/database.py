"""Підключення до бази даних і керування сеансами SQLAlchemy."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, current_app, g
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


def create_database(path: Path) -> Engine:
    """Створює рушій SQLite та відсутні таблиці."""
    engine = create_engine(f"sqlite:///{path.as_posix()}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        # SQLite за замовчуванням не перевіряє зовнішні ключі.
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    return engine


def init_database(app: Flask, engine: Engine) -> None:
    """Прив'язує базу даних до життєвого циклу HTTP-запиту."""
    app.extensions["engine"] = engine
    app.extensions["session_factory"] = sessionmaker(engine, expire_on_commit=False)

    @app.teardown_appcontext
    def close_session(_error):
        session = g.pop("session", None)
        if session is not None:
            session.close()


def get_session() -> Session:
    """Повертає сеанс бази даних поточного запиту."""
    if "session" not in g:
        g.session = current_app.extensions["session_factory"]()
    return g.session
