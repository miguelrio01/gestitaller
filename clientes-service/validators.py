"""Validación de datos de entrada (RNF-07): DNI/NIE, matrícula, email, teléfono."""

import re
from datetime import date

from errores import DatosInvalidos

_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_DNI = re.compile(r"^(\d{8})([A-Z])$")
_NIE = re.compile(r"^([XYZ])(\d{7})([A-Z])$")
_TELEFONO = re.compile(r"^(\+34)?[6789]\d{8}$")
# Matrícula española actual: 4 números y 3 consonantes (sin vocales, Ñ ni Q)
_MATRICULA = re.compile(r"^\d{4}[BCDFGHJKLMNPRSTVWXYZ]{3}$")
_LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def validar_email(email) -> str:
    if not isinstance(email, str) or not _EMAIL.match(email.strip()):
        raise DatosInvalidos("Email con formato no válido", {"email": email})
    return email.strip().lower()


def validar_texto(valor, campo: str, minimo: int = 1, maximo: int = 120) -> str:
    if not isinstance(valor, str) or not (minimo <= len(valor.strip()) <= maximo):
        raise DatosInvalidos(f"El campo '{campo}' debe tener entre {minimo} y {maximo} caracteres")
    return valor.strip()


def validar_dni(dni) -> str:
    """Acepta DNI (8 números + letra) o NIE (X/Y/Z + 7 números + letra) y comprueba la letra."""
    if not isinstance(dni, str):
        raise DatosInvalidos("DNI no válido")
    valor = dni.replace("-", "").replace(" ", "").upper()
    if m := _DNI.match(valor):
        numero, letra = int(m.group(1)), m.group(2)
    elif m := _NIE.match(valor):
        numero = int(str("XYZ".index(m.group(1))) + m.group(2))  # X->0, Y->1, Z->2
        letra = m.group(3)
    else:
        raise DatosInvalidos("DNI/NIE con formato no válido", {"dni": dni})
    if _LETRAS_DNI[numero % 23] != letra:
        raise DatosInvalidos("La letra del DNI/NIE no es correcta", {"dni": dni})
    return valor


def validar_telefono(telefono) -> str:
    if not isinstance(telefono, str):
        raise DatosInvalidos("Teléfono no válido")
    valor = re.sub(r"[\s-]", "", telefono)
    if not _TELEFONO.match(valor):
        raise DatosInvalidos("Teléfono no válido (9 dígitos, opcionalmente con +34)", {"telefono": telefono})
    return valor


def normalizar_matricula(matricula) -> str:
    if not isinstance(matricula, str):
        raise DatosInvalidos("Matrícula no válida")
    valor = re.sub(r"[\s-]", "", matricula).upper()
    if not _MATRICULA.match(valor):
        raise DatosInvalidos("Matrícula no válida (formato 1234BCD)", {"matricula": matricula})
    return valor


def validar_entero(valor, campo: str, minimo: int, maximo: int | None = None) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise DatosInvalidos(f"El campo '{campo}' debe ser un número entero")
    if valor < minimo or (maximo is not None and valor > maximo):
        rango = f"entre {minimo} y {maximo}" if maximo is not None else f"mayor o igual que {minimo}"
        raise DatosInvalidos(f"El campo '{campo}' debe estar {rango}")
    return valor


def validar_anio(anio) -> int:
    return validar_entero(anio, "anio", 1900, date.today().year + 1)
