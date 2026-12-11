"""Punto de entrada de clientes-service (puerto 5002)."""

import logging
import os

from dotenv import load_dotenv
from flask import Flask

from api_utils import registrar_manejadores_error
from repository import ClientesRepositorio
from routes import bp
from service import ClientesService


def _config_desde_entorno() -> dict:
    load_dotenv()
    return {
        "JWT_SECRET": os.getenv("JWT_SECRET"),
        "DB_PATH": os.getenv("DB_PATH", "data/clientes.db"),
    }


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.config.update(_config_desde_entorno())
    if config:
        app.config.update(config)

    secreto = app.config.get("JWT_SECRET")
    if not secreto or len(secreto) < 32:
        raise RuntimeError("Define JWT_SECRET (mínimo 32 caracteres) en el entorno o en .env")

    app.extensions["clientes_service"] = ClientesService(ClientesRepositorio(app.config["DB_PATH"]))
    app.register_blueprint(bp)
    registrar_manejadores_error(app)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5002")))
