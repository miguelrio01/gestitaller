"""Validación de datos de entrada (RNF-07)."""

import re

from errores import DatosInvalidos

_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validar_email(email) -> str:
    if not isinstance(email, str) or not _EMAIL.match(email.strip()):
        raise DatosInvalidos("Email con formato no válido", {"email": email})
    return email.strip().lower()


def validar_texto(valor, campo: str, minimo: int = 1, maximo: int = 120) -> str:
    if not isinstance(valor, str) or not (minimo <= len(valor.strip()) <= maximo):
        raise DatosInvalidos(
            f"El campo '{campo}' debe tener entre {minimo} y {maximo} caracteres"
        )
    return valor.strip()


def validar_password(password) -> str:
    """Política mínima: 8 caracteres, al menos una letra y un número."""
    if (
        not isinstance(password, str)
        or len(password) < 8
        or not re.search(r"[A-Za-z]", password)
        or not re.search(r"\d", password)
    ):
        raise DatosInvalidos(
            "La contraseña debe tener al menos 8 caracteres, con letras y números"
        )
    return password
