"""Carga un taller de ejemplo con datos realistas para enseñar la aplicación.

Crea usuarios con nombres fijos (contraseña común: Taller123), un catálogo de
piezas, cinco clientes con sus coches y ocho órdenes repartidas por todas las
fases. Todo se hace a través de la API REST, con los mismos permisos que en la
web: el administrador crea usuarios y piezas, recepción los clientes y las
órdenes, y cada mecánico registra su propio trabajo.

Uso (con el sistema en marcha):  python scripts/datos_ejemplo.py
Si los datos ya están cargados, no duplica nada.
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

CLAVE = "Taller123"
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@taller.es")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "CambiaEsto123")

USUARIOS = [
    ("Rosa Vidal", "recepcion@taller.es", "RECEPCIONISTA", None),
    ("Mario Pérez", "mario@taller.es", "MECANICO", "Frenos y suspensión"),
    ("Lucía Gómez", "lucia@taller.es", "MECANICO", "Electricidad"),
    ("Andrés Fernández", "andres@taller.es", "MECANICO", "Motor"),
    ("Carla Souto", "carla@correo.es", "CLIENTE", None),
    ("Javier Otero", "javier@correo.es", "CLIENTE", None),
]

PIEZAS = [
    ("PF-001", "Pastillas de freno delanteras", 35.50, 6),
    ("DISCO-F", "Disco de freno delantero", 54.90, 2),
    ("AMORT-T", "Amortiguador trasero", 89.00, 3),
    ("AC-5W30", "Aceite 5W30 (litro)", 9.90, 20),
    ("FL-ACEITE", "Filtro de aceite", 12.50, 8),
    ("FL-AIRE", "Filtro de aire", 18.00, 5),
    ("BAT-70", "Batería 70 Ah", 112.00, 1),
    ("BUJ-NGK", "Bujía NGK", 8.50, 24),
    ("ESC-55", "Escobilla limpiaparabrisas", 14.00, 0),
]

# (nombre, dni, teléfono, email, cuenta de usuario, [(matrícula, marca, modelo, año, km)])
CLIENTES = [
    ("Carla Souto", "12345678Z", "600123456", "carla@correo.es", "carla@correo.es",
     [("4321FTV", "Seat", "León", 2019, 64000)]),
    ("Javier Otero", "23456789D", "611223344", "javier@correo.es", "javier@correo.es",
     [("5678GHJ", "Volkswagen", "Golf", 2017, 98000), ("2211KLM", "Renault", "Kangoo", 2014, 176000)]),
    ("Marta Rey", "34567890V", "622334455", "marta.rey@correo.es", None,
     [("9012LMN", "Toyota", "Corolla", 2021, 31000)]),
    ("Pablo Castro", "45678901G", "633445566", "pablo.castro@correo.es", None,
     [("3456BCD", "Peugeot", "308", 2016, 121000)]),
    ("Elena Varela", "56789012B", "644556677", "elena.varela@correo.es", None,
     [("7788DFG", "Kia", "Sportage", 2020, 47000)]),
]

# (matrícula, avería, mecánico, fase final, horas [(h, descripción)], piezas [(ref, uds)])
ORDENES = [
    ("4321FTV", "Chirrido al frenar en la rueda delantera izquierda", "mario@taller.es", "ENTREGADA",
     [(1.5, "Sustitución de pastillas delanteras")], [("PF-001", 2)]),
    ("9012LMN", "Cambio de escobillas y filtro de aire", "lucia@taller.es", "ENTREGADA",
     [(0.5, "Sustitución de filtro de aire")], [("FL-AIRE", 1)]),
    ("3456BCD", "No arranca por las mañanas", "lucia@taller.es", "FINALIZADA",
     [(0.8, "Comprobación del sistema de carga")], [("BAT-70", 1)]),
    ("5678GHJ", "Testigo de motor encendido y pérdida de potencia", "andres@taller.es", "EN_REPARACION",
     [(2.5, "Diagnosis electrónica y limpieza de la válvula EGR")], [("BUJ-NGK", 4)]),
    ("4321FTV", "Ruido en la suspensión trasera al pasar badenes", "mario@taller.es", "EN_REPARACION",
     [(1.2, "Desmontaje y revisión de amortiguadores")], [("AMORT-T", 2)]),
    ("9012LMN", "Revisión de los 30.000 km", "lucia@taller.es", "EN_DIAGNOSTICO",
     [(0.5, "Revisión inicial")], []),
    ("7788DFG", "Vibración en el volante al frenar a alta velocidad", "mario@taller.es", "RECIBIDA", [], []),
    ("2211KLM", "Cambio de aceite y filtros", None, "RECIBIDA", [], []),
]

FLUJO = ["EN_DIAGNOSTICO", "EN_REPARACION", "FINALIZADA", "ENTREGADA"]


class Api:
    def __init__(self):
        self.directo = False
        try:
            requests.get("http://localhost:8080/health", timeout=2)
        except requests.RequestException:
            self.directo = True  # sin gateway ni servidor web: puertos de cada servicio

    def url(self, ruta: str) -> str:
        if not self.directo:
            return "http://localhost:8080" + ruta
        if ruta.startswith(("/auth", "/usuarios")):
            return "http://localhost:5001" + ruta
        if ruta.startswith(("/clientes", "/vehiculos")):
            return "http://localhost:5002" + ruta
        return "http://localhost:5003" + ruta

    def llamar(self, metodo, ruta, token=None, **kw):
        cab = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            return requests.request(metodo, self.url(ruta), headers=cab, timeout=10, **kw)
        except requests.ConnectionError:
            print("\n[ERROR] El sistema no está en marcha. Abre antes ARRANCAR.bat (o docker compose up).")
            sys.exit(1)

    def ok(self, resp, que):
        if resp.status_code >= 400:
            print(f"\n[ERROR] {que}: {resp.status_code} {resp.text}")
            sys.exit(1)
        return resp.json() if resp.content else None

    def login(self, email, password):
        r = self.llamar("POST", "/auth/login", json={"email": email, "password": password})
        return self.ok(r, f"login de {email}")["access_token"]


def main():
    api = Api()
    print("Cargando el taller de ejemplo", "(puertos 5001-5003)" if api.directo else "(http://localhost:8080)")

    admin = api.login(ADMIN_EMAIL, ADMIN_PASSWORD)

    # ---- usuarios ----
    ids = {}
    for nombre, email, rol, esp in USUARIOS:
        datos = {"nombre": nombre, "email": email, "password": CLAVE, "rol": rol}
        if esp:
            datos["especialidad"] = esp
        r = api.llamar("POST", "/usuarios", admin, json=datos)
        if r.status_code not in (201, 409):
            api.ok(r, f"crear usuario {email}")
    for u in api.ok(api.llamar("GET", "/usuarios", admin), "listar usuarios"):
        ids[u["email"]] = u["id"]
    print(f"  usuarios      {len(USUARIOS)}")

    # ---- piezas ----
    for ref, nombre, precio, stock in PIEZAS:
        r = api.llamar("POST", "/piezas", admin, json={"referencia": ref, "nombre": nombre, "precio": precio, "stock": stock})
        if r.status_code not in (201, 409):
            api.ok(r, f"crear pieza {ref}")
    print(f"  piezas        {len(PIEZAS)}")

    rec = api.login("recepcion@taller.es", CLAVE)

    # Si ya existe la primera clienta, los datos se cargaron antes: no se duplican órdenes
    existentes = api.ok(api.llamar("GET", "/clientes", rec, params={"q": "12345678Z"}), "buscar clientes")
    if existentes:
        print("\nLos clientes y las órdenes de ejemplo ya estaban cargados; no se ha duplicado nada.")
        resumen()
        return

    # ---- clientes y vehículos ----
    for nombre, dni, tel, email, cuenta, vehiculos in CLIENTES:
        c = api.ok(api.llamar("POST", "/clientes", rec, json={
            "nombre": nombre, "dni": dni, "telefono": tel, "email": email,
            "id_usuario": ids.get(cuenta) if cuenta else None}), f"crear cliente {nombre}")
        for mat, marca, modelo, anio, km in vehiculos:
            api.ok(api.llamar("POST", f"/clientes/{c['id']}/vehiculos", rec, json={
                "matricula": mat, "marca": marca, "modelo": modelo, "anio": anio, "kilometraje": km}), f"registrar {mat}")
    print(f"  clientes      {len(CLIENTES)} con {sum(len(c[5]) for c in CLIENTES)} vehículos")

    # ---- órdenes en distintas fases ----
    tokens = {}
    for mat, averia, mecanico, destino, horas, piezas in ORDENES:
        orden = api.ok(api.llamar("POST", "/ordenes", rec, json={
            "matricula": mat, "averia": averia, "id_mecanico": ids.get(mecanico) if mecanico else None}), f"abrir orden {mat}")
        if destino == "RECIBIDA":
            continue
        mec = tokens.setdefault(mecanico, api.login(mecanico, CLAVE))
        trabajo = {"mano_obra": [{"descripcion": d, "horas": h} for h, d in horas],
                   "piezas": [{"referencia": r, "cantidad": n} for r, n in piezas]}
        for fase in FLUJO:
            quien = rec if fase == "ENTREGADA" else mec  # la entrega la registra recepción
            if fase == "FINALIZADA":  # el trabajo se registra antes de finalizar
                api.ok(api.llamar("POST", f"/ordenes/{orden['id']}/lineas", mec, json=trabajo), f"trabajo en {mat}")
            api.ok(api.llamar("PATCH", f"/ordenes/{orden['id']}/estado", quien, json={"estado": fase}), f"{mat} a {fase}")
            if fase == destino:
                if destino in ("EN_DIAGNOSTICO", "EN_REPARACION") and (trabajo["mano_obra"] or trabajo["piezas"]):
                    api.ok(api.llamar("POST", f"/ordenes/{orden['id']}/lineas", mec, json=trabajo), f"trabajo en {mat}")
                break
    print(f"  órdenes       {len(ORDENES)} (recibidas, en diagnóstico, en reparación, finalizadas y entregadas)")
    resumen()


def resumen():
    print(f"""
Listo. Entra en http://localhost:8080 con cualquiera de estas cuentas (contraseña {CLAVE}):
  Recepción      recepcion@taller.es
  Mecánicos      mario@taller.es   lucia@taller.es   andres@taller.es
  Clientes       carla@correo.es   javier@correo.es
  Administrador  {ADMIN_EMAIL}  (con la contraseña del .env)""")


if __name__ == "__main__":
    main()
