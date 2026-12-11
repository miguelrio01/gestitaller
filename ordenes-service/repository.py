"""Persistencia de órdenes, líneas y piezas en SQLite (BD propia del servicio)."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from errores import Conflicto
from models import LineaManoObra, LineaOrden, LineaPieza, OrdenReparacion, Pieza

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS piezas (
    referencia TEXT PRIMARY KEY,
    nombre     TEXT NOT NULL,
    precio     REAL NOT NULL CHECK (precio > 0),
    stock      INTEGER NOT NULL CHECK (stock >= 0)
);
CREATE TABLE IF NOT EXISTS ordenes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    matricula     TEXT NOT NULL,
    averia        TEXT NOT NULL,
    estado        TEXT NOT NULL,
    fecha_entrada TEXT NOT NULL,
    fecha_salida  TEXT,
    id_mecanico   INTEGER
);
CREATE TABLE IF NOT EXISTS lineas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_orden    INTEGER NOT NULL REFERENCES ordenes(id) ON DELETE CASCADE,
    tipo        TEXT NOT NULL CHECK (tipo IN ('MANO_OBRA', 'PIEZA')),
    descripcion TEXT NOT NULL,
    cantidad    REAL NOT NULL CHECK (cantidad > 0),
    precio      REAL NOT NULL CHECK (precio > 0),
    referencia  TEXT
);
CREATE INDEX IF NOT EXISTS idx_ordenes_matricula ON ordenes(matricula);
CREATE INDEX IF NOT EXISTS idx_ordenes_mecanico ON ordenes(id_mecanico);
"""


