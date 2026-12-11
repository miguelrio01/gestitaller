from datetime import datetime, timedelta, timezone

import jwt
import pytest

from errores import NoEncontrado
from main import create_app

SECRETO = "clave-de-pruebas-suficientemente-larga-1234567890"


def token(rol: str, id_usuario: int = 1) -> dict:
    ahora = datetime.now(timezone.utc)
    t = jwt.encode({"sub": str(id_usuario), "rol": rol, "nombre": "Test", "email": "t@t.es",
                    "iat": ahora, "exp": ahora + timedelta(minutes=5), "iss": "gestitaller-auth"},
                   SECRETO, algorithm="HS256")
    return {"Authorization": f"Bearer {t}"}


class ClientesFalso:
    """Doble de pruebas de clientes-service (sin red)."""

    def __init__(self):
        self.vehiculos = {"1234BCD": {"matricula": "1234BCD", "id_cliente": 1}}
        self.propietario_por_usuario = {50: ["1234BCD"]}  # usuario CLIENTE 50 -> sus matrículas

    def obtener_vehiculo(self, matricula, token):
        if matricula not in self.vehiculos:
            raise NoEncontrado("Vehículo no encontrado")
        return self.vehiculos[matricula]

    def matriculas_del_cliente(self, token):
        sub = int(jwt.decode(token, SECRETO, algorithms=["HS256"], issuer="gestitaller-auth")["sub"])
        return self.propietario_por_usuario.get(sub, [])


class AuthFalso:
    """Doble de auth-service: existen los mecánicos 7 y 8."""

    mecanicos = {7, 8}

    def existe_mecanico(self, id_mecanico, token):
        return id_mecanico in self.mecanicos


@pytest.fixture
def client(tmp_path):
    app = create_app({"JWT_SECRET": SECRETO, "DB_PATH": str(tmp_path / "o.db"), "TESTING": True,
                      "TARIFA_HORA": 40.0}, clientes=ClientesFalso(), auth=AuthFalso())
    return app.test_client()


REC = token("RECEPCIONISTA", 2)
MEC = token("MECANICO", 7)
OTRO_MEC = token("MECANICO", 8)
ADMIN = token("ADMINISTRADOR", 1)
CLIENTE = token("CLIENTE", 50)
OTRO_CLIENTE = token("CLIENTE", 51)
