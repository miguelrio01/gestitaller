"""Genera web/static/openapi.json, la especificación OpenAPI 3 de la API.

Flask no genera documentación automática como FastAPI, así que la describimos
aquí y la interfaz web la muestra con Swagger UI en /docs.html.
Ejecuta este script si cambias algún endpoint:  python scripts/generar_openapi.py
"""

import json
from pathlib import Path

SALIDA = Path(__file__).resolve().parent.parent / "web" / "static" / "openapi.json"

ERR = {"$ref": "#/components/schemas/Error"}


def r(desc, esquema=None):
    resp = {"description": desc}
    if esquema:
        resp["content"] = {"application/json": {"schema": esquema}}
    return resp


def errores(*codigos):
    textos = {400: "Datos no válidos", 401: "Sin token o token no válido", 403: "Rol sin permiso",
              404: "No encontrado", 409: "Conflicto (duplicado, stock, transición no permitida)",
              429: "Demasiados intentos", 503: "Servicio dependiente no disponible"}
    return {str(c): r(textos[c], ERR) for c in codigos}


def ref(nombre):
    return {"$ref": f"#/components/schemas/{nombre}"}


def lista(nombre):
    return {"type": "array", "items": ref(nombre)}


def op(tag, resumen, roles, ok, cuerpo=None, params=None, publico=False, err=(400, 401, 403, 404)):
    o = {"tags": [tag], "summary": resumen,
         "description": f"**Roles:** {roles}", "responses": {**ok, **errores(*err)}}
    if publico:
        o["security"] = []
    if cuerpo:
        o["requestBody"] = {"required": True, "content": {"application/json": {"schema": ref(cuerpo)}}}
    if params:
        o["parameters"] = params
    return o


def path(nombre, tipo="string", ejemplo=None):
    p = {"name": nombre, "in": "path", "required": True, "schema": {"type": tipo}}
    if ejemplo is not None:
        p["example"] = ejemplo
    return p


def query(nombre, tipo="string", desc=""):
    return {"name": nombre, "in": "query", "required": False, "schema": {"type": tipo}, "description": desc}


ESTADOS = ["RECIBIDA", "EN_DIAGNOSTICO", "EN_REPARACION", "FINALIZADA", "ENTREGADA"]
ROLES = ["ADMINISTRADOR", "RECEPCIONISTA", "MECANICO", "CLIENTE"]
EMP = "Administrador, Recepcionista, Mecánico"

