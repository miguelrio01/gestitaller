"""Pruebas de la API de auth-service (login, JWT y autorización por rol)."""

from datetime import datetime, timedelta, timezone

import jwt

from tests.conftest import ADMIN_EMAIL, SECRETO, login


def test_health(client):
    assert client.get("/health").status_code == 200


def test_login_correcto_devuelve_jwt_con_rol(client):
    resp = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": "Admin1234"})
    assert resp.status_code == 200
    cuerpo = resp.get_json()
    payload = jwt.decode(cuerpo["access_token"], SECRETO, algorithms=["HS256"],
                         issuer="gestitaller-auth")
    assert payload["rol"] == "ADMINISTRADOR"
    assert "exp" in payload
    assert cuerpo["token_type"] == "Bearer"


def test_login_incorrecto(client):
    resp = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": "malamala1"})
    assert resp.status_code == 401


def test_login_sin_cuerpo(client):
    assert client.post("/auth/login", data="x").status_code == 400


def test_bloqueo_por_fuerza_bruta(client):
    for _ in range(5):
        client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": "malamala1"})
    resp = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": "Admin1234"})
    assert resp.status_code == 429


def test_sin_token_401(client):
    assert client.get("/usuarios").status_code == 401


def test_token_manipulado_401(client, admin_headers):
    token = admin_headers["Authorization"].split()[1]
    falso = token[:-3] + ("aaa" if token[-3:] != "aaa" else "bbb")
    assert client.get("/usuarios", headers={"Authorization": f"Bearer {falso}"}).status_code == 401


def test_token_caducado_401(client):
    viejo = jwt.encode(
        {"sub": "1", "rol": "ADMINISTRADOR", "iss": "gestitaller-auth",
         "iat": datetime.now(timezone.utc) - timedelta(hours=2),
         "exp": datetime.now(timezone.utc) - timedelta(hours=1)},
        SECRETO, algorithm="HS256")
    resp = client.get("/usuarios", headers={"Authorization": f"Bearer {viejo}"})
    assert resp.status_code == 401
    assert "caducado" in resp.get_json()["error"]


def test_token_alg_none_rechazado(client):
    sin_firma = jwt.encode({"sub": "1", "rol": "ADMINISTRADOR"}, key=None, algorithm="none")
    assert client.get("/usuarios", headers={"Authorization": f"Bearer {sin_firma}"}).status_code == 401


def test_crud_usuarios_admin(client, admin_headers):
    nuevo = {"nombre": "Laura Mecánica", "email": "laura@taller.es",
             "password": "Laura1234", "rol": "MECANICO", "especialidad": "Electricidad"}
    resp = client.post("/usuarios", json=nuevo, headers=admin_headers)
    assert resp.status_code == 201
    uid = resp.get_json()["id"]

    # email duplicado
    assert client.post("/usuarios", json=nuevo, headers=admin_headers).status_code == 409

    resp = client.put(f"/usuarios/{uid}", json={"especialidad": "Motor"}, headers=admin_headers)
    assert resp.get_json()["especialidad"] == "Motor"

    assert len(client.get("/usuarios?rol=MECANICO", headers=admin_headers).get_json()) == 1
    assert client.delete(f"/usuarios/{uid}", headers=admin_headers).status_code == 204
    assert client.get(f"/usuarios/{uid}", headers=admin_headers).status_code == 404


def test_rol_no_permitido_403(client, admin_headers):
    client.post("/usuarios", json={"nombre": "Rosa Rec", "email": "rosa@taller.es",
                                   "password": "Rosa12345", "rol": "RECEPCIONISTA"},
                headers=admin_headers)
    rec = login(client, "rosa@taller.es", "Rosa12345")
    assert client.get("/usuarios", headers=rec).status_code == 403
    # pero sí puede ver los mecánicos
    assert client.get("/usuarios/mecanicos", headers=rec).status_code == 200


def test_admin_no_se_borra_a_si_mismo(client, admin_headers):
    yo = client.get("/auth/me", headers=admin_headers).get_json()
    assert client.delete(f"/usuarios/{yo['id']}", headers=admin_headers).status_code == 409


def test_datos_invalidos_400(client, admin_headers):
    resp = client.post("/usuarios", json={"nombre": "X Y", "email": "malo", "password": "Abc12345",
                                          "rol": "CLIENTE"}, headers=admin_headers)
    assert resp.status_code == 400
