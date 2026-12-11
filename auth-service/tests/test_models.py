"""Pruebas unitarias de las clases de usuario."""

import pytest

from errores import DatosInvalidos
from models import (Administrador, Mecanico, Recepcionista, Rol, Usuario,
                    UsuarioCliente, construir_usuario)


def test_usuario_es_abstracto():
    with pytest.raises(TypeError):
        Usuario("Ana", "ana@taller.es")


def test_password_se_guarda_como_hash_con_salt():
    a = Recepcionista("Ana López", "ana@taller.es")
    b = Recepcionista("Beto Ruiz", "beto@taller.es")
    a.establecer_password("Secreta123")
    b.establecer_password("Secreta123")
    assert "Secreta123" not in a.password_hash
    assert a.password_hash != b.password_hash  # salt distinto
    assert a.verificar_password("Secreta123")
    assert not a.verificar_password("otra-cosa1")


@pytest.mark.parametrize("password", ["corta1", "sinnumeros", "12345678", ""])
def test_politica_de_password(password):
    with pytest.raises(DatosInvalidos):
        Administrador("Admin", "admin@taller.es").establecer_password(password)


def test_email_invalido():
    with pytest.raises(DatosInvalidos):
        Recepcionista("Ana", "no-es-un-email")


def test_polimorfismo_de_roles_y_permisos():
    usuarios = [
        Administrador("Admin", "a@t.es"),
        Recepcionista("Rec", "r@t.es"),
        Mecanico("Mec", "m@t.es", especialidad="Frenos"),
        UsuarioCliente("Cli", "c@t.es"),
    ]
    assert [u.rol for u in usuarios] == [Rol.ADMINISTRADOR, Rol.RECEPCIONISTA, Rol.MECANICO, Rol.CLIENTE]
    assert usuarios[0].puede("gestionar_usuarios")
    assert not usuarios[3].puede("gestionar_usuarios")
    assert usuarios[2].puede("registrar_linea")


def test_to_dict_no_expone_hash():
    m = Mecanico("Pepe", "pepe@t.es", especialidad="Motor")
    m.establecer_password("Mecanico1")
    d = m.to_dict()
    assert "password_hash" not in d and "password" not in d
    assert d["especialidad"] == "Motor"


def test_factoria_rol_invalido():
    with pytest.raises(DatosInvalidos):
        construir_usuario("JEFE", "X", "x@t.es")


def test_id_inmutable():
    u = Recepcionista("Ana", "ana@t.es", id=3)
    with pytest.raises(DatosInvalidos):
        u.id = 4
