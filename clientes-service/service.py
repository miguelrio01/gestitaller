"""Lógica de negocio de clientes-service: clientes y vehículos (RF-03, RF-04)."""

from errores import Conflicto, DatosInvalidos, NoEncontrado
from models import Cliente, Vehiculo
from repository import ClientesRepositorio
from validators import normalizar_matricula, validar_dni

_CAMPOS_CLIENTE = ("nombre", "dni", "telefono", "email")
_CAMPOS_VEHICULO = ("matricula", "marca", "modelo", "anio")


def _exigir(datos: dict, campos: tuple[str, ...]) -> None:
    faltan = [c for c in campos if c not in datos]
    if faltan:
        raise DatosInvalidos("Faltan campos obligatorios", {"faltan": faltan})


class ClientesService:
    def __init__(self, repositorio: ClientesRepositorio):
        self._repo = repositorio

    # ---- clientes ---------------------------------------------------------
    def crear_cliente(self, datos: dict) -> Cliente:
        _exigir(datos, _CAMPOS_CLIENTE)
        cliente = Cliente(datos["nombre"], datos["dni"], datos["telefono"], datos["email"],
                          id_usuario=datos.get("id_usuario"))
        return self._repo.guardar_cliente(cliente)

    def listar_clientes(self, texto: str | None = None) -> list[Cliente]:
        return self._repo.listar_clientes(texto)

    def obtener_cliente(self, id_cliente: int) -> Cliente:
        cliente = self._repo.obtener_cliente(id_cliente)
        if cliente is None:
            raise NoEncontrado("Cliente no encontrado")
        return cliente

    def obtener_cliente_de_usuario(self, id_usuario: int) -> Cliente:
        cliente = self._repo.obtener_cliente_por_usuario(id_usuario)
        if cliente is None:
            raise NoEncontrado("Tu usuario no está vinculado a ninguna ficha de cliente")
        return cliente

    def actualizar_cliente(self, id_cliente: int, datos: dict) -> Cliente:
        cliente = self.obtener_cliente(id_cliente)
        for campo in (*_CAMPOS_CLIENTE, "id_usuario"):
            if campo in datos:
                setattr(cliente, campo, datos[campo])  # los setters validan
        return self._repo.guardar_cliente(cliente)

    def eliminar_cliente(self, id_cliente: int) -> None:
        cliente = self.obtener_cliente(id_cliente)
        if cliente.listar_vehiculos():
            raise Conflicto(
                "El cliente tiene vehículos registrados: elimínalos o cámbialos de propietario antes",
                {"vehiculos": [v.matricula for v in cliente.listar_vehiculos()]},
            )
        self._repo.eliminar_cliente(id_cliente)

    # ---- registro de clientes (solo lo llama auth-service) -----------------
    def verificar_para_registro(self, dni, matricula) -> Cliente:
        """Comprueba que el DNI y la matrícula pertenecen a la misma ficha sin cuenta.

        Cualquier fallo devuelve el mismo 404, para no revelar si existe el DNI.
        """
        try:
            cliente = self._repo.obtener_cliente_por_dni(validar_dni(dni))
            matricula = normalizar_matricula(matricula)
        except DatosInvalidos as exc:
            raise NoEncontrado("No coincide con ningún cliente") from exc
        if cliente is None or matricula not in {v.matricula for v in cliente.listar_vehiculos()}:
            raise NoEncontrado("No coincide con ningún cliente")
        if cliente.id_usuario is not None:
            raise Conflicto("Este cliente ya tiene una cuenta")
        return cliente

    def vincular_cuenta(self, id_cliente: int, id_usuario) -> Cliente:
        cliente = self.obtener_cliente(id_cliente)
        if cliente.id_usuario is not None and cliente.id_usuario != id_usuario:
            raise Conflicto("Este cliente ya tiene una cuenta")
        cliente.id_usuario = id_usuario
        return self._repo.guardar_cliente(cliente)

    # ---- vehículos --------------------------------------------------------
    def registrar_vehiculo(self, id_cliente: int, datos: dict) -> Vehiculo:
        _exigir(datos, _CAMPOS_VEHICULO)
        cliente = self.obtener_cliente(id_cliente)
        vehiculo = Vehiculo(datos["matricula"], datos["marca"], datos["modelo"],
                            datos["anio"], datos.get("kilometraje", 0))
        if self._repo.obtener_vehiculo(vehiculo.matricula):
            raise Conflicto("Ya existe un vehículo con esa matrícula", {"matricula": vehiculo.matricula})
        cliente.agregar_vehiculo(vehiculo)
        return self._repo.insertar_vehiculo(vehiculo)

    def obtener_vehiculo(self, matricula: str) -> Vehiculo:
        vehiculo = self._repo.obtener_vehiculo(normalizar_matricula(matricula))
        if vehiculo is None:
            raise NoEncontrado("Vehículo no encontrado", {"matricula": matricula})
        return vehiculo

    def listar_vehiculos(self) -> list[Vehiculo]:
        return self._repo.listar_vehiculos()

    def actualizar_vehiculo(self, matricula: str, datos: dict) -> Vehiculo:
        vehiculo = self.obtener_vehiculo(matricula)
        if "matricula" in datos and normalizar_matricula(datos["matricula"]) != vehiculo.matricula:
            raise DatosInvalidos("La matrícula identifica al vehículo y no se puede modificar")
        for campo in ("marca", "modelo", "anio"):
            if campo in datos:
                setattr(vehiculo, campo, datos[campo])
        if "kilometraje" in datos:
            vehiculo.actualizar_km(datos["kilometraje"])
        if "id_cliente" in datos:
            nuevo_dueno = self.obtener_cliente(datos["id_cliente"])  # 404 si no existe
            vehiculo.cambiar_propietario(nuevo_dueno.id)
        return self._repo.actualizar_vehiculo(vehiculo)

    def eliminar_vehiculo(self, matricula: str) -> None:
        vehiculo = self.obtener_vehiculo(matricula)
        self._repo.eliminar_vehiculo(vehiculo.matricula)