schemas = {
    "Error": {"type": "object", "properties": {"error": {"type": "string"}, "detalles": {"type": "object"}}},
    "Login": {"type": "object", "required": ["email", "password"], "properties": {
        "email": {"type": "string", "example": "admin@taller.es"}, "password": {"type": "string", "example": "CambiaEsto123"}}},
    "Token": {"type": "object", "properties": {"access_token": {"type": "string"}, "token_type": {"type": "string", "example": "Bearer"},
                                               "expires_in": {"type": "integer"}, "usuario": ref("Usuario")}},
    "Registro": {"type": "object", "required": ["email", "password", "dni", "matricula"], "properties": {
        "email": {"type": "string", "example": "carla@correo.es"}, "password": {"type": "string", "example": "Carla12345"},
        "dni": {"type": "string", "example": "12345678Z", "description": "DNI de la ficha de cliente"},
        "matricula": {"type": "string", "example": "4321FTV", "description": "Matrícula de uno de sus vehículos"}}},
    "CambioPassword": {"type": "object", "required": ["password_actual", "password_nueva"], "properties": {
        "password_actual": {"type": "string"}, "password_nueva": {"type": "string"}}},
    "Verificacion": {"type": "object", "required": ["dni", "matricula"], "properties": {
        "dni": {"type": "string"}, "matricula": {"type": "string"}}},
    "Usuario": {"type": "object", "properties": {"id": {"type": "integer"}, "nombre": {"type": "string"}, "email": {"type": "string"},
                                                 "rol": {"type": "string", "enum": ROLES}, "especialidad": {"type": "string"}}},
    "UsuarioNuevo": {"type": "object", "required": ["nombre", "email", "password", "rol"], "properties": {
        "nombre": {"type": "string", "example": "Mario Mecánico"}, "email": {"type": "string", "example": "mario@taller.es"},
        "password": {"type": "string", "example": "Mario12345"}, "rol": {"type": "string", "enum": ROLES, "example": "MECANICO"},
        "especialidad": {"type": "string", "example": "Frenos"}}},
    "UsuarioCambios": {"type": "object", "properties": {"nombre": {"type": "string"}, "email": {"type": "string"},
                                                        "password": {"type": "string"}, "rol": {"type": "string", "enum": ROLES},
                                                        "especialidad": {"type": "string"}}},
    "Cliente": {"type": "object", "properties": {"id": {"type": "integer"}, "id_usuario": {"type": "integer", "nullable": True},
                                                 "nombre": {"type": "string"}, "dni": {"type": "string"}, "telefono": {"type": "string"},
                                                 "email": {"type": "string"}, "vehiculos": lista("Vehiculo")}},
    "ClienteNuevo": {"type": "object", "required": ["nombre", "dni", "telefono", "email"], "properties": {
        "nombre": {"type": "string", "example": "Carla Cliente"}, "dni": {"type": "string", "example": "12345678Z"},
        "telefono": {"type": "string", "example": "600123456"}, "email": {"type": "string", "example": "carla@correo.es"},
        "id_usuario": {"type": "integer", "nullable": True, "description": "Usuario con rol CLIENTE vinculado"}}},
    "Vehiculo": {"type": "object", "properties": {"matricula": {"type": "string"}, "marca": {"type": "string"}, "modelo": {"type": "string"},
                                                  "anio": {"type": "integer"}, "kilometraje": {"type": "integer"}, "id_cliente": {"type": "integer"}}},
    "VehiculoNuevo": {"type": "object", "required": ["matricula", "marca", "modelo", "anio"], "properties": {
        "matricula": {"type": "string", "example": "4321FTV"}, "marca": {"type": "string", "example": "Seat"},
        "modelo": {"type": "string", "example": "León"}, "anio": {"type": "integer", "example": 2019},
        "kilometraje": {"type": "integer", "example": 64000}}},
    "VehiculoCambios": {"type": "object", "properties": {"marca": {"type": "string"}, "modelo": {"type": "string"}, "anio": {"type": "integer"},
                                                         "kilometraje": {"type": "integer"}, "id_cliente": {"type": "integer", "description": "Nuevo propietario"}}},
    "Pieza": {"type": "object", "required": ["referencia", "nombre", "precio"], "properties": {
        "referencia": {"type": "string", "example": "PF-001"}, "nombre": {"type": "string", "example": "Pastillas de freno"},
        "precio": {"type": "number", "example": 35.5}, "stock": {"type": "integer", "example": 4}}},
    "PiezaCambios": {"type": "object", "properties": {"nombre": {"type": "string"}, "precio": {"type": "number"}, "stock": {"type": "integer"}}},
    "OrdenNueva": {"type": "object", "required": ["matricula", "averia"], "properties": {
        "matricula": {"type": "string", "example": "4321FTV"}, "averia": {"type": "string", "example": "Chirrido al frenar"},
        "id_mecanico": {"type": "integer", "nullable": True}}},
    "Linea": {"type": "object", "properties": {"id": {"type": "integer"}, "tipo": {"type": "string", "enum": ["MANO_OBRA", "PIEZA"]},
                                               "descripcion": {"type": "string"}, "cantidad": {"type": "number"}, "precio": {"type": "number"},
                                               "subtotal": {"type": "number"}, "referencia": {"type": "string"}}},
    "Orden": {"type": "object", "properties": {
        "id": {"type": "integer"}, "matricula": {"type": "string"}, "averia": {"type": "string"},
        "estado": {"type": "string", "enum": ESTADOS}, "fecha_entrada": {"type": "string"}, "fecha_salida": {"type": "string", "nullable": True},
        "id_mecanico": {"type": "integer", "nullable": True}, "lineas": lista("Linea"),
        "importe": {"type": "object", "properties": {"subtotal": {"type": "number"}, "iva": {"type": "number"}, "total": {"type": "number"}}}}},
    "Trabajo": {"type": "object", "description": "Indica al menos una lista.", "properties": {
        "mano_obra": {"type": "array", "items": {"type": "object", "required": ["horas"], "properties": {
            "descripcion": {"type": "string", "example": "Sustitución de pastillas"}, "horas": {"type": "number", "example": 1.5},
            "precio_hora": {"type": "number", "example": 40, "description": "Opcional; por defecto TARIFA_HORA"}}}},
        "piezas": {"type": "array", "items": {"type": "object", "required": ["referencia", "cantidad"], "properties": {
            "referencia": {"type": "string", "example": "PF-001"}, "cantidad": {"type": "integer", "example": 2}}}}}},
    "AsignarCuenta": {"type": "object", "required": ["id_usuario"], "properties": {"id_usuario": {"type": "integer"}}},
    "CambioEstado": {"type": "object", "required": ["estado"], "properties": {"estado": {"type": "string", "enum": ESTADOS, "example": "EN_DIAGNOSTICO"}}},
    "AsignarMecanico": {"type": "object", "required": ["id_mecanico"], "properties": {"id_mecanico": {"type": "integer", "example": 2}}},
}

