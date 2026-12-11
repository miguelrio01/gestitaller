"""Punto de entrada de ordenes-service (puerto 5003)."""

import logging
import os

from dotenv import load_dotenv
from flask import Flask

from api_utils import registrar_manejadores_error
from auth_client import AuthClient
from clientes_client import ClientesClient
from repository import OrdenesRepositorio
from routes import bp
from service import OrdenesService


def _config_desde_entorno() -> dict:
    load_dotenv()
    return {
        "JWT_SECRET": os.getenv("JWT_SECRET"),
        "DB_PATH": os.getenv("DB_PATH", "data/ordenes.db"),
        "CLIENTES_URL": os.getenv("CLIENTES_URL", "http://localhost:5002"),
        "AUTH_URL": os.getenv("AUTH_URL", "http://localhost:5001"),
        "TARIFA_HORA": float(os.getenv("TARIFA_HORA", "45")),
    }


def create_app(config: dict | None = None, clientes=None, auth=None) -> Flask:
    """``clientes`` y ``auth`` permiten inyectar dobles de pruebas de los otros servicios."""
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.config.update(_config_desde_entorno())
    if config:
        app.config.update(config)

    secreto = app.config.get("JWT_SECRET")
    if not secreto or len(secreto) < 32:
        raise RuntimeError("Define JWT_SECRET (mínimo 32 caracteres) en el entorno o en .env")

    app.extensions["ordenes_service"] = OrdenesService(
        OrdenesRepositorio(app.config["DB_PATH"]),
        clientes or ClientesClient(app.config["CLIENTES_URL"]),
        app.config["TARIFA_HORA"],
        auth=auth or AuthClient(app.config["AUTH_URL"]),
    )
    app.register_blueprint(bp)
    registrar_manejadores_error(app)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5003")))
