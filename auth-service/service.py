"""Lógica de negocio de auth-service: login y gestión de usuarios."""

import threading
import time

from errores import Conflicto, DatosInvalidos, DemasiadosIntentos, NoAutenticado, NoEncontrado
from models import Rol, Usuario, UsuarioCliente, clase_para_rol, construir_usuario
from repository import UsuarioRepositorio
from security import crear_token
from validators import validar_email, validar_password


class LimitadorIntentos:
    """Bloquea temporalmente un email tras varios intentos de login fallidos.

    Mitiga ataques de fuerza bruta contra las contraseñas. Se guarda en
    memoria, por lo que es por proceso (suficiente para este alcance).
    """

    def __init__(self, maximo: int = 5, ventana_segundos: int = 300):
        self._maximo = maximo
        self._ventana = ventana_segundos
        self._fallos: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recientes(self, clave: str, ahora: float) -> list[float]:
        return [t for t in self._fallos.get(clave, []) if ahora - t < self._ventana]

    def comprobar(self, clave: str) -> None:
        with self._lock:
            if len(self._recientes(clave, time.monotonic())) >= self._maximo:
                raise DemasiadosIntentos(
                    "Demasiados intentos fallidos. Inténtalo de nuevo en unos minutos"
                )

    def registrar_fallo(self, clave: str) -> None:
        with self._lock:
            ahora = time.monotonic()
            self._fallos[clave] = self._recientes(clave, ahora) + [ahora]

    def limpiar(self, clave: str) -> None:
        with self._lock:
            self._fallos.pop(clave, None)


