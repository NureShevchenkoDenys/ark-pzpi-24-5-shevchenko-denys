"""Фабрика застосунку Flask."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, send_from_directory

from .config import load_config
from .database import create_database, init_database
from .errors import register_error_handlers
from .features import BLUEPRINTS

API_PREFIX = "/api/v1"
MAX_REQUEST_BYTES = 2 * 1024 * 1024
WEB_DIR = Path(__file__).parent / "web"


def create_app(data_dir: str | Path | None = None) -> Flask:
    """Створює застосунок із власним каталогом даних."""
    app = Flask(__name__, static_folder=None)
    config = load_config(data_dir)
    app.config["COOLBENCH"] = config
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    init_database(app, create_database(config.database_path))
    register_error_handlers(app)
    for blueprint in BLUEPRINTS:
        module_prefix = blueprint.url_prefix or ""
        app.register_blueprint(blueprint, url_prefix=API_PREFIX + module_prefix)

    @app.get(f"{API_PREFIX}/health")
    def health():
        return {"status": "ok"}

    @app.get("/")
    @app.get("/<path:file_name>")
    def web_client(file_name: str = "index.html"):
        return send_from_directory(WEB_DIR, file_name)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

    return app
