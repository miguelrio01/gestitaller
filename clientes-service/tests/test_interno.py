"""Endpoints internos que usa auth-service para el registro de clientes."""

from tests.conftest import CLIENTE_OK, VEHICULO_OK, token

SERVICIO = token("SERVICIO", 0)


def _preparar(client, rec, **cambios):
    cid = client.post("/clientes", json={**CLIENTE_OK, "id_usuario": None, **cambios}, headers=rec).get_json()["id"]
    client.post(f"/clientes/{cid}/vehiculos", json=VEHICULO_OK, headers=rec)
    return cid


def test_solo_el_rol_servicio(client, rec):
    _preparar(client, rec)
    datos = {"dni": "12345678Z", "matricula": "1234BCD"}
    assert client.post("/interno/clientes/verificar", json=datos, headers=rec).status_code == 403
    assert client.post("/interno/clientes/verificar", json=datos, headers=token("CLIENTE", 5)).status_code == 403
    assert client.post("/interno/clientes/verificar", json=datos).status_code == 401


def test_verificar_y_vincular(client, rec):
    cid = _preparar(client, rec)
    resp = client.post("/interno/clientes/verificar", json={"dni": "12345678z", "matricula": "1234-bcd"}, headers=SERVICIO)
    assert resp.status_code == 200 and resp.get_json() == {"id": cid, "nombre": "Marta Pérez"}
    resp = client.put(f"/interno/clientes/{cid}/cuenta", json={"id_usuario": 30}, headers=SERVICIO)
    assert resp.get_json()["id_usuario"] == 30
    # ya tiene cuenta: no se puede registrar otra vez
    resp = client.post("/interno/clientes/verificar", json={"dni": "12345678Z", "matricula": "1234BCD"}, headers=SERVICIO)
    assert resp.status_code == 409


def test_datos_que_no_coinciden_dan_el_mismo_404(client, rec):
    _preparar(client, rec)
    for datos in ({"dni": "12345678Z", "matricula": "9999ZZZ"},   # matrícula de otro
                  {"dni": "X1234567L", "matricula": "1234BCD"},   # DNI sin ficha
                  {"dni": "basura", "matricula": "1234BCD"}):     # formato inválido
        resp = client.post("/interno/clientes/verificar", json=datos, headers=SERVICIO)
        assert resp.status_code == 404
        assert resp.get_json()["error"] == "No coincide con ningún cliente"
