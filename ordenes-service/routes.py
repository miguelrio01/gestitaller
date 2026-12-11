"""Endpoints REST de ordenes-service."""

from flask import Blueprint, current_app, g, jsonify, request

from api_utils import cuerpo_json
from security import requiere_rol
from service import ADMIN, CLIENTE, MECANICO, RECEPCION, OrdenesService

bp = Blueprint("ordenes", __name__)

EMPLEADOS = (ADMIN, RECEPCION, MECANICO)


def _servicio() -> OrdenesService:
    return current_app.extensions["ordenes_service"]


@bp.get("/health")
def health():
    return jsonify({"status": "ok", "servicio": "ordenes-service"})


# ---- Órdenes ---------------------------------------------------------------
@bp.post("/ordenes")
@requiere_rol(RECEPCION)
def abrir_orden():
    orden = _servicio().abrir_orden(cuerpo_json(), g.token)
    return jsonify(orden.to_dict()), 201


@bp.get("/ordenes")
@requiere_rol(*EMPLEADOS, CLIENTE)
def listar_ordenes():
    ordenes = _servicio().listar_ordenes(g.usuario, g.token, request.args.to_dict())
    return jsonify([o.to_dict(con_lineas=False) for o in ordenes])


@bp.get("/ordenes/<int:id_orden>")
@requiere_rol(*EMPLEADOS, CLIENTE)
def detalle_orden(id_orden: int):
    return jsonify(_servicio().obtener_orden(id_orden, g.usuario, g.token).to_dict())


@bp.patch("/ordenes/<int:id_orden>/mecanico")
@requiere_rol(RECEPCION)
def asignar_mecanico(id_orden: int):
    datos = cuerpo_json()
    return jsonify(_servicio().asignar_mecanico(id_orden, datos.get("id_mecanico"), g.token).to_dict())


@bp.post("/ordenes/<int:id_orden>/lineas")
@requiere_rol(MECANICO)
def registrar_trabajo(id_orden: int):
    orden = _servicio().registrar_trabajo(id_orden, cuerpo_json(), g.usuario)
    return jsonify(orden.to_dict()), 201


@bp.patch("/ordenes/<int:id_orden>/estado")
@requiere_rol(MECANICO, RECEPCION)
def cambiar_estado(id_orden: int):
    datos = cuerpo_json()
    return jsonify(_servicio().cambiar_estado(id_orden, datos.get("estado"), g.usuario).to_dict())


@bp.get("/ordenes/historial/<matricula>")
@requiere_rol(*EMPLEADOS)
def historial(matricula: str):
    return jsonify([o.to_dict() for o in _servicio().historial(matricula)])


# ---- Catálogo de piezas ---------------------------------------------------------
@bp.get("/piezas")
@requiere_rol(*EMPLEADOS)
def listar_piezas():
    return jsonify([p.to_dict() for p in _servicio().listar_piezas()])


@bp.get("/piezas/<referencia>")
@requiere_rol(*EMPLEADOS)
def obtener_pieza(referencia: str):
    return jsonify(_servicio().obtener_pieza(referencia).to_dict())


@bp.post("/piezas")
@requiere_rol(ADMIN)
def crear_pieza():
    return jsonify(_servicio().crear_pieza(cuerpo_json()).to_dict()), 201


@bp.put("/piezas/<referencia>")
@requiere_rol(ADMIN)
def actualizar_pieza(referencia: str):
    return jsonify(_servicio().actualizar_pieza(referencia, cuerpo_json()).to_dict())


@bp.delete("/piezas/<referencia>")
@requiere_rol(ADMIN)
def eliminar_pieza(referencia: str):
    _servicio().eliminar_pieza(referencia)
    return "", 204
