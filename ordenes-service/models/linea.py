"""Líneas de una orden de reparación.

``LineaOrden`` es abstracta y declara ``calcular_subtotal()``. Cada subclase lo
implementa a su manera (polimorfismo), y ``OrdenReparacion`` suma los
subtotales sin saber de qué tipo es cada línea.
"""

from abc import ABC, abstractmethod

from models.pieza import Pieza
from validators import (normalizar_referencia, validar_entero, validar_numero_positivo,
                        validar_texto)


class LineaOrden(ABC):
    def __init__(self, descripcion: str, cantidad: float, id: int | None = None):
        self._id = id
        self._descripcion = validar_texto(descripcion, "descripcion", 2, 200)
        self._cantidad = validar_numero_positivo(cantidad, "cantidad")

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @property
    def cantidad(self) -> float:
        return self._cantidad

    @property
    @abstractmethod
    def tipo(self) -> str:
        """Identificador del tipo de línea."""

    @property
    @abstractmethod
    def precio(self) -> float:
        """Precio por unidad (hora o pieza)."""

    @abstractmethod
    def calcular_subtotal(self) -> float:
        """Importe de la línea sin IVA."""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tipo": self.tipo,
            "descripcion": self.descripcion,
            "cantidad": self.cantidad,
            "precio": self.precio,
            "subtotal": self.calcular_subtotal(),
        }


class LineaManoObra(LineaOrden):
    """Horas de trabajo: subtotal = horas x precio_hora."""

    def __init__(self, descripcion: str, horas: float, precio_hora: float, id: int | None = None):
        super().__init__(descripcion, horas, id)
        self._precio_hora = round(validar_numero_positivo(precio_hora, "precio_hora"), 2)

    @property
    def tipo(self) -> str:
        return "MANO_OBRA"

    @property
    def horas(self) -> float:
        return self.cantidad

    @property
    def precio(self) -> float:
        return self._precio_hora

    def calcular_subtotal(self) -> float:
        return round(self.cantidad * self._precio_hora, 2)


class LineaPieza(LineaOrden):
    """Pieza del catálogo: subtotal = cantidad x precio_unitario.

    El precio se copia de la pieza en el momento de usarla, así un cambio
    posterior de precio en el catálogo no altera órdenes ya registradas.
    """

    def __init__(self, referencia: str, descripcion: str, cantidad: int,
                 precio_unitario: float, id: int | None = None):
        # Las piezas se usan en unidades enteras
        super().__init__(descripcion, validar_entero(cantidad, "cantidad", 1), id)
        self._referencia = normalizar_referencia(referencia)
        self._precio_unitario = round(validar_numero_positivo(precio_unitario, "precio_unitario"), 2)

    @classmethod
    def desde_pieza(cls, pieza: Pieza, cantidad: int) -> "LineaPieza":
        return cls(pieza.referencia, pieza.nombre, cantidad, pieza.precio)

    @property
    def tipo(self) -> str:
        return "PIEZA"

    @property
    def referencia(self) -> str:
        return self._referencia

    @property
    def precio(self) -> float:
        return self._precio_unitario

    def calcular_subtotal(self) -> float:
        return round(self.cantidad * self._precio_unitario, 2)

    def to_dict(self) -> dict:
        return {**super().to_dict(), "cantidad": int(self.cantidad), "referencia": self.referencia}
