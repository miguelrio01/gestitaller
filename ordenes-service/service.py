"""Lógica de negocio de ordenes-service (RF-05 a RF-14)."""

from errores import Conflicto, DatosInvalidos, NoEncontrado, SinPermiso
from models import EstadoOrden, LineaManoObra, LineaOrden, LineaPieza, OrdenReparacion, Pieza
from repository import OrdenesRepositorio
from security import Identidad
from validators import normalizar_matricula, normalizar_referencia, validar_entero

ADMIN, RECEPCION, MECANICO, CLIENTE = "ADMINISTRADOR", "RECEPCIONISTA", "MECANICO", "CLIENTE"


class OrdenesService:
    def __init__(self, repositorio: OrdenesRepositorio, clientes, tarifa_hora: float = 45.0, auth=None):
        self._repo = repositorio
        self._clientes = clientes  # ClientesClient (o un doble de pruebas)
        self._auth = auth          # AuthClient (o un doble de pruebas)
        self._tarifa_hora = tarifa_hora

    # ---- consulta ---------------------------------------------------------------
    def _orden(self, id_orden: int) -> OrdenReparacion:
        orden = self._repo.obtener_orden(id_orden)
        if orden is None:
            raise NoEncontrado("Orden no encontrada")
        return orden

    def obtener_orden(self, id_orden: int, quien: Identidad, token: str) -> OrdenReparacion:
        """Empleados: cualquier orden. Cliente: solo las de sus vehículos (RF-13)."""
        orden = self._orden(id_orden)
        if quien.rol == CLIENTE and orden.matricula not in self._clientes.matriculas_del_cliente(token):
            # 404 y no 403 para no revelar que la orden existe
            raise NoEncontrado("Orden no encontrada")
        return orden

    def listar_ordenes(self, quien: Identidad, token: str, filtros: dict) -> list[OrdenReparacion]:
        estado = filtros.get("estado")
        if estado:
            try:
                estado = EstadoOrden(estado.upper()).value
            except ValueError as exc:
                raise DatosInvalidos("Estado no válido") from exc

        id_mecanico = filtros.get("mecanico")
        if id_mecanico is not None:
            if not str(id_mecanico).isdigit():
                raise DatosInvalidos("El parámetro 'mecanico' debe ser un id numérico")
            id_mecanico = int(id_mecanico)

        matriculas = None
        if filtros.get("matricula"):
            matriculas = [normalizar_matricula(filtros["matricula"])]

        if quien.rol == MECANICO:  # RF-07: solo sus órdenes
            if id_mecanico is not None and id_mecanico != quien.id:
                raise SinPermiso("Un mecánico solo puede consultar sus propias órdenes")
            id_mecanico = quien.id
        elif quien.rol == CLIENTE:  # RF-13: solo las de sus vehículos
            propias = self._clientes.matriculas_del_cliente(token)
            matriculas = [m for m in (matriculas or propias) if m in propias]

        return self._repo.listar_ordenes(id_mecanico, estado, matriculas)

    def historial(self, matricula: str) -> list[OrdenReparacion]:
        """RF-14: historial de reparaciones de un vehículo."""
        return self._repo.listar_ordenes(matriculas=[normalizar_matricula(matricula)])

    # ---- recepción ----------------------------------------------------------------
    def abrir_orden(self, datos: dict, token: str) -> OrdenReparacion:
        """RF-05 (+ RF-06 opcional). «include» Buscar vehículo en clientes-service."""
        if "matricula" not in datos or "averia" not in datos:
            raise DatosInvalidos("Faltan campos obligatorios", {"obligatorios": ["matricula", "averia"]})
        matricula = normalizar_matricula(datos["matricula"])
        self._clientes.obtener_vehiculo(matricula, token)  # 404 si no existe
        orden = OrdenReparacion(matricula, datos["averia"])
        if datos.get("id_mecanico") is not None:  # «extend» Asignar mecánico
            self._comprobar_mecanico(datos["id_mecanico"], token)
            orden.asignar_mecanico(datos["id_mecanico"])
        return self._repo.crear_orden(orden)

    def _comprobar_mecanico(self, id_mecanico, token: str) -> None:
        """El mecánico tiene que existir en auth-service con rol MECANICO."""
        validar_entero(id_mecanico, "id_mecanico", 1)
        if self._auth is not None and not self._auth.existe_mecanico(id_mecanico, token):
            raise NoEncontrado("No existe ningún mecánico con ese id", {"id_mecanico": id_mecanico})

    def asignar_mecanico(self, id_orden: int, id_mecanico, token: str) -> OrdenReparacion:
        orden = self._orden(id_orden)
        self._comprobar_mecanico(id_mecanico, token)
        orden.asignar_mecanico(id_mecanico)
        return self._repo.actualizar_cabecera(orden)

    # ---- mecánico -----------------------------------------------------------------
    def _construir_lineas(self, datos: dict) -> list[LineaOrden]:
        mano_obra = datos.get("mano_obra", [])
        piezas = datos.get("piezas", [])
        if not isinstance(mano_obra, list) or not isinstance(piezas, list) or not (mano_obra or piezas):
            raise DatosInvalidos("Indica al menos una línea en 'mano_obra' o en 'piezas'")

        lineas: list[LineaOrden] = []
        for item in mano_obra:
            if not isinstance(item, dict) or "horas" not in item:
                raise DatosInvalidos("Cada línea de mano de obra necesita 'horas'")
            lineas.append(LineaManoObra(item.get("descripcion", "Mano de obra"), item["horas"],
                                        item.get("precio_hora", self._tarifa_hora)))

        # Se agrupan las cantidades por pieza para comprobar el stock total pedido
        pedidas: dict[str, int] = {}
        for item in piezas:
            if not isinstance(item, dict) or "referencia" not in item or "cantidad" not in item:
                raise DatosInvalidos("Cada pieza necesita 'referencia' y 'cantidad'")
            ref = normalizar_referencia(item["referencia"])
            pedidas[ref] = pedidas.get(ref, 0) + validar_entero(item["cantidad"], "cantidad", 1)

        for ref, cantidad in pedidas.items():
            pieza = self.obtener_pieza(ref)
            if not pieza.hay_stock(cantidad):  # RF-11: se rechaza sin tocar nada
                raise Conflicto(f"Stock insuficiente de la pieza {ref}",
                                {"referencia": ref, "disponible": pieza.stock, "solicitado": cantidad})
            lineas.append(LineaPieza.desde_pieza(pieza, cantidad))
        return lineas

    def registrar_trabajo(self, id_orden: int, datos: dict, quien: Identidad) -> OrdenReparacion:
        """RF-08 + RF-11: añade mano de obra y piezas, descontando stock."""
        orden = self._orden(id_orden)
        if quien.rol == MECANICO and orden.id_mecanico != quien.id:
            raise SinPermiso("Solo el mecánico asignado puede registrar trabajo en esta orden")
        lineas = self._construir_lineas(datos)
        for linea in lineas:
            orden.agregar_linea(linea)  # valida que la orden siga abierta
        self._repo.registrar_trabajo(orden, lineas)
        return self._orden(id_orden)

    def cambiar_estado(self, id_orden: int, nuevo_estado, quien: Identidad) -> OrdenReparacion:
        """RF-09. El mecánico mueve sus órdenes hasta FINALIZADA; la entrega la hace recepción."""
        if not isinstance(nuevo_estado, str):
            raise DatosInvalidos("Indica el campo 'estado'")
        orden = self._orden(id_orden)
        if quien.rol == MECANICO:
            if orden.id_mecanico != quien.id:
                raise SinPermiso("Solo el mecánico asignado puede cambiar el estado de esta orden")
            if nuevo_estado.upper() == EstadoOrden.ENTREGADA.value:
                raise SinPermiso("La entrega del vehículo la registra recepción")
        orden.cambiar_estado(nuevo_estado.upper())
        return self._repo.actualizar_cabecera(orden)

    # ---- catálogo de piezas (RF-12) -------------------------------------------------
    def listar_piezas(self) -> list[Pieza]:
        return self._repo.listar_piezas()

    def obtener_pieza(self, referencia: str) -> Pieza:
        pieza = self._repo.obtener_pieza(normalizar_referencia(referencia))
        if pieza is None:
            raise NoEncontrado("Pieza no encontrada", {"referencia": referencia})
        return pieza

    def crear_pieza(self, datos: dict) -> Pieza:
        for campo in ("referencia", "nombre", "precio"):
            if campo not in datos:
                raise DatosInvalidos(f"Falta el campo obligatorio '{campo}'")
        pieza = Pieza(datos["referencia"], datos["nombre"], datos["precio"], datos.get("stock", 0))
        return self._repo.crear_pieza(pieza)

    def actualizar_pieza(self, referencia: str, datos: dict) -> Pieza:
        pieza = self.obtener_pieza(referencia)
        for campo in ("nombre", "precio", "stock"):
            if campo in datos:
                setattr(pieza, campo, datos[campo])
        return self._repo.actualizar_pieza(pieza)

    def eliminar_pieza(self, referencia: str) -> None:
        pieza = self.obtener_pieza(referencia)
        if self._repo.pieza_en_uso(pieza.referencia):
            raise Conflicto("La pieza aparece en órdenes registradas; ajusta su stock a 0 en lugar de borrarla")
        self._repo.eliminar_pieza(pieza.referencia)
