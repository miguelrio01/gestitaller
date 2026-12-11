"""Modelo de usuarios del taller.

``Usuario`` es una clase abstracta: no se puede instanciar directamente.
Cada rol es una subclase que redefine ``rol`` y ``permisos()`` (polimorfismo).
Los atributos son privados y se accede a ellos mediante propiedades
(encapsulación). La contraseña nunca se guarda en claro: solo su hash con
*salt* (RNF-06).
"""

from abc import ABC, abstractmethod
from enum import Enum

from werkzeug.security import check_password_hash, generate_password_hash

from errores import DatosInvalidos
from validators import validar_email, validar_password, validar_texto


class Rol(str, Enum):
    ADMINISTRADOR = "ADMINISTRADOR"
    RECEPCIONISTA = "RECEPCIONISTA"
    MECANICO = "MECANICO"
    CLIENTE = "CLIENTE"


class Usuario(ABC):
    """Usuario abstracto que puede iniciar sesión."""

    def __init__(self, nombre: str, email: str, password_hash: str = "", id: int | None = None):
        self._id = id
        self.nombre = nombre
        self.email = email
        self._password_hash = password_hash

    # ---- propiedades (encapsulación) -------------------------------------
    @property
    def id(self) -> int | None:
        return self._id

    @id.setter
    def id(self, valor: int) -> None:
        if self._id is not None:
            raise DatosInvalidos("El id de un usuario no se puede cambiar")
        self._id = valor

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "nombre", 2, 80)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, valor: str) -> None:
        self._email = validar_email(valor)

    @property
    def password_hash(self) -> str:
        return self._password_hash

    # ---- comportamiento polimórfico --------------------------------------
    @property
    @abstractmethod
    def rol(self) -> Rol:
        """Rol del usuario; lo fija cada subclase."""

    @abstractmethod
    def permisos(self) -> frozenset[str]:
        """Acciones que puede realizar este tipo de usuario."""

    def puede(self, accion: str) -> bool:
        return accion in self.permisos()

    # ---- contraseña ------------------------------------------------------
    def establecer_password(self, password: str) -> None:
        validar_password(password)
        # scrypt con salt aleatorio: dos hashes de la misma contraseña difieren
        self._password_hash = generate_password_hash(password)

    def verificar_password(self, password: str) -> bool:
        if not self._password_hash or not isinstance(password, str):
            return False
        return check_password_hash(self._password_hash, password)

    # ---- serialización ---------------------------------------------------
    def datos_extra(self) -> dict:
        """Atributos propios de la subclase (por defecto, ninguno)."""
        return {}

    def to_dict(self) -> dict:
        """Representación pública: nunca incluye el hash de la contraseña."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "email": self.email,
            "rol": self.rol.value,
            **self.datos_extra(),
        }

    def claims(self) -> dict:
        """Datos que viajan dentro del JWT."""
        return {"sub": str(self.id), "rol": self.rol.value, "nombre": self.nombre, "email": self.email}

    def __repr__(self) -> str:
        return f"<{type(self).__name__} id={self.id} email={self.email}>"


class Administrador(Usuario):
    @property
    def rol(self) -> Rol:
        return Rol.ADMINISTRADOR

    def permisos(self) -> frozenset[str]:
        return frozenset({"gestionar_usuarios", "gestionar_piezas", "consultar_ordenes"})


class Recepcionista(Usuario):
    @property
    def rol(self) -> Rol:
        return Rol.RECEPCIONISTA

    def permisos(self) -> frozenset[str]:
        return frozenset(
            {"gestionar_clientes", "registrar_vehiculos", "abrir_orden",
             "asignar_mecanico", "entregar_vehiculo", "consultar_ordenes"}
        )


class Mecanico(Usuario):
    def __init__(self, nombre: str, email: str, password_hash: str = "",
                 id: int | None = None, especialidad: str = "General"):
        super().__init__(nombre, email, password_hash, id)
        self.especialidad = especialidad

    @property
    def especialidad(self) -> str:
        return self._especialidad

    @especialidad.setter
    def especialidad(self, valor: str) -> None:
        self._especialidad = validar_texto(valor or "General", "especialidad", 2, 60)

    @property
    def rol(self) -> Rol:
        return Rol.MECANICO

    def permisos(self) -> frozenset[str]:
        return frozenset({"consultar_ordenes_asignadas", "registrar_linea", "cambiar_estado"})

    def datos_extra(self) -> dict:
        return {"especialidad": self.especialidad}


class UsuarioCliente(Usuario):
    """Propietario de vehículos que solo consulta sus órdenes."""

    @property
    def rol(self) -> Rol:
        return Rol.CLIENTE

    def permisos(self) -> frozenset[str]:
        return frozenset({"consultar_sus_vehiculos"})


_CLASES_POR_ROL: dict[Rol, type[Usuario]] = {
    Rol.ADMINISTRADOR: Administrador,
    Rol.RECEPCIONISTA: Recepcionista,
    Rol.MECANICO: Mecanico,
    Rol.CLIENTE: UsuarioCliente,
}


def clase_para_rol(rol: str) -> type[Usuario]:
    """Factoría: devuelve la subclase correspondiente a un rol."""
    try:
        return _CLASES_POR_ROL[Rol(str(rol).upper())]
    except ValueError as exc:
        raise DatosInvalidos(
            "Rol no válido", {"roles_validos": [r.value for r in Rol]}
        ) from exc


def construir_usuario(rol: str, nombre: str, email: str, password_hash: str = "",
                      id: int | None = None, especialidad: str | None = None) -> Usuario:
    clase = clase_para_rol(rol)
    if clase is Mecanico:
        return Mecanico(nombre, email, password_hash, id, especialidad or "General")
    return clase(nombre, email, password_hash, id)
