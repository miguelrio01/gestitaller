"""Endpoints REST de auth-service."""

from flask import Blueprint, current_app, g, jsonify, request

from api_utils import cuerpo_json
from models import Rol
from security import requiere_rol
from service import AuthService

bp = Blueprint("auth", __name__)

ADMIN = Rol.ADMINISTRADOR.value
RECEPCION = Rol.RECEPCIONISTA.value


def _servicio() -> AuthService:
    return current_app.extensions["auth_service"]


@bp.get("/health")
def health():
    return jsonify({"status": "ok", "servicio": "auth-service"})


# ---- Autenticación ------------------------------------------------------
@bp.post("/auth/login")
def login():
    datos = cuerpo_json()
    return jsonify(_servicio().login(datos.get("email"), datos.get("password")))


@bp.post("/auth/registro")
def registro():
    """Alta pública de clientes: exige DNI y matrícula de una ficha existente."""
    return jsonify(_servicio().registrar_cliente(cuerpo_json())), 201


@bp.put("/auth/me/password")
@requiere_rol()
def cambiar_password():
    datos = cuerpo_json()
    _servicio().cambiar_password(g.usuario.id, datos.get("password_actual"), datos.get("password_nueva"))
    return jsonify({"mensaje": "Contraseña actualizada"})


@bp.get("/auth/me")
@requiere_rol()
def yo():
    return jsonify(_servicio().obtener_usuario(g.usuario.id).to_dict())


# ---- Usuarios (solo Administrador) --------------------------------------
@bp.get("/usuarios")
@requiere_rol(ADMIN)
def listar_usuarios():
    usuarios = _servicio().listar_usuarios(request.args.get("rol"))
    return jsonify([u.to_dict() for u in usuarios])


@bp.post("/usuarios")
@requiere_rol(ADMIN)
def crear_usuario():
    usuario = _servicio().crear_usuario(cuerpo_json())
    return jsonify(usuario.to_dict()), 201


@bp.get("/usuarios/<int:id_usuario>")
@requiere_rol(ADMIN)
def obtener_usuario(id_usuario: int):
    return jsonify(_servicio().obtener_usuario(id_usuario).to_dict())


@bp.put("/usuarios/<int:id_usuario>")
@requiere_rol(ADMIN)
def actualizar_usuario(id_usuario: int):
    usuario = _servicio().actualizar_usuario(id_usuario, cuerpo_json(), g.usuario.id)
    return jsonify(usuario.to_dict())


@bp.delete("/usuarios/<int:id_usuario>")
@requiere_rol(ADMIN)
def eliminar_usuario(id_usuario: int):
    _servicio().eliminar_usuario(id_usuario, g.usuario.id)
    return "", 204


# ---- Mecánicos (la recepción los necesita para asignar órdenes) -----------
@bp.get("/usuarios/mecanicos")
@requiere_rol(ADMIN, RECEPCION)
def listar_mecanicos():
    return jsonify([u.to_dict() for u in _servicio().listar_mecanicos()])
