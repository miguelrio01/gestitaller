"""Servidor de la interfaz web de GestiTaller (puerto 8080).

Sirve la aplicación web (carpeta ``static/``) y reenvía las peticiones de la
API al microservicio que corresponde, igual que hace el gateway nginx en
Docker. Así el navegador habla siempre con un único origen (sin CORS) y la
web funciona igual con Docker que sin él.
"""

import os
import webbrowser
from pathlib import Path
from threading import Timer

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, send_from_directory

load_dotenv()
CARPETA = Path(__file__).resolve().parent / "static"

AUTH = os.getenv("AUTH_URL", "http://localhost:5001")
CLIENTES = os.getenv("CLIENTES_URL", "http://localhost:5002")
ORDENES = os.getenv("ORDENES_URL", "http://localhost:5003")

# prefijo de la ruta -> microservicio
RUTAS = {
    "auth": AUTH, "usuarios": AUTH,
    "clientes": CLIENTES, "vehiculos": CLIENTES,
    "ordenes": ORDENES, "piezas": ORDENES,
}
_CABECERAS = ("Authorization", "Content-Type")

app = Flask(__name__, static_folder=None)


@app.get("/")
def inicio():
    return send_from_directory(CARPETA, "index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "servicio": "web"})


@app.route("/<path:ruta>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
def proxy_o_estatico(ruta: str):
    destino = RUTAS.get(ruta.split("/", 1)[0])
    if destino is None:
        if request.method == "GET" and (CARPETA / ruta).is_file():
            return send_from_directory(CARPETA, ruta)
        return jsonify({"error": "Ruta no encontrada"}), 404
    try:
        resp = requests.request(
            request.method,
            f"{destino}/{ruta}",
            params=request.args,
            data=request.get_data(),
            headers={h: request.headers[h] for h in _CABECERAS if h in request.headers},
            timeout=10,
        )
    except requests.RequestException:
        return jsonify({"error": f"El servicio de /{ruta.split('/')[0]} no responde. ¿Está arrancado?"}), 503
    return Response(resp.content, status=resp.status_code,
                    content_type=resp.headers.get("Content-Type", "application/json"))


if __name__ == "__main__":
    puerto = int(os.getenv("WEB_PORT", "8080"))
    if os.getenv("ABRIR_NAVEGADOR", "1") == "1":
        Timer(1.5, lambda: webbrowser.open(f"http://localhost:{puerto}/")).start()
    print(f"GestiTaller web en http://localhost:{puerto}")
    app.run(host="127.0.0.1", port=puerto)
