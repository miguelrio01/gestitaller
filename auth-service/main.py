"""Punto de entrada de auth-service (puerto 5001)."""

import logging
import os

from dotenv import load_dotenv
from flask import Flask

from api_utils import registrar_manejadores_error
from clientes_client import ClientesClient
from repository import UsuarioRepositorio
from routes import bp
from service import AuthService


def _config_desde_entorno() -> dict:
    load_dotenv()
    return {
        "JWT_SECRET": os.getenv("JWT_SECRET"),
        "JWT_EXP_MINUTES": int(os.getenv("JWT_EXP_MINUTES", "60")),
        "DB_PATH": os.getenv("DB_PATH", "data/auth.db"),
        "ADMIN_EMAIL": os.getenv("ADMIN_EMAIL", "admin@taller.es"),
        "ADMIN_PASSWORD": os.getenv("ADMIN_PASSWORD"),
        "CLIENTES_URL": os.getenv("CLIENTES_URL", "http://localhost:5002"),
    }


def create_app(config: dict | None = None, clientes=None) -> Flask:
    """``clientes`` permite inyectar un doble de pruebas de clientes-service."""
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.config.update(_config_desde_entorno())
    if config:
        app.config.update(config)

    secreto = app.config.get("JWT_SECRET")
    if not secreto or len(secreto) < 32:
        raise RuntimeError("Define JWT_SECRET (mínimo 32 caracteres) en el entorno o en .env")

    servicio = AuthService(
        UsuarioRepositorio(app.config["DB_PATH"]),
        secreto,
        app.config["JWT_EXP_MINUTES"],
        clientes=clientes or ClientesClient(app.config["CLIENTES_URL"], secreto),
    )
    servicio.asegurar_admin_inicial(app.config.get("ADMIN_EMAIL"), app.config.get("ADMIN_PASSWORD"))
    app.extensions["auth_service"] = servicio

    app.register_blueprint(bp)
    registrar_manejadores_error(app)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5001")))
