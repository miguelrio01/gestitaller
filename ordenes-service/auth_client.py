"""Cliente HTTP para consultar a auth-service.

ordenes-service no tiene los usuarios: para comprobar que un mecánico existe
antes de asignarlo, se lo pregunta a auth-service reenviando el token de
recepción (que tiene permiso para ver la lista de mecánicos).
"""

import requests

from errores import NoAutenticado, ServicioNoDisponible, SinPermiso


class AuthClient:
    def __init__(self, url_base: str, timeout: float = 3.0):
        self._url = url_base.rstrip("/")
        self._timeout = timeout

    def existe_mecanico(self, id_mecanico: int, token: str) -> bool:
        try:
            resp = requests.get(f"{self._url}/usuarios/mecanicos", timeout=self._timeout,
                                headers={"Authorization": f"Bearer {token}"})
        except requests.RequestException as exc:
            raise ServicioNoDisponible("auth-service no está disponible") from exc
        if resp.status_code == 401:
            raise NoAutenticado("auth-service rechazó el token")
        if resp.status_code == 403:
            raise SinPermiso("auth-service denegó el acceso a la lista de mecánicos")
        if resp.status_code >= 400:
            raise ServicioNoDisponible("auth-service devolvió un error")
        return any(m.get("id") == id_mecanico for m in resp.json())
