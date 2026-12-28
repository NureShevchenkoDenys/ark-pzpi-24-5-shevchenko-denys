"""Помилки предметної області та їх перетворення на HTTP-відповіді."""

from __future__ import annotations

import logging

from flask import Flask, jsonify
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from .database import get_session
from .i18n import translate

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Базова очікувана помилка з кодом повідомлення та HTTP-статусом."""

    status = 400

    def __init__(self, code: str, **parameters: object) -> None:
        super().__init__(code)
        self.code = code
        self.parameters = parameters


class ValidationError(ApiError):
    status = 422


class AuthenticationError(ApiError):
    status = 401


class PermissionDeniedError(ApiError):
    status = 403


class NotFoundError(ApiError):
    status = 404


class ConflictError(ApiError):
    status = 409


def _error_response(code: str, status: int, **parameters: object):
    message = translate(f"error.{code}", **parameters)
    return jsonify({"error": {"code": code, "message": message}}), status


def register_error_handlers(app: Flask) -> None:
    """Забезпечує єдиний формат помилок для всіх клієнтів."""

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return _error_response(error.code, error.status, **error.parameters)

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(error: IntegrityError):
        logger.info("Порушення обмеження бази даних: %s", error.orig)
        get_session().rollback()
        return _error_response("constraint_violation", 409)

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        code = "not_found" if error.code == 404 else "bad_request"
        return _error_response(code, error.code or 400, field="URL")

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        logger.exception("Непередбачена помилка", exc_info=error)
        return _error_response("internal", 500)