class AuthService:
    def __init__(self, repositorio: UsuarioRepositorio, secreto_jwt: str,
                 minutos_token: int = 60, limitador: LimitadorIntentos | None = None,
                 clientes=None):
        self._repo = repositorio
        self._clientes = clientes  # ClientesClient (o un doble de pruebas)
        self._secreto = secreto_jwt
        self._minutos = minutos_token
        self._limitador = limitador or LimitadorIntentos()

    # ---- login (RF-01) ---------------------------------------------------
    def login(self, email, password) -> dict:
        if not isinstance(email, str) or not isinstance(password, str) or not email or not password:
            raise DatosInvalidos("Debes indicar email y password")
        clave = email.strip().lower()
        self._limitador.comprobar(clave)
        usuario = self._repo.obtener_por_email(clave)
        # Mismo mensaje si no existe el usuario o la contraseña es incorrecta,
        # para no revelar qué emails están registrados.
        if usuario is None or not usuario.verificar_password(password):
            self._limitador.registrar_fallo(clave)
            raise NoAutenticado("Credenciales incorrectas")
        self._limitador.limpiar(clave)
        token = crear_token(usuario.claims(), self._secreto, self._minutos)
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": self._minutos * 60,
            "usuario": usuario.to_dict(),
        }

    # ---- cuenta propia -----------------------------------------------------
    def cambiar_password(self, id_usuario: int, actual, nueva) -> None:
        """Cualquier usuario cambia su contraseña demostrando que conoce la actual."""
        if not isinstance(actual, str) or not isinstance(nueva, str) or not actual or not nueva:
            raise DatosInvalidos("Indica la contraseña actual y la nueva")
        clave = f"password:{id_usuario}"
        self._limitador.comprobar(clave)
        usuario = self.obtener_usuario(id_usuario)
        if not usuario.verificar_password(actual):
            self._limitador.registrar_fallo(clave)
            # 400 y no 401: el token es válido, lo que falla es el dato del formulario
            raise DatosInvalidos("La contraseña actual no es correcta")
        if actual == nueva:
            raise DatosInvalidos("La nueva contraseña debe ser distinta de la actual")
        usuario.establecer_password(nueva)
        self._repo.guardar(usuario)
        self._limitador.limpiar(clave)

    # ---- registro de clientes ------------------------------------------------
    def registrar_cliente(self, datos: dict) -> dict:
        """Alta de un cliente que ya tiene ficha en el taller.

        Para evitar que alguien se apropie de los datos de otra persona, el
        cliente demuestra quién es con su DNI y la matrícula de uno de sus
        coches. clientes-service comprueba que coinciden con una ficha sin
        cuenta; solo entonces se crea el usuario y se vincula a esa ficha.
        """
        faltan = [c for c in ("email", "password", "dni", "matricula") if not datos.get(c)]
        if faltan:
            raise DatosInvalidos("Faltan campos obligatorios", {"faltan": faltan})
        email = validar_email(datos["email"])
        validar_password(datos["password"])
        clave = "registro:" + str(datos["dni"]).replace(" ", "").replace("-", "").upper()
        self._limitador.comprobar(clave)
        if self._repo.obtener_por_email(email):
            raise Conflicto("Ya existe una cuenta con ese email. Inicia sesión.")

        try:
            ficha = self._clientes.verificar_cliente(datos["dni"], datos["matricula"])
        except NoEncontrado as exc:
            self._limitador.registrar_fallo(clave)
            # Mensaje genérico: no revela si el DNI existe o si falla la matrícula
            raise DatosInvalidos("El DNI y la matrícula no coinciden con ningún cliente del taller. "
                                 "Comprueba los datos o pregunta en recepción.") from exc
        except Conflicto as exc:
            raise Conflicto("Ya hay una cuenta creada para este cliente. "
                            "Si no recuerdas la contraseña, pide ayuda en recepción.") from exc

        usuario = UsuarioCliente(ficha["nombre"], email)
        usuario.establecer_password(datos["password"])
        self._repo.guardar(usuario)
        try:
            self._clientes.vincular_cuenta(ficha["id"], usuario.id)
        except Exception:
            self._repo.eliminar(usuario.id)  # compensación: no dejar cuentas huérfanas
            raise
        self._limitador.limpiar(clave)
        return self.login(email, datos["password"])

    # ---- CRUD de usuarios (RF-02) ----------------------------------------
    def crear_usuario(self, datos: dict) -> Usuario:
        for campo in ("nombre", "email", "password", "rol"):
            if campo not in datos:
                raise DatosInvalidos(f"Falta el campo obligatorio '{campo}'")
        usuario = construir_usuario(
            rol=datos["rol"],
            nombre=datos["nombre"],
            email=datos["email"],
            especialidad=datos.get("especialidad"),
        )
        usuario.establecer_password(datos["password"])
        if self._repo.obtener_por_email(usuario.email):
            raise Conflicto("Ya existe un usuario con ese email")
        return self._repo.guardar(usuario)

    def listar_usuarios(self, rol: str | None = None) -> list[Usuario]:
        if rol:
            clase_para_rol(rol)  # lanza DatosInvalidos si el rol no existe
            rol = str(rol).upper()
        return self._repo.listar(rol)

    def obtener_usuario(self, id_usuario: int) -> Usuario:
        usuario = self._repo.obtener_por_id(id_usuario)
        if usuario is None:
            raise NoEncontrado("Usuario no encontrado")
        return usuario

    def actualizar_usuario(self, id_usuario: int, datos: dict, id_solicitante: int) -> Usuario:
        actual = self.obtener_usuario(id_usuario)
        rol_nuevo = datos.get("rol", actual.rol.value)
        if id_usuario == id_solicitante and str(rol_nuevo).upper() != actual.rol.value:
            raise Conflicto("Un administrador no puede cambiar su propio rol")
        # Se reconstruye el objeto por si cambia el rol (cambia la subclase)
        nuevo = construir_usuario(
            rol=rol_nuevo,
            nombre=datos.get("nombre", actual.nombre),
            email=datos.get("email", actual.email),
            password_hash=actual.password_hash,
            id=actual.id,
            especialidad=datos.get("especialidad", actual.datos_extra().get("especialidad")),
        )
        if "password" in datos:
            nuevo.establecer_password(datos["password"])
        otro = self._repo.obtener_por_email(nuevo.email)
        if otro and otro.id != nuevo.id:
            raise Conflicto("Ya existe un usuario con ese email")
        return self._repo.guardar(nuevo)

    def eliminar_usuario(self, id_usuario: int, id_solicitante: int) -> None:
        if id_usuario == id_solicitante:
            raise Conflicto("No puedes eliminar tu propio usuario")
        usuario = self.obtener_usuario(id_usuario)
        if usuario.rol is Rol.ADMINISTRADOR and self._repo.contar_por_rol(Rol.ADMINISTRADOR.value) <= 1:
            raise Conflicto("Debe quedar al menos un administrador")
        self._repo.eliminar(id_usuario)

    def listar_mecanicos(self) -> list[Usuario]:
        return self._repo.listar(Rol.MECANICO.value)

    # ---- arranque --------------------------------------------------------
    def asegurar_admin_inicial(self, email: str | None, password: str | None) -> None:
        """Crea el primer administrador si todavía no existe ninguno."""
        if not email or not password:
            return
        if self._repo.contar_por_rol(Rol.ADMINISTRADOR.value) > 0:
            return
        try:
            self.crear_usuario(
                {"nombre": "Administrador", "email": email, "password": password, "rol": "ADMINISTRADOR"}
            )
        except Conflicto:
            pass

