"""Utilidades HTTP comunes: lectura del cuerpo JSON y manejo de errores."""

import logging

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from errores import DatosInvalidos, ErrorAPI

log = logging.getLogger(__name__)


def cuerpo_json() -> dict:
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise DatosInvalidos("El cuerpo de la petición debe ser un objeto JSON")
    return datos


def registrar_manejadores_error(app: Flask) -> None:
    """Todas las respuestas de error se devuelven en JSON con el código correcto."""

    @app.errorhandler(ErrorAPI)
    def _error_api(err: ErrorAPI):
        return jsonify(err.to_dict()), err.status

    @app.errorhandler(HTTPException)
    def _error_http(err: HTTPException):
        return jsonify({"error": err.description or err.name}), err.code

    @app.errorhandler(Exception)
    def _error_inesperado(err: Exception):
        log.exception("Error no controlado")
        return jsonify({"error": "Error interno del servidor"}), 500

    @app.after_request
    def _cabeceras_seguridad(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Cache-Control", "no-store")
        return resp
