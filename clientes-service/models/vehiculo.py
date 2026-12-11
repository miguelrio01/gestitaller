"""Clase Vehiculo."""

from errores import DatosInvalidos
from validators import normalizar_matricula, validar_anio, validar_entero, validar_texto


class Vehiculo:
    """Vehículo identificado por su matrícula (única)."""

    def __init__(self, matricula: str, marca: str, modelo: str, anio: int,
                 kilometraje: int = 0, id_cliente: int | None = None):
        self._matricula = normalizar_matricula(matricula)
        self.marca = marca
        self.modelo = modelo
        self.anio = anio
        self._kilometraje = validar_entero(kilometraje, "kilometraje", 0)
        self._id_cliente = id_cliente

    @property
    def matricula(self) -> str:
        return self._matricula

    @property
    def marca(self) -> str:
        return self._marca

    @marca.setter
    def marca(self, valor: str) -> None:
        self._marca = validar_texto(valor, "marca", 1, 40)

    @property
    def modelo(self) -> str:
        return self._modelo

    @modelo.setter
    def modelo(self, valor: str) -> None:
        self._modelo = validar_texto(valor, "modelo", 1, 40)

    @property
    def anio(self) -> int:
        return self._anio

    @anio.setter
    def anio(self, valor: int) -> None:
        self._anio = validar_anio(valor)

    @property
    def kilometraje(self) -> int:
        return self._kilometraje

    @property
    def id_cliente(self) -> int | None:
        return self._id_cliente

    def actualizar_km(self, km: int) -> None:
        """El cuentakilómetros no puede retroceder."""
        km = validar_entero(km, "kilometraje", 0)
        if km < self._kilometraje:
            raise DatosInvalidos(
                "El kilometraje no puede ser menor que el registrado",
                {"actual": self._kilometraje, "nuevo": km},
            )
        self._kilometraje = km

    def cambiar_propietario(self, id_cliente: int) -> None:
        """Agregación: el vehículo puede pasar a otro cliente."""
        self._id_cliente = id_cliente

    def to_dict(self) -> dict:
        return {
            "matricula": self.matricula,
            "marca": self.marca,
            "modelo": self.modelo,
            "anio": self.anio,
            "kilometraje": self.kilometraje,
            "id_cliente": self.id_cliente,
        }
