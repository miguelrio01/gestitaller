"""Pieza del catálogo del taller (RF-12)."""

from errores import Conflicto
from validators import normalizar_referencia, validar_entero, validar_numero_positivo, validar_texto


class Pieza:
    def __init__(self, referencia: str, nombre: str, precio: float, stock: int = 0):
        self._referencia = normalizar_referencia(referencia)
        self.nombre = nombre
        self.precio = precio
        self._stock = validar_entero(stock, "stock", 0)

    @property
    def referencia(self) -> str:
        return self._referencia

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre", 2, 80)

    @property
    def precio(self) -> float:
        return self._precio

    @precio.setter
    def precio(self, valor: float) -> None:
        self._precio = round(validar_numero_positivo(valor, "precio"), 2)

    @property
    def stock(self) -> int:
        return self._stock

    @stock.setter
    def stock(self, valor: int) -> None:
        self._stock = validar_entero(valor, "stock", 0)

    def hay_stock(self, cantidad: int) -> bool:
        return self._stock >= cantidad

    def descontar_stock(self, cantidad: int) -> None:
        """RF-11: descuenta stock; si no hay suficiente, rechaza la operación."""
        validar_entero(cantidad, "cantidad", 1)
        if not self.hay_stock(cantidad):
            raise Conflicto(
                f"Stock insuficiente de la pieza {self.referencia}",
                {"referencia": self.referencia, "disponible": self._stock, "solicitado": cantidad},
            )
        self._stock -= cantidad

    def to_dict(self) -> dict:
        return {"referencia": self.referencia, "nombre": self.nombre,
                "precio": self.precio, "stock": self.stock}
