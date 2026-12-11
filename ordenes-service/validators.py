"""Validación de datos de entrada (RNF-07)."""

import re

from errores import DatosInvalidos

_MATRICULA = re.compile(r"^\d{4}[BCDFGHJKLMNPRSTVWXYZ]{3}$")
_REFERENCIA = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,29}$")


def validar_texto(valor, campo: str, minimo: int = 1, maximo: int = 200) -> str:
    if not isinstance(valor, str) or not (minimo <= len(valor.strip()) <= maximo):
        raise DatosInvalidos(f"El campo '{campo}' debe tener entre {minimo} y {maximo} caracteres")
    return valor.strip()


def validar_numero_positivo(valor, campo: str, permitir_cero: bool = False) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise DatosInvalidos(f"El campo '{campo}' debe ser numérico")
    if valor < 0 or (valor == 0 and not permitir_cero):
        raise DatosInvalidos(f"El campo '{campo}' debe ser {'>= 0' if permitir_cero else 'mayor que 0'}")
    return float(valor)


def validar_entero(valor, campo: str, minimo: int = 0) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise DatosInvalidos(f"El campo '{campo}' debe ser un número entero")
    if valor < minimo:
        raise DatosInvalidos(f"El campo '{campo}' debe ser mayor o igual que {minimo}")
    return valor


def normalizar_matricula(matricula) -> str:
    if not isinstance(matricula, str):
        raise DatosInvalidos("Matrícula no válida")
    valor = re.sub(r"[\s-]", "", matricula).upper()
    if not _MATRICULA.match(valor):
        raise DatosInvalidos("Matrícula no válida (formato 1234BCD)", {"matricula": matricula})
    return valor


def normalizar_referencia(referencia) -> str:
    if not isinstance(referencia, str) or not _REFERENCIA.match(referencia.strip().upper()):
        raise DatosInvalidos("Referencia de pieza no válida (letras, números y guiones)")
    return referencia.strip().upper()
