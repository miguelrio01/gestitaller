"""Clase Cliente (agrega 0..* vehículos)."""

from errores import Conflicto, DatosInvalidos
from models.vehiculo import Vehiculo
from validators import validar_dni, validar_email, validar_telefono, validar_texto


class Cliente:
    def __init__(self, nombre: str, dni: str, telefono: str, email: str,
                 id: int | None = None, id_usuario: int | None = None,
                 vehiculos: list[Vehiculo] | None = None):
        self._id = id
        self.nombre = nombre
        self.dni = dni
        self.telefono = telefono
        self.email = email
        self.id_usuario = id_usuario
        self._vehiculos: list[Vehiculo] = []
        for v in vehiculos or []:
            self.agregar_vehiculo(v)

    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise DatosInvalidos("El id de un cliente no se puede cambiar")
        self._id = valor

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre", 2, 80)

    @property
    def dni(self) -> str:
        return self._dni

    @dni.setter
    def dni(self, valor: str) -> None:
        self._dni = validar_dni(valor)

    @property
    def telefono(self) -> str:
        return self._telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        self._telefono = validar_telefono(valor)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, valor: str) -> None:
        self._email = validar_email(valor)

    @property
    def id_usuario(self) -> int | None:
        """Usuario de auth-service (rol CLIENTE) vinculado, si tiene acceso."""
        return self._id_usuario

    @id_usuario.setter
    def id_usuario(self, valor) -> None:
        if valor is not None and (isinstance(valor, bool) or not isinstance(valor, int) or valor < 1):
            raise DatosInvalidos("id_usuario debe ser un entero positivo")
        self._id_usuario = valor

    def agregar_vehiculo(self, vehiculo: Vehiculo) -> None:
        if any(v.matricula == vehiculo.matricula for v in self._vehiculos):
            raise Conflicto("El cliente ya tiene un vehículo con esa matrícula")
        vehiculo.cambiar_propietario(self.id)
        self._vehiculos.append(vehiculo)

    def listar_vehiculos(self) -> list[Vehiculo]:
        return list(self._vehiculos)  # copia: no se expone la lista interna

    def to_dict(self, con_vehiculos: bool = False) -> dict:
        datos = {
            "id": self.id,
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "dni": self.dni,
            "telefono": self.telefono,
            "email": self.email,
        }
        if con_vehiculos:
            datos["vehiculos"] = [v.to_dict() for v in self._vehiculos]
        return datos
