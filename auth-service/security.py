"""Autenticación y autorización con JWT (HS256).

auth-service es el único servicio que *emite* tokens (``crear_token``).
Todos los servicios *validan* tokens con la misma clave secreta, que se lee de
la variable de entorno ``JWT_SECRET`` (RNF-04, RNF-05, RNF-06).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from errores import NoAutenticado, SinPermiso

ALGORITMO = "HS256"


@dataclass(frozen=True)
class Identidad:
    """Datos del usuario autenticado extraídos del token."""

    id: int
    rol: str
    nombre: str
    email: str


def crear_token(claims: dict, secreto: str, minutos: int) -> str:
    """Firma un JWT con los ``claims`` del usuario y una caducidad."""
    ahora = datetime.now(timezone.utc)
    payload = {
        **claims,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=minutos),
        "iss": "gestitaller-auth",
    }
    return jwt.encode(payload, secreto, algorithm=ALGORITMO)


def decodificar_token(token: str, secreto: str) -> dict:
    """Verifica firma, caducidad y emisor. Lanza ``NoAutenticado`` si falla.

    Se fija explícitamente la lista de algoritmos aceptados para impedir
    ataques de tipo ``alg: none`` o de confusión de algoritmo.
    """
    try:
        return jwt.decode(
            token,
            secreto,
            algorithms=[ALGORITMO],
            issuer="gestitaller-auth",
            options={"require": ["exp", "iat", "sub", "rol"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise NoAutenticado("El token ha caducado") from exc
    except jwt.InvalidTokenError as exc:
        raise NoAutenticado("Token no válido") from exc


def _extraer_token() -> str:
    cabecera = request.headers.get("Authorization", "")
    tipo, _, token = cabecera.partition(" ")
    if tipo.lower() != "bearer" or not token.strip():
        raise NoAutenticado("Falta la cabecera Authorization: Bearer <token>")
    return token.strip()


def requiere_rol(*roles: str):
    """Decorador para endpoints protegidos.

    - Sin token o con token inválido/caducado -> 401.
    - Con token válido pero rol no incluido en ``roles`` -> 403.
    - Si no se indica ningún rol, basta con estar autenticado.
    Deja la identidad en ``g.usuario`` y el token en ``g.token``.
    """

    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            token = _extraer_token()
            payload = decodificar_token(token, current_app.config["JWT_SECRET"])
            identidad = Identidad(
                id=int(payload["sub"]),
                rol=payload["rol"],
                nombre=payload.get("nombre", ""),
                email=payload.get("email", ""),
            )
            if roles and identidad.rol not in roles:
                raise SinPermiso(
                    "Tu rol no tiene permiso para esta operación",
                    {"rol": identidad.rol, "roles_permitidos": list(roles)},
                )
            g.usuario = identidad
            g.token = token
            return vista(*args, **kwargs)

        return envoltura

    return decorador
