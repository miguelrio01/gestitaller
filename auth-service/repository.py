"""Persistencia de usuarios en SQLite (base de datos propia del servicio)."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from errores import Conflicto
from models import Usuario, construir_usuario

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre        TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol           TEXT NOT NULL,
    especialidad  TEXT
);
"""


class UsuarioRepositorio:
    def __init__(self, ruta_bd: str):
        self._ruta = ruta_bd
        if ruta_bd != ":memory:":
            Path(ruta_bd).parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as con:
            con.executescript(_ESQUEMA)

    @contextmanager
    def _conexion(self):
        con = sqlite3.connect(self._ruta)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    @staticmethod
    def _a_objeto(fila: sqlite3.Row) -> Usuario:
        return construir_usuario(
            rol=fila["rol"],
            nombre=fila["nombre"],
            email=fila["email"],
            password_hash=fila["password_hash"],
            id=fila["id"],
            especialidad=fila["especialidad"],
        )

    def guardar(self, usuario: Usuario) -> Usuario:
        especialidad = usuario.datos_extra().get("especialidad")
        try:
            with self._conexion() as con:
                if usuario.id is None:
                    cur = con.execute(
                        "INSERT INTO usuarios (nombre, email, password_hash, rol, especialidad) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (usuario.nombre, usuario.email, usuario.password_hash,
                         usuario.rol.value, especialidad),
                    )
                    usuario.id = cur.lastrowid
                else:
                    con.execute(
                        "UPDATE usuarios SET nombre=?, email=?, password_hash=?, rol=?, especialidad=? "
                        "WHERE id=?",
                        (usuario.nombre, usuario.email, usuario.password_hash,
                         usuario.rol.value, especialidad, usuario.id),
                    )
        except sqlite3.IntegrityError as exc:
            raise Conflicto("Ya existe un usuario con ese email") from exc
        return usuario

    def obtener_por_id(self, id_usuario: int) -> Usuario | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM usuarios WHERE id=?", (id_usuario,)).fetchone()
        return self._a_objeto(fila) if fila else None

    def obtener_por_email(self, email: str) -> Usuario | None:
        with self._conexion() as con:
            fila = con.execute("SELECT * FROM usuarios WHERE email=?", (email,)).fetchone()
        return self._a_objeto(fila) if fila else None

    def listar(self, rol: str | None = None) -> list[Usuario]:
        with self._conexion() as con:
            if rol:
                filas = con.execute("SELECT * FROM usuarios WHERE rol=? ORDER BY id", (rol,)).fetchall()
            else:
                filas = con.execute("SELECT * FROM usuarios ORDER BY id").fetchall()
        return [self._a_objeto(f) for f in filas]

    def contar_por_rol(self, rol: str) -> int:
        with self._conexion() as con:
            return con.execute("SELECT COUNT(*) FROM usuarios WHERE rol=?", (rol,)).fetchone()[0]

    def eliminar(self, id_usuario: int) -> bool:
        with self._conexion() as con:
            cur = con.execute("DELETE FROM usuarios WHERE id=?", (id_usuario,))
        return cur.rowcount > 0
