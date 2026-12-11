"""Demostración de extremo a extremo del flujo completo del taller.

Recorre los tres casos de uso principales contra el sistema en marcha:
  1. Registrar vehículo de un cliente   (diagrama de secuencia 9.1)
  2. Abrir orden de reparación          (diagrama de secuencia 9.2)
  3. Registrar trabajo y finalizar      (diagrama de secuencia 9.3)
y termina con la entrega y la consulta del cliente.

Uso:
  python scripts/demo_flujo.py                       # gateway (8080) o, si no está, puertos directos
  python scripts/demo_flujo.py --directo             # contra los puertos 5001/5002/5003
  python scripts/demo_flujo.py --admin-pass MiClave  # si cambiaste ADMIN_PASSWORD
"""

import argparse
import os
import random
import string
import sys

import requests
from dotenv import load_dotenv

# Lee ADMIN_EMAIL y ADMIN_PASSWORD del .env de la raíz del proyecto
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"
CONSONANTES = "BCDFGHJKLMNPRSTVWXYZ"


class Api:
    def __init__(self, directo: bool, base: str):
        self.directo = directo
        self.base = base.rstrip("/")

    def url(self, ruta: str) -> str:
        if not self.directo:
            return self.base + ruta
        if ruta.startswith(("/auth", "/usuarios")):
            return "http://localhost:5001" + ruta
        if ruta.startswith(("/clientes", "/vehiculos")):
            return "http://localhost:5002" + ruta
        return "http://localhost:5003" + ruta

    def llamar(self, metodo: str, ruta: str, token: str | None = None, esperado: int = 200, **kw):
        cabeceras = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            resp = requests.request(metodo, self.url(ruta), headers=cabeceras, timeout=5, **kw)
        except requests.ConnectionError:
            print(f"\n[ERROR] No hay ningún servicio escuchando en {self.url(ruta)}.")
            print("        Arranca antes el sistema (ARRANCAR.bat o docker compose up).")
            sys.exit(1)
        marca = "OK " if resp.status_code == esperado else "!! "
        print(f"  {marca}{metodo:6} {ruta:38} -> {resp.status_code}")
        if resp.status_code != esperado:
            print("     respuesta:", resp.text)
            sys.exit(1)
        return resp.json() if resp.content else None

    def login(self, email: str, password: str) -> str:
        return self.llamar("POST", "/auth/login", json={"email": email, "password": password})["access_token"]


def dni_aleatorio() -> str:
    n = random.randint(10_000_000, 99_999_999)
    return f"{n}{LETRAS_DNI[n % 23]}"


def matricula_aleatoria() -> str:
    return f"{random.randint(0, 9999):04d}" + "".join(random.choices(CONSONANTES, k=3))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directo", action="store_true")
    parser.add_argument("--base", default="http://localhost:8080")
    parser.add_argument("--admin-email", default=os.getenv("ADMIN_EMAIL", "admin@taller.es"))
    parser.add_argument("--admin-pass", default=os.getenv("ADMIN_PASSWORD", "CambiaEsto123"))
    args = parser.parse_args()
    if not args.directo:
        try:
            requests.get(args.base + "/health", timeout=2)
        except requests.RequestException:
            print("Gateway no disponible en", args.base, "-> uso los puertos 5001/5002/5003")
            args.directo = True
    api = Api(args.directo, args.base)
    sufijo = "".join(random.choices(string.ascii_lowercase, k=5))

    print("\n== Administrador: usuarios y catálogo de piezas ==")
    admin = api.login(args.admin_email, args.admin_pass)
    pwd = "Demo12345"
    api.llamar("POST", "/usuarios", admin, 201, json={
        "nombre": "Rosa Recepción", "email": f"rosa.{sufijo}@taller.es", "password": pwd, "rol": "RECEPCIONISTA"})
    mecanico = api.llamar("POST", "/usuarios", admin, 201, json={
        "nombre": "Mario Mecánico", "email": f"mario.{sufijo}@taller.es", "password": pwd,
        "rol": "MECANICO", "especialidad": "Frenos"})
    usuario_cliente = api.llamar("POST", "/usuarios", admin, 201, json={
        "nombre": "Carla Cliente", "email": f"carla.{sufijo}@correo.es", "password": pwd, "rol": "CLIENTE"})
    ref = f"PF-{sufijo.upper()}"
    api.llamar("POST", "/piezas", admin, 201, json={
        "referencia": ref, "nombre": "Pastillas de freno", "precio": 35.5, "stock": 4})

    print("\n== 9.1 Recepción registra cliente y vehículo ==")
    rec = api.login(f"rosa.{sufijo}@taller.es", pwd)
    api.llamar("GET", "/clientes", None, 401)                       # sin token
    api.llamar("GET", "/usuarios", rec, 403)                        # rol no permitido
    cliente = api.llamar("POST", "/clientes", rec, 201, json={
        "nombre": "Carla Cliente", "dni": dni_aleatorio(), "telefono": "600123456",
        "email": f"carla.{sufijo}@correo.es", "id_usuario": usuario_cliente["id"]})
    matricula = matricula_aleatoria()
    api.llamar("POST", f"/clientes/{cliente['id']}/vehiculos", rec, 201, json={
        "matricula": matricula, "marca": "Seat", "modelo": "León", "anio": 2019, "kilometraje": 64000})

    print("\n== 9.2 Recepción abre la orden y asigna mecánico ==")
    api.llamar("POST", "/ordenes", rec, 404, json={"matricula": "0000BBB", "averia": "Ruido"})
    orden = api.llamar("POST", "/ordenes", rec, 201, json={
        "matricula": matricula, "averia": "Chirrido al frenar", "id_mecanico": mecanico["id"]})
    oid = orden["id"]
    print(f"     orden {oid} en estado {orden['estado']}")

    print("\n== 9.3 Mecánico registra trabajo y finaliza ==")
    mec = api.login(f"mario.{sufijo}@taller.es", pwd)
    api.llamar("GET", "/ordenes", mec)
    for estado in ("EN_DIAGNOSTICO", "EN_REPARACION"):
        api.llamar("PATCH", f"/ordenes/{oid}/estado", mec, json={"estado": estado})
    api.llamar("POST", f"/ordenes/{oid}/lineas", mec, 409, json={
        "piezas": [{"referencia": ref, "cantidad": 99}]})             # sin stock suficiente
    api.llamar("POST", f"/ordenes/{oid}/lineas", mec, 201, json={
        "mano_obra": [{"descripcion": "Sustitución de pastillas", "horas": 1.5, "precio_hora": 40}],
        "piezas": [{"referencia": ref, "cantidad": 2}]})
    final = api.llamar("PATCH", f"/ordenes/{oid}/estado", mec, json={"estado": "FINALIZADA"})
    print(f"     importe: {final['importe']}")

    print("\n== Entrega y consulta del cliente ==")
    api.llamar("PATCH", f"/ordenes/{oid}/estado", mec, 403, json={"estado": "ENTREGADA"})
    api.llamar("PATCH", f"/ordenes/{oid}/estado", rec, json={"estado": "ENTREGADA"})
    cli = api.login(f"carla.{sufijo}@correo.es", pwd)
    vista = api.llamar("GET", f"/ordenes/{oid}", cli)
    print(f"     el cliente ve: estado={vista['estado']} total={vista['importe']['total']} €")
    api.llamar("GET", f"/ordenes/historial/{matricula}", mec)
    stock = api.llamar("GET", f"/piezas/{ref}", admin)["stock"]
    print(f"     stock restante de {ref}: {stock}")
    print("\nFlujo completo correcto.")


if __name__ == "__main__":
    main()
