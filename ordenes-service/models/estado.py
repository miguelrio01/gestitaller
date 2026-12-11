"""Enumeración de los estados de una orden y su flujo válido (RF-09)."""

from enum import Enum


class EstadoOrden(str, Enum):
    RECIBIDA = "RECIBIDA"
    EN_DIAGNOSTICO = "EN_DIAGNOSTICO"
    EN_REPARACION = "EN_REPARACION"
    FINALIZADA = "FINALIZADA"
    ENTREGADA = "ENTREGADA"

    def siguientes(self) -> frozenset["EstadoOrden"]:
        """Estados a los que se puede pasar desde el actual."""
        return _TRANSICIONES[self]

    def puede_pasar_a(self, nuevo: "EstadoOrden") -> bool:
        return nuevo in self.siguientes()

    @property
    def admite_lineas(self) -> bool:
        """Solo se puede añadir trabajo mientras la orden está abierta."""
        return self in (EstadoOrden.RECIBIDA, EstadoOrden.EN_DIAGNOSTICO, EstadoOrden.EN_REPARACION)

    @property
    def cerrada(self) -> bool:
        return self in (EstadoOrden.FINALIZADA, EstadoOrden.ENTREGADA)


# Flujo lineal; desde EN_REPARACION se permite volver a EN_DIAGNOSTICO
# por si al reparar aparece una avería nueva que hay que diagnosticar.
_TRANSICIONES: dict[EstadoOrden, frozenset[EstadoOrden]] = {
    EstadoOrden.RECIBIDA: frozenset({EstadoOrden.EN_DIAGNOSTICO}),
    EstadoOrden.EN_DIAGNOSTICO: frozenset({EstadoOrden.EN_REPARACION}),
    EstadoOrden.EN_REPARACION: frozenset({EstadoOrden.FINALIZADA, EstadoOrden.EN_DIAGNOSTICO}),
    EstadoOrden.FINALIZADA: frozenset({EstadoOrden.ENTREGADA}),
    EstadoOrden.ENTREGADA: frozenset(),
}
