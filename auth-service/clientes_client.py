"""Cliente HTTP para hablar con clientes-service durante el registro de clientes.

auth-service no lee la base de datos de clientes: le pregunta a
clientes-service por HTTP. Para ello firma un token de servicio de un minuto
con el rol interno SERVICIO, que ningún usuario puede obtener al iniciar sesión.
"""

import requests

from errores import Conflicto, NoEncontrado, ServicioNoDisponible
from security import crear_token


class ClientesClient:
    def __init__(self, url_base: str, secreto: str, timeout: float = 3.0):
        self._url = url_base.rstrip("/")
        self._secreto = secreto
        self._timeout = timeout

    def _cabeceras(self) -> dict:
        token = crear_token({"sub": "0", "rol": "SERVICIO", "nombre": "auth-service", "email": ""},
                            self._secreto, minutos=1)
        return {"Authorization": f"Bearer {token}"}

    def _llamar(self, metodo: str, ruta: str, datos: dict) -> requests.Response:
        try:
            resp = requests.request(metodo, f"{self._url}{ruta}", json=datos,
                                    headers=self._cabeceras(), timeout=self._timeout)
        except requests.RequestException as exc:
            raise ServicioNoDisponible("clientes-service no está disponible") from exc
        if resp.status_code == 404:
            raise NoEncontrado("No coincide con ningún cliente")
        if resp.status_code == 409:
            raise Conflicto(resp.json().get("error", "Conflicto"))
        if resp.status_code >= 400:
            raise ServicioNoDisponible("clientes-service devolvió un error inesperado")
        return resp

    def verificar_cliente(self, dni: str, matricula: str) -> dict:
        """Devuelve la ficha si el DNI y la matrícula coinciden y no tiene cuenta aún."""
        return self._llamar("POST", "/interno/clientes/verificar", {"dni": dni, "matricula": matricula}).json()

    def vincular_cuenta(self, id_cliente: int, id_usuario: int) -> None:
        self._llamar("PUT", f"/interno/clientes/{id_cliente}/cuenta", {"id_usuario": id_usuario})
