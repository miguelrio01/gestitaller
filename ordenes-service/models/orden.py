"""Orden de reparación: núcleo del dominio del taller."""

from datetime import datetime, timezone

from errores import Conflicto, DatosInvalidos
from models.estado import EstadoOrden
from models.linea import LineaOrden
from validators import normalizar_matricula, validar_entero, validar_texto

IVA = 0.21  # RF-10


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class OrdenReparacion:
    """Composición: las líneas pertenecen a la orden y no existen sin ella."""

    def __init__(self, matricula: str, averia: str, id: int | None = None,
                 estado: EstadoOrden | str = EstadoOrden.RECIBIDA,
                 fecha_entrada: str | None = None, fecha_salida: str | None = None,
                 id_mecanico: int | None = None, lineas: list[LineaOrden] | None = None):
        self._id = id
        self._matricula = normalizar_matricula(matricula)
        self._averia = validar_texto(averia, "averia", 3, 500)
        self._estado = EstadoOrden(estado)
        self._fecha_entrada = fecha_entrada or _ahora()
        self._fecha_salida = fecha_salida
        self._id_mecanico = id_mecanico
        self._lineas: list[LineaOrden] = list(lineas or [])

    # ---- propiedades de solo lectura ------------------------------------------
    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise DatosInvalidos("El id de una orden no se puede cambiar")
        self._id = valor

    @property
    def matricula(self) -> str:
        return self._matricula

    @property
    def averia(self) -> str:
        return self._averia

    @property
    def estado(self) -> EstadoOrden:
        return self._estado

    @property
    def fecha_entrada(self) -> str:
        return self._fecha_entrada

    @property
    def fecha_salida(self) -> str | None:
        return self._fecha_salida

    @property
    def id_mecanico(self) -> int | None:
        return self._id_mecanico

    @property
    def lineas(self) -> list[LineaOrden]:
        return list(self._lineas)

    # ---- comportamiento ---------------------------------------------------
    def asignar_mecanico(self, id_mecanico: int) -> None:
        """RF-06. No se puede reasignar una orden ya cerrada."""
        validar_entero(id_mecanico, "id_mecanico", 1)
        if self._estado.cerrada:
            raise Conflicto(f"No se puede asignar mecánico a una orden {self._estado.value}")
        self._id_mecanico = id_mecanico

    def cambiar_estado(self, nuevo: EstadoOrden | str) -> None:
        """RF-09: solo se permiten las transiciones del flujo definido."""
        try:
            nuevo = EstadoOrden(nuevo)
        except ValueError as exc:
            raise DatosInvalidos("Estado no válido",
                                 {"estados_validos": [e.value for e in EstadoOrden]}) from exc
        if not self._estado.puede_pasar_a(nuevo):
            raise Conflicto(
                f"Transición no permitida: {self._estado.value} -> {nuevo.value}",
                {"permitidos": sorted(e.value for e in self._estado.siguientes())},
            )
        if self._estado is EstadoOrden.RECIBIDA and self._id_mecanico is None:
            raise Conflicto("Asigna un mecánico antes de empezar el diagnóstico")
        if nuevo is EstadoOrden.FINALIZADA and not self._lineas:
            raise Conflicto("No se puede finalizar una orden sin líneas de trabajo")
        self._estado = nuevo
        if nuevo is EstadoOrden.ENTREGADA:
            self._fecha_salida = _ahora()

    def agregar_linea(self, linea: LineaOrden) -> None:
        if not isinstance(linea, LineaOrden):
            raise DatosInvalidos("La línea debe ser de mano de obra o de pieza")
        if not self._estado.admite_lineas:
            raise Conflicto(f"No se pueden añadir líneas a una orden {self._estado.value}")
        self._lineas.append(linea)

    def calcular_subtotal(self) -> float:
        # Polimorfismo: cada línea sabe calcular su propio subtotal
        return round(sum(linea.calcular_subtotal() for linea in self._lineas), 2)

    def calcular_iva(self) -> float:
        return round(self.calcular_subtotal() * IVA, 2)

    def calcular_total(self) -> float:
        """RF-10: suma de líneas más el 21 % de IVA."""
        return round(self.calcular_subtotal() + self.calcular_iva(), 2)

    def to_dict(self, con_lineas: bool = True) -> dict:
        datos = {
            "id": self.id,
            "matricula": self.matricula,
            "averia": self.averia,
            "estado": self.estado.value,
            "fecha_entrada": self.fecha_entrada,
            "fecha_salida": self.fecha_salida,
            "id_mecanico": self.id_mecanico,
        }
        if con_lineas:
            datos["lineas"] = [linea.to_dict() for linea in self._lineas]
        datos["importe"] = {
            "subtotal": self.calcular_subtotal(),
            "iva": self.calcular_iva(),
            "total": self.calcular_total(),
        }
        return datos
