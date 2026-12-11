"""Pruebas de la API de ordenes-service (flujos de los diagramas de secuencia)."""

from tests.conftest import ADMIN, CLIENTE, MEC, OTRO_CLIENTE, OTRO_MEC, REC


def _crear_piezas(client):
    client.post("/piezas", json={"referencia": "PF-001", "nombre": "Pastillas de freno",
                                 "precio": 35.5, "stock": 4}, headers=ADMIN)
    client.post("/piezas", json={"referencia": "AC-5W30", "nombre": "Aceite 5W30 (litro)",
                                 "precio": 9.9, "stock": 10}, headers=ADMIN)


def _abrir(client, **extra):
    resp = client.post("/ordenes", json={"matricula": "1234 bcd", "averia": "Ruido al frenar",
                                         "id_mecanico": 7, **extra}, headers=REC)
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()["id"]


# ---- Secuencia 2: abrir orden ----------------------------------------------------
def test_abrir_orden_recibida(client):
    resp = client.post("/ordenes", json={"matricula": "1234BCD", "averia": "No arranca"}, headers=REC)
    assert resp.status_code == 201
    assert resp.get_json()["estado"] == "RECIBIDA"


def test_abrir_orden_vehiculo_inexistente_404(client):
    resp = client.post("/ordenes", json={"matricula": "9999ZZZ", "averia": "No arranca"}, headers=REC)
    assert resp.status_code == 404


def test_abrir_orden_roles(client):
    assert client.post("/ordenes", json={}).status_code == 401
    assert client.post("/ordenes", json={"matricula": "1234BCD", "averia": "x"}, headers=MEC).status_code == 403


def test_abrir_orden_datos_invalidos(client):
    assert client.post("/ordenes", json={"matricula": "ABC", "averia": "Ruido"}, headers=REC).status_code == 400
    assert client.post("/ordenes", json={"matricula": "1234BCD"}, headers=REC).status_code == 400


# ---- Secuencia 3: registrar trabajo y finalizar ------------------------------------------
def test_flujo_completo_mecanico(client):
    _crear_piezas(client)
    oid = _abrir(client)

    # RF-07: el mecánico ve sus órdenes
    mias = client.get("/ordenes", headers=MEC).get_json()
    assert [o["id"] for o in mias] == [oid]
    assert client.get("/ordenes", headers=OTRO_MEC).get_json() == []
    assert client.get("/ordenes?mecanico=7", headers=OTRO_MEC).status_code == 403

    for estado in ("EN_DIAGNOSTICO", "EN_REPARACION"):
        assert client.patch(f"/ordenes/{oid}/estado", json={"estado": estado}, headers=MEC).status_code == 200

    # RF-08 + RF-11: mano de obra y piezas (2 líneas del mismo PF-001 se agrupan)
    resp = client.post(f"/ordenes/{oid}/lineas", headers=MEC, json={
        "mano_obra": [{"descripcion": "Cambio de pastillas", "horas": 1.5}],
        "piezas": [{"referencia": "PF-001", "cantidad": 2}, {"referencia": "ac-5w30", "cantidad": 4}],
    })
    assert resp.status_code == 201, resp.get_json()
    orden = resp.get_json()
    # 1.5h * 40 (tarifa por defecto) = 60 ; 2 * 35.5 = 71 ; 4 * 9.9 = 39.6
    assert orden["importe"] == {"subtotal": 170.6, "iva": 35.83, "total": 206.43}
    assert client.get("/piezas/PF-001", headers=ADMIN).get_json()["stock"] == 2

    # El mecánico no puede entregar; recepción sí, tras finalizar
    resp = client.patch(f"/ordenes/{oid}/estado", json={"estado": "FINALIZADA"}, headers=MEC)
    assert resp.status_code == 200 and resp.get_json()["importe"]["total"] == 206.43
    assert client.patch(f"/ordenes/{oid}/estado", json={"estado": "ENTREGADA"}, headers=MEC).status_code == 403
    resp = client.patch(f"/ordenes/{oid}/estado", json={"estado": "ENTREGADA"}, headers=REC)
    assert resp.status_code == 200 and resp.get_json()["fecha_salida"]

    # Orden cerrada: no admite más trabajo
    assert client.post(f"/ordenes/{oid}/lineas", headers=MEC,
                       json={"mano_obra": [{"horas": 1}]}).status_code == 409


def test_stock_insuficiente_no_modifica_nada(client):
    _crear_piezas(client)
    oid = _abrir(client)
    resp = client.post(f"/ordenes/{oid}/lineas", headers=MEC, json={
        "mano_obra": [{"horas": 1}],
        "piezas": [{"referencia": "AC-5W30", "cantidad": 2}, {"referencia": "PF-001", "cantidad": 5}],
    })
    assert resp.status_code == 409
    assert resp.get_json()["detalles"]["disponible"] == 4
    detalle = client.get(f"/ordenes/{oid}", headers=REC).get_json()
    assert detalle["lineas"] == []
    assert client.get("/piezas/AC-5W30", headers=ADMIN).get_json()["stock"] == 10