P_ID_U, P_ID_C, P_ID_O = path("id", "integer"), path("id", "integer"), path("id", "integer")
P_MAT = path("matricula", ejemplo="4321FTV")
P_REF = path("referencia", ejemplo="PF-001")

paths = {
    "/auth/login": {"post": op("auth-service", "Iniciar sesión y obtener el JWT", "público", {"200": r("Token", ref("Token"))},
                               "Login", publico=True, err=(400, 401, 429))},
    "/auth/registro": {"post": op("auth-service", "Crear cuenta de cliente (verificada con DNI y matrícula)",
                                  "público. Solo crea usuarios con rol CLIENTE y vinculados a una ficha existente",
                                  {"201": r("Cuenta creada; devuelve el token", ref("Token"))}, "Registro", publico=True,
                                  err=(400, 409, 429, 503))},
    "/auth/me": {"get": op("auth-service", "Usuario del token", "cualquiera autenticado", {"200": r("Usuario", ref("Usuario"))}, err=(401,))},
    "/auth/me/password": {"put": op("auth-service", "Cambiar mi contraseña", "cualquiera autenticado",
                                    {"200": r("Contraseña actualizada")}, "CambioPassword", err=(400, 401, 429))},
    "/usuarios": {
        "get": op("auth-service", "Listar usuarios", "Administrador", {"200": r("Usuarios", lista("Usuario"))},
                  params=[query("rol", desc="Filtrar por rol")], err=(400, 401, 403)),
        "post": op("auth-service", "Crear usuario", "Administrador", {"201": r("Creado", ref("Usuario"))}, "UsuarioNuevo", err=(400, 401, 403, 409))},
    "/usuarios/{id}": {
        "get": op("auth-service", "Consultar usuario", "Administrador", {"200": r("Usuario", ref("Usuario"))}, params=[P_ID_U]),
        "put": op("auth-service", "Modificar usuario", "Administrador", {"200": r("Usuario", ref("Usuario"))}, "UsuarioCambios", [P_ID_U],
                  err=(400, 401, 403, 404, 409)),
        "delete": op("auth-service", "Eliminar usuario", "Administrador", {"204": r("Eliminado")}, params=[P_ID_U], err=(401, 403, 404, 409))},
    "/usuarios/mecanicos": {"get": op("auth-service", "Listar mecánicos", "Administrador, Recepcionista",
                                      {"200": r("Mecánicos", lista("Usuario"))}, err=(401, 403))},
    "/clientes": {
        "get": op("clientes-service", "Listar o buscar clientes", "Recepcionista", {"200": r("Clientes", lista("Cliente"))},
                  params=[query("q", desc="Texto en nombre, DNI o email")], err=(401, 403)),
        "post": op("clientes-service", "Crear cliente", "Recepcionista", {"201": r("Creado", ref("Cliente"))}, "ClienteNuevo", err=(400, 401, 403, 409))},
    "/clientes/{id}": {
        "get": op("clientes-service", "Consultar cliente con sus vehículos", "Recepcionista", {"200": r("Cliente", ref("Cliente"))}, params=[P_ID_C]),
        "put": op("clientes-service", "Modificar cliente", "Recepcionista", {"200": r("Cliente", ref("Cliente"))}, "ClienteNuevo", [P_ID_C],
                  err=(400, 401, 403, 404, 409)),
        "delete": op("clientes-service", "Eliminar cliente (sin vehículos)", "Recepcionista", {"204": r("Eliminado")}, params=[P_ID_C],
                     err=(401, 403, 404, 409))},
    "/clientes/{id}/vehiculos": {
        "get": op("clientes-service", "Vehículos de un cliente", "Recepcionista", {"200": r("Vehículos", lista("Vehiculo"))}, params=[P_ID_C]),
        "post": op("clientes-service", "Registrar vehículo del cliente", "Recepcionista", {"201": r("Creado", ref("Vehiculo"))}, "VehiculoNuevo",
                   [P_ID_C], err=(400, 401, 403, 404, 409))},
    "/clientes/me": {"get": op("clientes-service", "Mi ficha de cliente", "Cliente", {"200": r("Cliente", ref("Cliente"))}, err=(401, 403, 404))},
    "/clientes/me/vehiculos": {"get": op("clientes-service", "Mis vehículos", "Cliente", {"200": r("Vehículos", lista("Vehiculo"))},
                                         err=(401, 403, 404))},
    "/interno/clientes/verificar": {"post": op("clientes-service", "[Interno] Comprobar DNI y matrícula para el registro",
                                               "solo auth-service (token de servicio). No se publica en el gateway",
                                               {"200": r("Ficha encontrada sin cuenta")}, "Verificacion", err=(401, 403, 404, 409))},
    "/interno/clientes/{id}/cuenta": {"put": op("clientes-service", "[Interno] Vincular la cuenta creada a la ficha",
                                                "solo auth-service (token de servicio). No se publica en el gateway",
                                                {"200": r("Vinculada")}, "AsignarCuenta", [P_ID_C], err=(401, 403, 404, 409))},
    "/vehiculos": {"get": op("clientes-service", "Listar vehículos", EMP, {"200": r("Vehículos", lista("Vehiculo"))}, err=(401, 403))},
    "/vehiculos/{matricula}": {
        "get": op("clientes-service", "Consultar vehículo", EMP, {"200": r("Vehículo", ref("Vehiculo"))}, params=[P_MAT]),
        "put": op("clientes-service", "Modificar vehículo o cambiar propietario", "Recepcionista", {"200": r("Vehículo", ref("Vehiculo"))},
                  "VehiculoCambios", [P_MAT]),
        "delete": op("clientes-service", "Eliminar vehículo", "Recepcionista", {"204": r("Eliminado")}, params=[P_MAT])},
    "/ordenes": {
        "get": op("ordenes-service", "Listar órdenes", "Empleados y Cliente (el mecánico solo ve las suyas; el cliente, las de sus vehículos)",
                  {"200": r("Órdenes", lista("Orden"))},
                  params=[query("mecanico", "integer"), query("estado", desc=" | ".join(ESTADOS)), query("matricula")], err=(400, 401, 403)),
        "post": op("ordenes-service", "Abrir orden (comprueba el vehículo en clientes-service y el mecánico en auth-service)", "Recepcionista",
                   {"201": r("Creada en estado RECIBIDA", ref("Orden"))}, "OrdenNueva", err=(400, 401, 403, 404, 503))},
    "/ordenes/{id}": {"get": op("ordenes-service", "Detalle e importe de una orden", "Empleados y cliente propietario",
                                {"200": r("Orden", ref("Orden"))}, params=[P_ID_O], err=(401, 403, 404))},
    "/ordenes/{id}/mecanico": {"patch": op("ordenes-service", "Asignar mecánico (comprueba que existe en auth-service)", "Recepcionista",
                                           {"200": r("Orden", ref("Orden"))}, "AsignarMecanico", [P_ID_O], err=(400, 401, 403, 404, 409, 503))},
    "/ordenes/{id}/lineas": {"post": op("ordenes-service", "Añadir mano de obra y piezas (descuenta stock)", "Mecánico asignado",
                                        {"201": r("Orden actualizada", ref("Orden"))}, "Trabajo", [P_ID_O], err=(400, 401, 403, 404, 409))},
    "/ordenes/{id}/estado": {"patch": op("ordenes-service", "Cambiar estado (flujo RECIBIDA → … → ENTREGADA)", "Mecánico asignado, Recepcionista",
                                         {"200": r("Orden", ref("Orden"))}, "CambioEstado", [P_ID_O], err=(400, 401, 403, 404, 409))},
    "/ordenes/historial/{matricula}": {"get": op("ordenes-service", "Historial de reparaciones de un vehículo", EMP,
                                                 {"200": r("Órdenes", lista("Orden"))}, params=[P_MAT], err=(400, 401, 403))},
    "/piezas": {
        "get": op("ordenes-service", "Catálogo de piezas", EMP, {"200": r("Piezas", lista("Pieza"))}, err=(401, 403)),
        "post": op("ordenes-service", "Crear pieza", "Administrador", {"201": r("Creada", ref("Pieza"))}, "Pieza", err=(400, 401, 403, 409))},
    "/piezas/{referencia}": {
        "get": op("ordenes-service", "Consultar pieza", EMP, {"200": r("Pieza", ref("Pieza"))}, params=[P_REF]),
        "put": op("ordenes-service", "Modificar pieza", "Administrador", {"200": r("Pieza", ref("Pieza"))}, "PiezaCambios", [P_REF]),
        "delete": op("ordenes-service", "Eliminar pieza (si no se ha usado)", "Administrador", {"204": r("Eliminada")}, params=[P_REF],
                     err=(401, 403, 404, 409))},
}

spec = {
    "openapi": "3.0.3",
    "info": {"title": "GestiTaller · API REST", "version": "1.0.0",
             "description": "Gestión de un taller mecánico con tres microservicios: **auth-service** (5001), "
                            "**clientes-service** (5002) y **ordenes-service** (5003).\n\n"
                            "1. Ejecuta `POST /auth/login` con tu email y contraseña.\n"
                            "2. Copia el `access_token` y pulsa **Authorize** (arriba a la derecha).\n"
                            "3. Prueba los demás endpoints con **Try it out**."},
    "servers": [{"url": "/", "description": "Gateway / servidor web (enruta a cada microservicio)"}],
    "tags": [{"name": "auth-service", "description": "Usuarios, roles y login (emite el JWT)"},
             {"name": "clientes-service", "description": "Clientes y vehículos"},
             {"name": "ordenes-service", "description": "Órdenes, líneas, estados y catálogo de piezas"}],
    "security": [{"bearerAuth": []}],
    "components": {"securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}},
                   "schemas": schemas},
    "paths": paths,
}

SALIDA.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Generado {SALIDA} ({len(paths)} rutas)")
