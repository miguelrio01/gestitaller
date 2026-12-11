from tests.conftest import CLIENTE_OK, VEHICULO_OK, token


def _crear_cliente(client, rec, **cambios):
    datos = {**CLIENTE_OK, **cambios}
    resp = client.post("/clientes", json=datos, headers=rec)
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()["id"]


def test_sin_token_401_y_rol_incorrecto_403(client):
    assert client.get("/clientes").status_code == 401
    assert client.get("/clientes", headers=token("MECANICO")).status_code == 403
    assert client.get("/clientes", headers=token("CLIENTE")).status_code == 403


def test_crud_cliente(client, rec):
    cid = _crear_cliente(client, rec)
    assert client.get(f"/clientes/{cid}", headers=rec).get_json()["dni"] == "12345678Z"
    resp = client.put(f"/clientes/{cid}", json={"telefono": "+34 611 222 333"}, headers=rec)
    assert resp.status_code == 200 and resp.get_json()["telefono"] == "+34611222333"
    assert len(client.get("/clientes?q=Marta", headers=rec).get_json()) == 1
    assert client.delete(f"/clientes/{cid}", headers=rec).status_code == 204
    assert client.get(f"/clientes/{cid}", headers=rec).status_code == 404


def test_dni_duplicado_409(client, rec):
    _crear_cliente(client, rec)
    resp = client.post("/clientes", json={**CLIENTE_OK, "id_usuario": None}, headers=rec)
    assert resp.status_code == 409


def test_datos_invalidos_400(client, rec):
    assert client.post("/clientes", json={**CLIENTE_OK, "dni": "11111111A"}, headers=rec).status_code == 400
    assert client.post("/clientes", json={"nombre": "Solo nombre"}, headers=rec).status_code == 400


def test_registrar_vehiculo_matricula_unica(client, rec):
    cid = _crear_cliente(client, rec)
    resp = client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec)
    assert resp.status_code == 201
    assert resp.get_json()["matricula"] == "1234BCD"
    assert client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec).status_code == 409
    assert client.post("/clientes/999/vehiculos", json={**VEHICULO_OK, "matricula": "9999FFF"},
                       headers=rec).status_code == 404


def test_consultar_vehiculo_empleados(client, rec):
    cid = _crear_cliente(client, rec)
    client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec)
    assert client.get("/vehiculos/1234bcd", headers=token("MECANICO")).status_code == 200
    assert client.get("/vehiculos/0000BBB", headers=rec).status_code == 404
    assert client.get("/vehiculos/1234BCD", headers=token("CLIENTE")).status_code == 403


def test_cliente_borrado_con_vehiculos_409(client, rec):
    cid = _crear_cliente(client, rec)
    client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec)
    assert client.delete(f"/clientes/{cid}", headers=rec).status_code == 409


def test_cambio_de_propietario_y_km(client, rec):
    c1 = _crear_cliente(client, rec)
    c2 = _crear_cliente(client, rec, dni="X1234567L", id_usuario=11, email="otro@correo.es")
    client.post(f"/clientes/{c1}/vehiculos", json=VEHICULO_OK, headers=rec)
    resp = client.put("/vehiculos/1234BCD", json={"id_cliente": c2, "kilometraje": 90000}, headers=rec)
    assert resp.status_code == 200 and resp.get_json()["id_cliente"] == c2
    assert client.put("/vehiculos/1234BCD", json={"kilometraje": 10}, headers=rec).status_code == 400


def test_cliente_ve_solo_sus_vehiculos(client, rec):
    cid = _crear_cliente(client, rec)  # vinculado al usuario 10
    client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec)
    mios = client.get("/clientes/me/vehiculos", headers=token("CLIENTE", 10))
    assert [v["matricula"] for v in mios.get_json()] == ["1234BCD"]
    assert client.get("/clientes/me/vehiculos", headers=token("CLIENTE", 99)).status_code == 404