def test_solo_mecanico_asignado_registra_trabajo(client):
    oid = _abrir(client)
    resp = client.post(f"/ordenes/{oid}/lineas", headers=OTRO_MEC, json={"mano_obra": [{"horas": 1}]})
    assert resp.status_code == 403
    assert client.patch(f"/ordenes/{oid}/estado", json={"estado": "EN_DIAGNOSTICO"},
                        headers=OTRO_MEC).status_code == 403


def test_transicion_invalida_409(client):
    oid = _abrir(client)
    resp = client.patch(f"/ordenes/{oid}/estado", json={"estado": "FINALIZADA"}, headers=MEC)
    assert resp.status_code == 409
    assert resp.get_json()["detalles"]["permitidos"] == ["EN_DIAGNOSTICO"]


def test_asignar_mecanico_rf06(client):
    oid = _abrir(client, id_mecanico=None)
    assert client.patch(f"/ordenes/{oid}/estado", json={"estado": "EN_DIAGNOSTICO"},
                        headers=REC).status_code == 409  # sin mecánico
    resp = client.patch(f"/ordenes/{oid}/mecanico", json={"id_mecanico": 8}, headers=REC)
    assert resp.status_code == 200 and resp.get_json()["id_mecanico"] == 8


# ---- RF-13 y RF-14 ---------------------------------------------------------------------
def test_cliente_solo_ve_sus_ordenes(client):
    oid = _abrir(client)
    assert client.get(f"/ordenes/{oid}", headers=CLIENTE).status_code == 200
    assert [o["id"] for o in client.get("/ordenes", headers=CLIENTE).get_json()] == [oid]
    assert client.get(f"/ordenes/{oid}", headers=OTRO_CLIENTE).status_code == 404
    assert client.get("/ordenes", headers=OTRO_CLIENTE).get_json() == []
    assert client.get("/ordenes?matricula=9999ZZZ", headers=CLIENTE).get_json() == []


def test_historial_por_matricula(client):
    _abrir(client)
    _abrir(client)
    assert len(client.get("/ordenes/historial/1234-BCD", headers=MEC).get_json()) == 2
    assert client.get("/ordenes/historial/1234BCD", headers=CLIENTE).status_code == 403


# ---- RF-12 catálogo de piezas --------------------------------------------------------------
def test_crud_piezas_solo_admin(client):
    _crear_piezas(client)
    nueva = {"referencia": "FL-AIRE", "nombre": "Filtro de aire", "precio": 18, "stock": 3}
    assert client.post("/piezas", json=nueva, headers=MEC).status_code == 403
    assert client.post("/piezas", json=nueva, headers=ADMIN).status_code == 201
    assert client.post("/piezas", json=nueva, headers=ADMIN).status_code == 409
    resp = client.put("/piezas/FL-AIRE", json={"precio": 19.5, "stock": 6}, headers=ADMIN)
    assert resp.get_json()["precio"] == 19.5
    assert client.put("/piezas/FL-AIRE", json={"stock": -1}, headers=ADMIN).status_code == 400
    assert len(client.get("/piezas", headers=MEC).get_json()) == 3
    assert client.delete("/piezas/FL-AIRE", headers=ADMIN).status_code == 204
    assert client.get("/piezas/FL-AIRE", headers=ADMIN).status_code == 404


def test_pieza_usada_no_se_borra(client):
    _crear_piezas(client)
    oid = _abrir(client)
    client.post(f"/ordenes/{oid}/lineas", headers=MEC, json={"piezas": [{"referencia": "PF-001", "cantidad": 1}]})
    assert client.delete("/piezas/PF-001", headers=ADMIN).status_code == 409


# ---- El mecánico asignado tiene que existir en auth-service ---------------------------
def test_mecanico_inexistente_404(client):
    resp = client.post("/ordenes", json={"matricula": "1234BCD", "averia": "Ruido", "id_mecanico": 99}, headers=REC)
    assert resp.status_code == 404 and "mecánico" in resp.get_json()["error"]
    oid = _abrir(client, id_mecanico=None)
    assert client.patch(f"/ordenes/{oid}/mecanico", json={"id_mecanico": 99}, headers=REC).status_code == 404
    assert client.patch(f"/ordenes/{oid}/mecanico", json={"id_mecanico": "siete"}, headers=REC).status_code == 400
    assert client.get(f"/ordenes/{oid}", headers=REC).get_json()["id_mecanico"] is None
