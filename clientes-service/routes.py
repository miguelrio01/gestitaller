"""Endpoints REST de clientes-service."""

from flask import Blueprint, current_app, g, jsonify, request

from api_utils import cuerpo_json
from security import requiere_rol
from service import ClientesService

bp = Blueprint("clientes", __name__)

ADMIN, RECEPCION, MECANICO, CLIENTE = "ADMINISTRADOR", "RECEPCIONISTA", "MECANICO", "CLIENTE"
# Rol interno: solo lo tienen los tokens de un minuto que firma auth-service
SERVICIO = "SERVICIO"
EMPLEADOS = (ADMIN, RECEPCION, MECANICO)


def _servicio() -> ClientesService:
    return current_app.extensions["clientes_service"]


@bp.get("/health")
def health():
    return jsonify({"status": "ok", "servicio": "clientes-service"})


# ---- Clientes (RF-03) -----------------------------------------------------
@bp.get("/clientes")
@requiere_rol(RECEPCION)
def listar_clientes():
    clientes = _servicio().listar_clientes(request.args.get("q"))
    return jsonify([c.to_dict() for c in clientes])


@bp.post("/clientes")
@requiere_rol(RECEPCION)
def crear_cliente():
    return jsonify(_servicio().crear_cliente(cuerpo_json()).to_dict()), 201


@bp.get("/clientes/<int:id_cliente>")
@requiere_rol(RECEPCION)
def obtener_cliente(id_cliente: int):
    return jsonify(_servicio().obtener_cliente(id_cliente).to_dict(con_vehiculos=True))


@bp.put("/clientes/<int:id_cliente>")
@requiere_rol(RECEPCION)
def actualizar_cliente(id_cliente: int):
    return jsonify(_servicio().actualizar_cliente(id_cliente, cuerpo_json()).to_dict())


@bp.delete("/clientes/<int:id_cliente>")
@requiere_rol(RECEPCION)
def eliminar_cliente(id_cliente: int):
    _servicio().eliminar_cliente(id_cliente)
    return "", 204


# ---- Vehículos de un cliente (RF-04) -------------------------------------
@bp.post("/clientes/<int:id_cliente>/vehiculos")
@requiere_rol(RECEPCION)
def registrar_vehiculo(id_cliente: int):
    vehiculo = _servicio().registrar_vehiculo(id_cliente, cuerpo_json())
    return jsonify(vehiculo.to_dict()), 201


@bp.get("/clientes/<int:id_cliente>/vehiculos")
@requiere_rol(RECEPCION)
def vehiculos_de_cliente(id_cliente: int):
    cliente = _servicio().obtener_cliente(id_cliente)
    return jsonify([v.to_dict() for v in cliente.listar_vehiculos()])


# ---- Vista del propio cliente (rol CLIENTE) --------------------------------
@bp.get("/clientes/me")
@requiere_rol(CLIENTE)
def mi_ficha():
    return jsonify(_servicio().obtener_cliente_de_usuario(g.usuario.id).to_dict(con_vehiculos=True))


@bp.get("/clientes/me/vehiculos")
@requiere_rol(CLIENTE)
def mis_vehiculos():
    cliente = _servicio().obtener_cliente_de_usuario(g.usuario.id)
    return jsonify([v.to_dict() for v in cliente.listar_vehiculos()])


# ---- Vehículos ---------------------------------------------------------------
@bp.get("/vehiculos")
@requiere_rol(*EMPLEADOS)
def listar_vehiculos():
    return jsonify([v.to_dict() for v in _servicio().listar_vehiculos()])


@bp.get("/vehiculos/<matricula>")
@requiere_rol(*EMPLEADOS)
def obtener_vehiculo(matricula: str):
    return jsonify(_servicio().obtener_vehiculo(matricula).to_dict())


@bp.put("/vehiculos/<matricula>")
@requiere_rol(RECEPCION)
def actualizar_vehiculo(matricula: str):
    return jsonify(_servicio().actualizar_vehiculo(matricula, cuerpo_json()).to_dict())


@bp.delete("/vehiculos/<matricula>")
@requiere_rol(RECEPCION)
def eliminar_vehiculo(matricula: str):
    _servicio().eliminar_vehiculo(matricula)
    return "", 204


# ---- Endpoints internos (servicio a servicio) ------------------------------------
# No se publican en el gateway ni en el servidor web: solo auth-service los usa
# durante el registro de un cliente.
@bp.post("/interno/clientes/verificar")
@requiere_rol(SERVICIO)
def verificar_para_registro():
    datos = cuerpo_json()
    cliente = _servicio().verificar_para_registro(datos.get("dni"), datos.get("matricula"))
    return jsonify({"id": cliente.id, "nombre": cliente.nombre})


@bp.put("/interno/clientes/<int:id_cliente>/cuenta")
@requiere_rol(SERVICIO)
def vincular_cuenta(id_cliente: int):
    cliente = _servicio().vincular_cuenta(id_cliente, cuerpo_json().get("id_usuario"))
    return jsonify({"id": cliente.id, "id_usuario": cliente.id_usuario})