class OrdenesRepositorio:
    def __init__(self, ruta_bd: str):
        self._ruta = ruta_bd
        Path(ruta_bd).parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as con:
            con.executescript(_ESQUEMA)

    @contextmanager
    def _conexion(self):
        con = sqlite3.connect(self._ruta, timeout=10)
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

    # ---- conversión -------------------------------------------------------
    @staticmethod
    def _linea(fila) -> LineaOrden:
        if fila["tipo"] == "MANO_OBRA":
            return LineaManoObra(fila["descripcion"], fila["cantidad"], fila["precio"], id=fila["id"])
        return LineaPieza(fila["referencia"], fila["descripcion"], int(fila["cantidad"]),
                          fila["precio"], id=fila["id"])

    def _orden(self, con, fila) -> OrdenReparacion:
        lineas = con.execute("SELECT * FROM lineas WHERE id_orden=? ORDER BY id", (fila["id"],)).fetchall()
        return OrdenReparacion(
            fila["matricula"], fila["averia"], id=fila["id"], estado=fila["estado"],
            fecha_entrada=fila["fecha_entrada"], fecha_salida=fila["fecha_salida"],
            id_mecanico=fila["id_mecanico"], lineas=[self._linea(l) for l in lineas],
        )

    @staticmethod
    def _insertar_linea(con, id_orden: int, linea: LineaOrden) -> None:
        con.execute(
            "INSERT INTO lineas (id_orden, tipo, descripcion, cantidad, precio, referencia) "
            "VALUES (?,?,?,?,?,?)",
            (id_orden, linea.tipo, linea.descripcion, linea.cantidad, linea.precio,
             getattr(linea, "referencia", None)),
        )

    # ---- órdenes ------------------------------------------------------------
    def crear_orden(self, orden: OrdenReparacion) -> OrdenReparacion:
        with self._conexion() as con:
            cur = con.execute(
                "INSERT INTO ordenes (matricula, averia, estado, fecha_entrada, fecha_salida, id_mecanico) "
                "VALUES (?,?,?,?,?,?)",
                (orden.matricula, orden.averia, orden.estado.value, orden.fecha_entrada,
                 orden.fecha_salida, orden.id_mecanico),
            )
            orden.id = cur.lastrowid
        return orden

    def actualizar_cabecera(self, orden: OrdenReparacion) -> OrdenReparacion:
        with self._conexion() as con:
            con.execute(
                "UPDATE ordenes SET estado=?, fecha_salida=?, id_mecanico=? WHERE id=?",
                (orden.estado.value, orden.fecha_salida, orden.id_mecanico, orden.id),
            )
        return orden

    def obtener_orden(self, id_orden: int) -> OrdenReparacion | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM ordenes WHERE id=?", (id_orden,)).fetchone()
            return self._orden(con, fila) if fila else None

    def listar_ordenes(self, id_mecanico: int | None = None, estado: str | None = None,
                       matriculas: list[str] | None = None) -> list[OrdenReparacion]:
        condiciones, params = [], []
        if id_mecanico is not None:
            condiciones.append("id_mecanico = ?")
            params.append(id_mecanico)
        if estado:
            condiciones.append("estado = ?")
            params.append(estado)
        if matriculas is not None:
            if not matriculas:
                return []
            condiciones.append(f"matricula IN ({','.join('?' * len(matriculas))})")
            params.extend(matriculas)
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        with self._conexion() as con:
            filas = con.execute(f"SELECT * FROM ordenes {where} ORDER BY id DESC", params).fetchall()
            return [self._orden(con, f) for f in filas]

    def registrar_trabajo(self, orden: OrdenReparacion, nuevas_lineas: list[LineaOrden]) -> None:
        """Guarda las líneas y descuenta el stock en UNA transacción.

        El ``UPDATE ... WHERE stock >= ?`` garantiza que dos peticiones
        simultáneas no dejen el stock en negativo: si alguna pieza no tiene
        stock, se deshace todo (ni líneas ni descuentos a medias).
        """
        with self._conexion() as con:
            for linea in nuevas_lineas:
                if isinstance(linea, LineaPieza):
                    cur = con.execute(
                        "UPDATE piezas SET stock = stock - ? WHERE referencia = ? AND stock >= ?",
                        (int(linea.cantidad), linea.referencia, int(linea.cantidad)),
                    )
                    if cur.rowcount == 0:
                        raise Conflicto(f"Stock insuficiente de la pieza {linea.referencia}",
                                        {"referencia": linea.referencia})
                self._insertar_linea(con, orden.id, linea)

    # ---- piezas ---------------------------------------------------------------
    @staticmethod
    def _pieza(fila) -> Pieza:
        return Pieza(fila["referencia"], fila["nombre"], fila["precio"], fila["stock"])

    def crear_pieza(self, p: Pieza) -> Pieza:
        try:
            with self._conexion() as con:
                con.execute("INSERT INTO piezas (referencia, nombre, precio, stock) VALUES (?,?,?,?)",
                            (p.referencia, p.nombre, p.precio, p.stock))
        except sqlite3.IntegrityError as exc:
            raise Conflicto("Ya existe una pieza con esa referencia", {"referencia": p.referencia}) from exc
        return p

    def actualizar_pieza(self, p: Pieza) -> Pieza:
        with self._conexion() as con:
            con.execute("UPDATE piezas SET nombre=?, precio=?, stock=? WHERE referencia=?",
                        (p.nombre, p.precio, p.stock, p.referencia))
        return p

    def obtener_pieza(self, referencia: str) -> Pieza | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM piezas WHERE referencia=?", (referencia,)).fetchone()
        return self._pieza(fila) if fila else None

    def listar_piezas(self) -> list[Pieza]:
        with self._conexion() as con:
            filas = con.execute("SELECT * FROM piezas ORDER BY referencia").fetchall()
        return [self._pieza(f) for f in filas]

    def pieza_en_uso(self, referencia: str) -> bool:
        with self._conexion() as con:
            return con.execute("SELECT 1 FROM lineas WHERE referencia=? LIMIT 1",
                               (referencia,)).fetchone() is not None

    def eliminar_pieza(self, referencia: str) -> None:
        with self._conexion() as con:
            con.execute("DELETE FROM piezas WHERE referencia=?", (referencia,))
