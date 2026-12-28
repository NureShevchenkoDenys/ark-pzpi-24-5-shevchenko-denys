"""Налаштування серверної частини, що зчитуються зі змінних середовища."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

SECRET_FILE_NAME = "secret.key"
SECRET_LENGTH_BYTES = 48


@dataclass(frozen=True)
class Config:
    """Незмінний набір параметрів одного екземпляра застосунку."""

    data_dir: Path
    secret_key: str
    certificate_path: Path
    token_lifetime_seconds: int = 8 * 60 * 60

    @property
    def database_path(self) -> Path:
        return self.data_dir / "coolbench.db"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"


def load_config(data_dir: str | Path | None = None) -> Config:
    """Створює конфігурацію та каталог даних, якщо його ще немає."""
    directory = Path(data_dir or os.environ.get("COOLBENCH_DATA_DIR", "instance"))
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    return Config(
        data_dir=directory,
        secret_key=_load_secret(directory),
        certificate_path=directory / "server.crt",
    )


def _load_secret(directory: Path) -> str:
    """Бере секрет із середовища або створює його під час першого запуску."""
    from_environment = os.environ.get("COOLBENCH_SECRET")
    if from_environment:
        return from_environment
    secret_file = directory / SECRET_FILE_NAME
    if not secret_file.exists():
        secret_file.write_text(
            secrets.token_urlsafe(SECRET_LENGTH_BYTES), encoding="utf-8"
        )
    return secret_file.read_text(encoding="utf-8").strip()
