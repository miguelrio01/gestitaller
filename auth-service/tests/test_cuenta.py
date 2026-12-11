"""Cambio de contraseña y registro de clientes verificado con DNI y matrícula."""

from tests.conftest import ADMIN_EMAIL, ADMIN_PASS, login

REGISTRO = {"email": "marta@correo.es", "password": "Marta12345", "dni": "12345678z", "matricula": "1234 bcd"}


# ---- cambio de contraseña ----------------------------------------------------
def test_cambiar_password(client, admin_headers):
    resp = client.put("/auth/me/password", headers=admin_headers,
                      json={"password_actual": ADMIN_PASS, "password_nueva": "NuevaClave99"})
    assert resp.status_code == 200
    assert client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS}).status_code == 401
    login(client, ADMIN_EMAIL, "NuevaClave99")


def test_cambiar_password_actual_incorrecta(client, admin_headers):
    resp = client.put("/auth/me/password", headers=admin_headers,
                      json={"password_actual": "otra12345", "password_nueva": "NuevaClave99"})
    assert resp.status_code == 400


def test_cambiar_password_politica_y_repetida(client, admin_headers):
    corta = client.put("/auth/me/password", headers=admin_headers,
                       json={"password_actual": ADMIN_PASS, "password_nueva": "abc"})
    igual = client.put("/auth/me/password", headers=admin_headers,
                       json={"password_actual": ADMIN_PASS, "password_nueva": ADMIN_PASS})
    assert corta.status_code == 400 and igual.status_code == 400


def test_cambiar_password_requiere_token(client):
    assert client.put("/auth/me/password", json={}).status_code == 401


def test_cambiar_password_bloqueo_por_intentos(client, admin_headers):
    for _ in range(5):
        client.put("/auth/me/password", headers=admin_headers,
                   json={"password_actual": "otra12345", "password_nueva": "NuevaClave99"})
    resp = client.put("/auth/me/password", headers=admin_headers,
                      json={"password_actual": ADMIN_PASS, "password_nueva": "NuevaClave99"})
    assert resp.status_code == 429


# ---- registro de clientes --------------------------------------------------------
def test_registro_correcto_crea_cliente_vinculado(client, clientes_falso):
    resp = client.post("/auth/registro", json=REGISTRO)
    assert resp.status_code == 201
    cuerpo = resp.get_json()
    assert cuerpo["usuario"]["rol"] == "CLIENTE"
    assert cuerpo["usuario"]["nombre"] == "Marta Pérez"  # se toma de la ficha del taller
    assert clientes_falso.vinculadas == {1: cuerpo["usuario"]["id"]}
    assert "access_token" in cuerpo


def test_registro_datos_que_no_coinciden(client, clientes_falso):
    resp = client.post("/auth/registro", json={**REGISTRO, "matricula": "9999ZZZ"})
    assert resp.status_code == 400
    assert "no coinciden" in resp.get_json()["error"]
    assert clientes_falso.vinculadas == {}


def test_registro_no_se_puede_repetir(client):
    assert client.post("/auth/registro", json=REGISTRO).status_code == 201
    otro_email = client.post("/auth/registro", json={**REGISTRO, "email": "otra@correo.es"})
    mismo_email = client.post("/auth/registro", json=REGISTRO)
    assert otro_email.status_code == 409 and mismo_email.status_code == 409


def test_registro_solo_crea_rol_cliente(client):
    resp = client.post("/auth/registro", json={**REGISTRO, "rol": "ADMINISTRADOR"})
    assert resp.get_json()["usuario"]["rol"] == "CLIENTE"


def test_registro_bloqueo_por_intentos(client):
    for _ in range(5):
        client.post("/auth/registro", json={**REGISTRO, "matricula": "9999ZZZ"})
    assert client.post("/auth/registro", json=REGISTRO).status_code == 429


def test_registro_valida_antes_de_consultar(client, clientes_falso):
    assert client.post("/auth/registro", json={**REGISTRO, "password": "corta"}).status_code == 400
    assert client.post("/auth/registro", json={"email": "x@correo.es"}).status_code == 400


def test_registro_deshace_el_usuario_si_falla_el_vinculo(client, clientes_falso, admin_headers):
    clientes_falso.fallar_vinculo = True
    assert client.post("/auth/registro", json=REGISTRO).status_code == 500
    usuarios = client.get("/usuarios", headers=admin_headers).get_json()
    assert all(u["email"] != "marta@correo.es" for u in usuarios)
