"""Резервне копіювання та відновлення бази даних."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Engine

from ..errors import ApiError
from ..models import Base

BACKUP_NAME_PATTERN = re.compile(r"coolbench-\d{8}-\d{6}-\d{6}\.db")


def create_backup(engine: Engine, directory: Path) -> Path:
    """Створює узгоджену копію бази без зупинки сервера."""
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    path = directory / f"coolbench-{stamp}.db"
    with closing(sqlite3.connect(path)) as destination:
        _copy_from_engine(engine, destination)
    return path


def list_backups(directory: Path) -> list[dict]:
    """Повертає наявні копії, починаючи з найновішої."""
    if not directory.exists():
        return []
    files = [
        path for path in directory.iterdir() if BACKUP_NAME_PATTERN.fullmatch(path.name)
    ]
    return [
        {"name": path.name, "size_bytes": path.stat().st_size}
        for path in sorted(files, reverse=True)
    ]


def restore_backup(engine: Engine, directory: Path, name: str) -> Path:
    """Відновлює базу з копії та повертає страхову копію попереднього стану."""
    path = directory / name
    # Шаблон імені не дає вийти за межі каталогу резервних копій.
    if not BACKUP_NAME_PATTERN.fullmatch(name) or not path.is_file():
        raise ApiError("backup_invalid")
    with closing(sqlite3.connect(path)) as source:
        _verify_backup(source)
        safety_copy = create_backup(engine, directory)
        connection = engine.raw_connection()
        try:
            source.backup(connection.driver_connection)
        finally:
            connection.close()
    return safety_copy


def _copy_from_engine(engine: Engine, destination: sqlite3.Connection) -> None:
    connection = engine.raw_connection()
    try:
        connection.driver_connection.backup(destination)
    finally:
        connection.close()


def _verify_backup(source: sqlite3.Connection) -> None:
    """Перевіряє цілісність файлу та наявність усіх таблиць."""
    try:
        status = source.execute("PRAGMA integrity_check").fetchone()[0]
        rows = source.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        tables = {row[0] for row in rows}
    except sqlite3.DatabaseError as error:
        raise ApiError("backup_invalid") from error
    if status != "ok" or not set(Base.metadata.tables) <= tables:
        raise ApiError("backup_invalid")
