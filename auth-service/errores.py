"""Excepciones de la aplicación.

Cada excepción lleva asociado el código HTTP con el que se responde, de modo
que la capa de rutas solo tiene que capturar ``ErrorAPI`` y convertirla en JSON.
"""


class ErrorAPI(Exception):
    """Error base de la API. Las subclases fijan el código HTTP."""

    status = 400

    def __init__(self, mensaje: str, detalles: dict | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.detalles = detalles or {}

    def to_dict(self) -> dict:
        cuerpo = {"error": self.mensaje}
        if self.detalles:
            cuerpo["detalles"] = self.detalles
        return cuerpo


class DatosInvalidos(ErrorAPI, ValueError):
    status = 400


class NoAutenticado(ErrorAPI):
    status = 401


class SinPermiso(ErrorAPI):
    status = 403


class NoEncontrado(ErrorAPI):
    status = 404


class Conflicto(ErrorAPI):
    status = 409


class DemasiadosIntentos(ErrorAPI):
    status = 429


class ServicioNoDisponible(ErrorAPI):
    """Otro microservicio del que dependemos no responde."""

    status = 503
