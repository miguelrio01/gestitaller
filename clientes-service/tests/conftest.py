from datetime import datetime, timedelta, timezone

import jwt
import pytest

from main import create_app

SECRETO = "clave-de-pruebas-suficientemente-larga-1234567890"


def token(rol: str, id_usuario: int = 1) -> dict:
    """Genera un token igual que lo haría auth-service."""
    ahora = datetime.now(timezone.utc)
    t = jwt.encode({"sub": str(id_usuario), "rol": rol, "nombre": "Test", "email": "t@t.es",
                    "iat": ahora, "exp": ahora + timedelta(minutes=5), "iss": "gestitaller-auth"},
                   SECRETO, algorithm="HS256")
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture
def client(tmp_path):
    app = create_app({"JWT_SECRET": SECRETO, "DB_PATH": str(tmp_path / "c.db"), "TESTING": True})
    return app.test_client()


@pytest.fixture
def rec():
    return token("RECEPCIONISTA", 2)


CLIENTE_OK = {"nombre": "Marta Pérez", "dni": "12345678Z", "telefono": "600123456",
              "email": "marta@correo.es", "id_usuario": 10}
VEHICULO_OK = {"matricula": "1234 BCD", "marca": "Seat", "modelo": "Ibiza", "anio": 2018,
               "kilometraje": 85000}
