import pytest

from errores import Conflicto, NoEncontrado
from main import create_app

SECRETO = "clave-de-pruebas-suficientemente-larga-1234567890"
ADMIN_EMAIL = "admin@taller.es"
ADMIN_PASS = "Admin1234"


class ClientesFalso:
    """Doble de clientes-service: una ficha con DNI 12345678Z y coche 1234BCD."""

    def __init__(self):
        self.fichas = {("12345678Z", "1234BCD"): {"id": 1, "nombre": "Marta Pérez"}}
        self.vinculadas = {}
        self.fallar_vinculo = False

    def verificar_cliente(self, dni, matricula):
        clave = (dni.replace(" ", "").upper(), matricula.replace(" ", "").upper())
        if clave not in self.fichas:
            raise NoEncontrado("No coincide")
        ficha = self.fichas[clave]
        if ficha["id"] in self.vinculadas:
            raise Conflicto("Ya tiene cuenta")
        return ficha

    def vincular_cuenta(self, id_cliente, id_usuario):
        if self.fallar_vinculo:
            raise RuntimeError("fallo simulado")
        self.vinculadas[id_cliente] = id_usuario


@pytest.fixture
def clientes_falso():
    return ClientesFalso()


@pytest.fixture
def app(tmp_path, clientes_falso):
    return create_app({
        "JWT_SECRET": SECRETO,
        "DB_PATH": str(tmp_path / "auth.db"),
        "ADMIN_EMAIL": ADMIN_EMAIL,
        "ADMIN_PASSWORD": ADMIN_PASS,
        "TESTING": True,
    }, clientes=clientes_falso)


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password):
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.get_json()
    return {"Authorization": f"Bearer {resp.get_json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return login(client, ADMIN_EMAIL, ADMIN_PASS)
