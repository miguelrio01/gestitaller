"""Cliente HTTP para hablar con clientes-service.

ordenes-service no lee la base de datos de clientes: pide los vehículos por
HTTP/JSON reenviando el token del usuario (RNF-02). Así clientes-service
vuelve a comprobar el JWT y el rol por su cuenta.
"""

import requests

from errores import NoAutenticado, NoEncontrado, ServicioNoDisponible, SinPermiso


class ClientesClient:
    def __init__(self, url_base: str, timeout: float = 3.0):
        self._url = url_base.rstrip("/")
        self._timeout = timeout

    def _get(self, ruta: str, token: str) -> requests.Response:
        try:
            resp = requests.get(f"{self._url}{ruta}", timeout=self._timeout,
                                headers={"Authorization": f"Bearer {token}"})
        except requests.RequestException as exc:
            raise ServicioNoDisponible("clientes-service no está disponible") from exc
        if resp.status_code == 401:
            raise NoAutenticado("clientes-service rechazó el token")
        if resp.status_code == 403:
            raise SinPermiso("clientes-service denegó el acceso")
        if resp.status_code >= 500:
            raise ServicioNoDisponible("clientes-service devolvió un error")
        return resp

    def obtener_vehiculo(self, matricula: str, token: str) -> dict:
        resp = self._get(f"/vehiculos/{matricula}", token)
        if resp.status_code == 404:
            raise NoEncontrado("Vehículo no encontrado", {"matricula": matricula})
        return resp.json()

    def matriculas_del_cliente(self, token: str) -> list[str]:
        """Matrículas de los vehículos del usuario CLIENTE dueño del token."""
        resp = self._get("/clientes/me/vehiculos", token)
        if resp.status_code == 404:  # el usuario aún no tiene ficha de cliente
            return []
        return [v["matricula"] for v in resp.json()]
