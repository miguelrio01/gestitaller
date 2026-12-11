"""Persistencia de clientes y vehículos en SQLite (BD propia del servicio)."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from errores import Conflicto
from models import Cliente, Vehiculo

_ESQUEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS clientes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario  INTEGER UNIQUE,
    nombre      TEXT NOT NULL,
    dni         TEXT NOT NULL UNIQUE,
    telefono    TEXT NOT NULL,
    email       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vehiculos (
    matricula   TEXT PRIMARY KEY,
    id_cliente  INTEGER NOT NULL REFERENCES clientes(id),
    marca       TEXT NOT NULL,
    modelo      TEXT NOT NULL,
    anio        INTEGER NOT NULL,
    kilometraje INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_vehiculos_cliente ON vehiculos(id_cliente);
"""


class ClientesRepositorio:
    def __init__(self, ruta_bd: str):
        self._ruta = ruta_bd
        Path(ruta_bd).parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as con:
            con.executescript(_ESQUEMA)

    @contextmanager
    def _conexion(self):
        con = sqlite3.connect(self._ruta)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    # ---- conversión fila <-> objeto ---------------------------------------
    @staticmethod
    def _vehiculo(fila) -> Vehiculo:
        return Vehiculo(fila["matricula"], fila["marca"], fila["modelo"], fila["anio"],
                        fila["kilometraje"], fila["id_cliente"])

    def _cliente(self, con, fila) -> Cliente:
        vehiculos = con.execute(
            "SELECT * FROM vehiculos WHERE id_cliente=? ORDER BY matricula", (fila["id"],)
        ).fetchall()
        return Cliente(fila["nombre"], fila["dni"], fila["telefono"], fila["email"],
                       id=fila["id"], id_usuario=fila["id_usuario"],
                       vehiculos=[self._vehiculo(v) for v in vehiculos])

    # ---- clientes ---------------------------------------------------------
    def guardar_cliente(self, c: Cliente) -> Cliente:
        try:
            with self._conexion() as con:
                if c.id is None:
                    cur = con.execute(
                        "INSERT INTO clientes (id_usuario, nombre, dni, telefono, email) VALUES (?,?,?,?,?)",
                        (c.id_usuario, c.nombre, c.dni, c.telefono, c.email))
                    c.id = cur.lastrowid
                else:
                    con.execute(
                        "UPDATE clientes SET id_usuario=?, nombre=?, dni=?, telefono=?, email=? WHERE id=?",
                        (c.id_usuario, c.nombre, c.dni, c.telefono, c.email, c.id))
        except sqlite3.IntegrityError as exc:
            raise Conflicto("Ya existe un cliente con ese DNI o ese usuario vinculado") from exc
        return c

    def obtener_cliente(self, id_cliente: int) -> Cliente | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM clientes WHERE id=?", (id_cliente,)).fetchone()
            return self._cliente(con, fila) if fila else None

    def obtener_cliente_por_dni(self, dni: str) -> Cliente | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM clientes WHERE dni=?", (dni,)).fetchone()
            return self._cliente(con, fila) if fila else None

    def obtener_cliente_por_usuario(self, id_usuario: int) -> Cliente | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM clientes WHERE id_usuario=?", (id_usuario,)).fetchone()
            return self._cliente(con, fila) if fila else None

    def listar_clientes(self, texto: str | None = None) -> list[Cliente]:
        with self._conexion() as con:
            if texto:
                patron = f"%{texto}%"
                filas = con.execute(
                    "SELECT * FROM clientes WHERE nombre LIKE ? OR dni LIKE ? OR email LIKE ? ORDER BY id",
                    (patron, patron, patron)).fetchall()
            else:
                filas = con.execute("SELECT * FROM clientes ORDER BY id").fetchall()
            return [self._cliente(con, f) for f in filas]

    def eliminar_cliente(self, id_cliente: int) -> None:
        with self._conexion() as con:
            con.execute("DELETE FROM clientes WHERE id=?", (id_cliente,))

    # ---- vehículos --------------------------------------------------------
    def insertar_vehiculo(self, v: Vehiculo) -> Vehiculo:
        try:
            with self._conexion() as con:
                con.execute(
                    "INSERT INTO vehiculos (matricula, id_cliente, marca, modelo, anio, kilometraje) "
                    "VALUES (?,?,?,?,?,?)",
                    (v.matricula, v.id_cliente, v.marca, v.modelo, v.anio, v.kilometraje))
        except sqlite3.IntegrityError as exc:
            raise Conflicto("Ya existe un vehículo con esa matrícula", {"matricula": v.matricula}) from exc
        return v

    def actualizar_vehiculo(self, v: Vehiculo) -> Vehiculo:
        with self._conexion() as con:
            con.execute(
                "UPDATE vehiculos SET id_cliente=?, marca=?, modelo=?, anio=?, kilometraje=? WHERE matricula=?",
                (v.id_cliente, v.marca, v.modelo, v.anio, v.kilometraje, v.matricula))
        return v

    def obtener_vehiculo(self, matricula: str) -> Vehiculo | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM vehiculos WHERE matricula=?", (matricula,)).fetchone()
        return self._vehiculo(fila) if fila else None

    def listar_vehiculos(self) -> list[Vehiculo]:
        with self._conexion() as con:
            filas = con.execute("SELECT * FROM vehiculos ORDER BY matricula").fetchall()
        return [self._vehiculo(f) for f in filas]

    def eliminar_vehiculo(self, matricula: str) -> None:
        with self._conexion() as con:
            con.execute("DELETE FROM vehiculos WHERE matricula=?", (matricula,))
