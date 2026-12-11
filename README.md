# GestiTaller · API REST para la gestión de un taller mecánico

API REST en Python que digitaliza el día a día de un taller: usuarios y roles, clientes, vehículos, catálogo de piezas y órdenes de reparación con su flujo de estados y el cálculo del importe.

**Grupo:** Antón González · Iago Novo · Miguel Río · Raúl Doce · Nicolás Morazo

| | |
|---|---|
| Lenguaje | Python 3.12, orientado a objetos |
| Framework | Flask 3 |
| Arquitectura | 3 microservicios independientes, cada uno con su propia base de datos SQLite |
| Seguridad | JWT firmado con HS256 y caducidad, autorización por rol, contraseñas con hash y *salt* |
| Despliegue | Un Dockerfile por servicio + `docker-compose.yml` (con API Gateway nginx) |
| Calidad | 101 pruebas con pytest + integración continua con GitHub Actions |

## Contenido de la entrega

| Se pide | Dónde está |
|---|---|
| Proyecto Python | `auth-service/`, `clientes-service/`, `ordenes-service/`, `web/` y `scripts/` |
| `requirements.txt` | En la raíz (`requirements.txt`, todas las librerías) y uno por microservicio |
| `Dockerfile` | Uno por microservicio (`auth-service/Dockerfile`, `clientes-service/Dockerfile`, `ordenes-service/Dockerfile`), orquestados con `docker-compose.yml` |
| Presentación | `docs/GestiTaller_presentacion.pptx` y `docs/GestiTaller_presentacion.pdf` |

Al ser una arquitectura de microservicios, cada servicio se empaqueta por separado con su propio Dockerfile y sus propias dependencias.

## Arranque rápido en Windows (doble clic)

| Archivo | Qué hace |
|---|---|
| `ARRANCAR.bat` | Crea el entorno de Python, instala dependencias, abre los 3 servicios y la **aplicación web** en el navegador (sin Docker) |
| `DATOS_EJEMPLO.bat` | Carga un taller de ejemplo: 3 mecánicos, 5 clientes con sus coches, 9 piezas y 8 órdenes en todas las fases (contraseña de todas las cuentas: `Taller123`) |
| `BORRAR_DATOS.bat` | Deja el taller vacío (cierra antes los servicios); el administrador se vuelve a crear al arrancar |
| `DEMO.bat` | Ejecuta el flujo completo del taller contra los servicios en marcha |
| `PRUEBAS.bat` | Ejecuta las 101 pruebas de pytest |
| `ARRANCAR_DOCKER.bat` / `PARAR_DOCKER.bat` | Lo mismo con Docker Desktop (incluye el gateway en el 8080) |

El `.env` ya viene generado con una clave JWT aleatoria. Administrador: `admin@taller.es` / `CambiaEsto123`.

Cuentas que crea `DATOS_EJEMPLO.bat` (contraseña `Taller123`): recepción `recepcion@taller.es`; mecánicos `mario@taller.es`, `lucia@taller.es`, `andres@taller.es`; clientes `carla@correo.es`, `javier@correo.es`.

## Aplicación web

Además de la API, el proyecto incluye una interfaz web en **http://localhost:8080** que usa los mismos endpoints REST (como la tienda de la práctica 2). Al iniciar sesión, cada rol ve un menú distinto:

| Rol | Qué puede hacer desde la web |
|---|---|
| Administrador | Resumen del taller (órdenes por estado, piezas con poco stock), crear y borrar usuarios, catálogo de piezas, consultar órdenes |
| Recepción | Registrar clientes y vehículos, ver el historial de un vehículo, abrir órdenes, asignar mecánico y entregar vehículos |
| Mecánico | Ver sus órdenes, cambiar el estado, añadir horas de mano de obra y piezas (con control de stock), consultar el catálogo |
| Cliente | Crear su propia cuenta desde la pantalla de entrada (con su DNI y la matrícula de su coche), ver sus vehículos y el estado e importe de sus reparaciones |

Todos los roles pueden cambiar su contraseña pulsando su nombre, abajo a la izquierda (**Mi cuenta**).

El botón **Documentación API** abre `/docs.html`: documentación interactiva con Swagger UI (equivalente al `/docs` de FastAPI) donde se pueden probar todos los endpoints con **Authorize** y **Try it out**. Si ya has iniciado sesión en la web, reutiliza tu token. Swagger UI se carga desde internet (unpkg.com).

- Sin Docker, la web la sirve `web/servidor.py` (puerto 8080), que reenvía cada petición `/auth`, `/clientes`, `/ordenes`… al microservicio que toca.
- Con Docker, la sirve el gateway nginx con exactamente los mismos archivos de `web/static/`.
- La especificación OpenAPI está en `web/static/openapi.json` y se regenera con `python scripts/generar_openapi.py`.

---

## 1. Arquitectura

```
                       Cliente HTTP (Postman / frontend)
                                    │  Authorization: Bearer <JWT>
                                    ▼
                    ┌──────────── gateway :8080 (nginx) ────────────┐
                    │  /auth, /usuarios │ /clientes, /vehiculos │ /ordenes, /piezas
                    ▼                   ▼                       ▼
            auth-service :5001   clientes-service :5002   ordenes-service :5003
            usuarios, roles,     clientes y vehículos     órdenes, líneas, estados,
            login, emite JWT                               catálogo de piezas
                    │                   │  ▲                    │
                    ▼                   ▼  └── HTTP + JWT ──────┘
               BD usuarios          BD clientes             BD órdenes
                (SQLite)             (SQLite)                (SQLite)
```

- **auth-service** es el único que *emite* tokens. Los tres servicios *validan* el token por su cuenta con la clave compartida `JWT_SECRET` (variable de entorno).
- **Ningún servicio lee la base de datos de otro.** Cuando `ordenes-service` necesita un vehículo, se lo pide a `clientes-service` por HTTP reenviando el token del usuario, así `clientes-service` vuelve a comprobar el JWT y el rol.
- El **gateway** es una ampliación: da un único punto de entrada (puerto 8080) y limita las peticiones por IP. Los servicios siguen publicados en 5001, 5002 y 5003 como indica la propuesta.

### Estructura del repositorio

```
gestitaller/
├── auth-service/            ┐
│   ├── models/              │  clases del dominio (usuario.py)
│   ├── repository.py        │  acceso a su BD SQLite
│   ├── service.py           │  lógica de negocio que usa las clases
│   ├── routes.py            │  endpoints REST (Blueprint)
│   ├── security.py          │  JWT y decorador requiere_rol
│   ├── validators.py        │  validación de entradas
│   ├── errores.py           │  excepciones -> código HTTP
│   ├── api_utils.py         │  JSON y manejo global de errores
│   ├── main.py              │  create_app() y arranque
│   ├── tests/               │  pytest
│   ├── Dockerfile           │
│   └── requirements.txt     ┘
├── clientes-service/        (misma estructura; models/cliente.py, models/vehiculo.py)
├── ordenes-service/         (misma estructura; models/orden.py, linea.py, pieza.py, estado.py
│                             + clientes_client.py para llamar a clientes-service)
├── web/
│   ├── servidor.py          sirve la interfaz web y reenvía la API (sin Docker)
│   └── static/              index.html, estilos.css, aplicacion.js, docs.html, openapi.json
├── gateway/nginx.conf       API Gateway (también sirve la web en Docker)
├── docker-compose.yml
├── .env.example             plantilla de configuración (el .env real no se sube)
├── postman/                 colección de Postman lista para ejecutar
├── scripts/demo_flujo.py    demostración del flujo completo
├── docs/diagramas_gestitaller.drawio   diagramas UML actualizados
└── .github/workflows/ci.yml integración continua
```

Cada servicio sigue las capas pedidas en RNF-09: **models/** (clases), **service.py** (lógica), **routes.py** (API) y **main.py** (arranque). Se añade **repository.py** para separar el SQL de la lógica.

---

## 2. Puesta en marcha con Docker (recomendado)

Requisitos: Docker Desktop (o Docker Engine con el plugin compose).

```bash
cp .env.example .env          # en Windows: copy .env.example .env
# Edita .env y cambia JWT_SECRET y ADMIN_PASSWORD
docker compose up --build
```

Cuando los cuatro contenedores aparezcan como *healthy*:

| URL | Qué es |
|---|---|
| http://localhost:8080 | Aplicación web + API a través del gateway (usa este) |
| http://localhost:8080/docs.html | Documentación interactiva de la API |
| http://localhost:5001/health | auth-service |
| http://localhost:5002/health | clientes-service |
| http://localhost:5003/health | ordenes-service |

El primer administrador se crea solo al arrancar, con `ADMIN_EMAIL` y `ADMIN_PASSWORD` del `.env` (por defecto `admin@taller.es`).

Para parar: `docker compose down`. Los datos se guardan en volúmenes de Docker; para borrarlos: `docker compose down -v`.

## 3. Ejecución sin Docker (desarrollo)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
```

En tres terminales distintas (cada servicio encuentra solo el `.env` de la carpeta raíz):

```bash
cd auth-service     && python main.py     # http://localhost:5001
cd clientes-service && python main.py     # http://localhost:5002
cd ordenes-service  && python main.py     # http://localhost:5003
```

Y en una cuarta terminal la aplicación web, que hace de punto de entrada único en el 8080:

```bash
cd web && python servidor.py              # http://localhost:8080 (abre el navegador)
```

Con el servidor web en marcha, la demo y la colección de Postman funcionan contra `http://localhost:8080` igual que con Docker.

## 4. Pruebas

```bash
cd auth-service     && python -m pytest -v
cd clientes-service && python -m pytest -v
cd ordenes-service  && python -m pytest -v
```

| Servicio | Pruebas | Qué cubren |
|---|---|---|
| auth | 36 | clase abstracta, hash con salt, política de contraseñas, polimorfismo de roles, login, token caducado, token manipulado, `alg: none`, 401/403, bloqueo por fuerza bruta, CRUD, cambio de contraseña, registro de clientes verificado (datos que no coinciden, cuenta repetida, bloqueo por intentos, deshacer si falla el vínculo) |
| clientes | 29 | DNI/NIE con letra de control, matrícula, kilometraje que no retrocede, agregación cliente-vehículo, matrícula única, cambio de propietario, el cliente solo ve lo suyo, endpoints internos solo con token de servicio |
| órdenes | 36 | `calcular_total()` con IVA y redondeo, `cambiar_estado()` y todas las transiciones inválidas, polimorfismo de líneas, stock, flujo completo de los diagramas de secuencia, permisos por rol y por propietario, el mecánico asignado tiene que existir |

Las pruebas no necesitan red: `create_app()` acepta dobles de los otros servicios (`tests/conftest.py`).

**Demostración de extremo a extremo** (con el sistema en marcha):

```bash
python scripts/demo_flujo.py --admin-pass <tu ADMIN_PASSWORD>             # vía gateway
python scripts/demo_flujo.py --directo --admin-pass <tu ADMIN_PASSWORD>    # puertos 5001-5003
```

Recorre los tres diagramas de secuencia (registrar vehículo, abrir orden, registrar trabajo y finalizar), la entrega y la consulta del cliente, comprobando también los casos de error (401, 403, 404, 409).

**Postman:** importa `postman/GestiTaller.postman_collection.json`, ajusta la variable `admin_password` y ejecútala con el *Collection Runner*. Guarda los tokens e ids automáticamente y comprueba el código de cada respuesta. Está pensada para una base de datos vacía.

---

## 5. Endpoints

Todos devuelven JSON. Todos salvo `POST /auth/login` y `/health` exigen `Authorization: Bearer <token>`.

### auth-service (:5001)

| Método y ruta | Descripción | Rol |
|---|---|---|
| `POST /auth/login` | Devuelve el JWT (`access_token`) con el rol | Público |
| `POST /auth/registro` | Crea una cuenta de cliente si el DNI y la matrícula coinciden con una ficha sin cuenta; devuelve el JWT | Público |
| `GET /auth/me` | Datos del usuario del token | Cualquiera autenticado |
| `PUT /auth/me/password` | Cambia la contraseña propia (`password_actual`, `password_nueva`) | Cualquiera autenticado |
| `GET /usuarios[?rol=MECANICO]` | Lista usuarios | Administrador |
| `POST /usuarios` | Crea usuario (`nombre`, `email`, `password`, `rol`, `especialidad`) | Administrador |
| `GET /usuarios/{id}` | Detalle | Administrador |
| `PUT /usuarios/{id}` | Modifica (también el rol o la contraseña) | Administrador |
| `DELETE /usuarios/{id}` | Elimina | Administrador |
| `GET /usuarios/mecanicos` | Mecánicos disponibles para asignar | Administrador, Recepcionista |

Roles válidos: `ADMINISTRADOR`, `RECEPCIONISTA`, `MECANICO`, `CLIENTE`.

### clientes-service (:5002)

| Método y ruta | Descripción | Rol |
|---|---|---|
| `GET /clientes[?q=texto]` | Lista y busca clientes | Recepcionista |
| `POST /clientes` | Crea cliente (`nombre`, `dni`, `telefono`, `email`, `id_usuario` opcional) | Recepcionista |
| `GET /clientes/{id}` | Detalle con sus vehículos | Recepcionista |
| `PUT /clientes/{id}` | Modifica | Recepcionista |
| `DELETE /clientes/{id}` | Elimina (409 si aún tiene vehículos) | Recepcionista |
| `POST /clientes/{id}/vehiculos` | Registra un vehículo del cliente | Recepcionista |
| `GET /clientes/{id}/vehiculos` | Vehículos del cliente | Recepcionista |
| `GET /clientes/me`, `GET /clientes/me/vehiculos` | Ficha y vehículos propios | Cliente |
| `GET /vehiculos` | Lista vehículos | Empleados |
| `GET /vehiculos/{matricula}` | Consulta un vehículo | Empleados |
| `PUT /vehiculos/{matricula}` | Modifica datos, kilometraje o propietario (`id_cliente`) | Recepcionista |
| `DELETE /vehiculos/{matricula}` | Elimina | Recepcionista |
| `POST /interno/clientes/verificar` | Comprueba DNI + matrícula para el registro | Solo auth-service (token de servicio) |
| `PUT /interno/clientes/{id}/cuenta` | Vincula la cuenta recién creada a la ficha | Solo auth-service (token de servicio) |

Los endpoints `/interno/...` no se publican en el gateway ni en el servidor web: solo se usan entre servicios.

### ordenes-service (:5003)

| Método y ruta | Descripción | Rol |
|---|---|---|
| `POST /ordenes` | Abre orden (`matricula`, `averia`, `id_mecanico` opcional). Comprueba el vehículo en clientes-service y el mecánico en auth-service | Recepcionista |
| `GET /ordenes[?mecanico=&estado=&matricula=]` | Lista. El mecánico solo ve las suyas y el cliente solo las de sus vehículos | Empleados y cliente |
| `GET /ordenes/{id}` | Detalle con líneas e importe (subtotal, IVA, total) | Empleados y cliente propietario |
| `PATCH /ordenes/{id}/mecanico` | Asigna mecánico (`id_mecanico`); 404 si no existe un usuario con rol Mecánico con ese id | Recepcionista |
| `POST /ordenes/{id}/lineas` | Añade mano de obra y piezas | Mecánico asignado |
| `PATCH /ordenes/{id}/estado` | Cambia el estado (`estado`) | Mecánico asignado, Recepcionista |
| `GET /ordenes/historial/{matricula}` | Historial de reparaciones del vehículo | Empleados |
| `GET /piezas`, `GET /piezas/{ref}` | Consulta el catálogo | Empleados |
| `POST /piezas`, `PUT /piezas/{ref}`, `DELETE /piezas/{ref}` | Mantiene el catálogo | Administrador |

Cuerpo de `POST /ordenes/{id}/lineas` (se puede enviar solo una de las dos listas):

```json
{
  "mano_obra": [{"descripcion": "Sustitución de pastillas", "horas": 1.5, "precio_hora": 40}],
  "piezas":    [{"referencia": "PF-001", "cantidad": 2}]
}
```

`precio_hora` es opcional (por defecto `TARIFA_HORA`, 45 €). El precio de cada pieza se copia del catálogo en ese momento, para que un cambio de precio posterior no altere órdenes ya registradas.

### Flujo de estados

```
RECIBIDA ──► EN_DIAGNOSTICO ──► EN_REPARACION ──► FINALIZADA ──► ENTREGADA
                    ▲                  │
                    └──────────────────┘  (si aparece otra avería)
```

Reglas: para salir de `RECIBIDA` hay que tener mecánico asignado; no se puede finalizar una orden sin líneas; solo se añaden líneas mientras la orden está abierta; el mecánico solo cambia el estado de sus órdenes y no puede marcar `ENTREGADA` (lo hace recepción al entregar el coche, y se guarda la fecha de salida).

### Códigos de estado

| Código | Cuándo |
|---|---|
| 200 / 201 / 204 | Correcto / creado / borrado |
| 400 | Datos no válidos (DNI, matrícula, email, cantidades, JSON mal formado) |
| 401 | Sin token, token manipulado o caducado, credenciales incorrectas |
| 403 | El rol (o el usuario concreto) no tiene permiso |
| 404 | Recurso inexistente (también si un cliente pide una orden que no es suya, para no revelar que existe) |
| 409 | Conflicto de negocio: duplicados, stock insuficiente, transición de estado no permitida |
| 429 | Demasiados intentos de login fallidos |
| 503 | Un servicio del que depende otro no responde (por ejemplo, `clientes-service` cuando `ordenes-service` lo necesita) |

### Ejemplo rápido con curl

```bash
TOKEN=$(curl -s -X POST localhost:8080/auth/login -H "Content-Type: application/json" \
  -d '{"email":"admin@taller.es","password":"CambiaEsto123"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -s localhost:8080/piezas -H "Authorization: Bearer $TOKEN"
```

---

## 6. Programación orientada a objetos

| Concepto | Dónde |
|---|---|
| **Abstracción / clase abstracta** | `Usuario(ABC)` con `rol` y `permisos()` abstractos; `LineaOrden(ABC)` con `calcular_subtotal()` abstracto. Ninguna se puede instanciar (hay pruebas que lo comprueban). |
| **Herencia** | `Administrador`, `Recepcionista`, `Mecanico` y `UsuarioCliente` heredan de `Usuario`; `LineaManoObra` y `LineaPieza` heredan de `LineaOrden`. |
| **Polimorfismo** | `OrdenReparacion.calcular_subtotal()` suma `linea.calcular_subtotal()` sin saber el tipo de línea (horas × precio_hora o cantidad × precio_unitario). Cada rol responde distinto a `permisos()`. |
| **Composición** | Las líneas pertenecen a su orden: solo se crean a través de ella (`agregar_linea`) y se borran con ella (`ON DELETE CASCADE`). |
| **Agregación** | Un `Cliente` agrupa 0..* `Vehiculo`, que pueden cambiar de propietario (`cambiar_propietario`). Por eso no se borra un cliente con vehículos. |
| **Asociación** | Vehículo–órdenes por matrícula, mecánico–órdenes por `id_mecanico`, `LineaPieza`–`Pieza` por referencia. |
| **Enumeración** | `EstadoOrden` define los estados y sus transiciones válidas (`puede_pasar_a`). `Rol` define los roles. |
| **Encapsulación** | Atributos privados (`_x`) con propiedades; los *setters* validan. Las listas internas se devuelven como copia (`lineas`, `listar_vehiculos()`) para que no se puedan modificar desde fuera. |
| **Factoría** | `construir_usuario(rol, ...)` crea la subclase correcta según el rol. |

## 7. Seguridad

- **JWT HS256** con `exp`, `iat`, `iss` y `sub`; la validación fija el algoritmo (rechaza `alg: none` y confusión de algoritmos) y exige esos campos.
- **Clave secreta** solo en variable de entorno; el servicio no arranca si falta o tiene menos de 32 caracteres. El `.env` está en `.gitignore`.
- **Autorización por rol** con el decorador `@requiere_rol(...)` en cada endpoint, y además por propiedad: el mecánico solo toca sus órdenes y el cliente solo ve las de sus vehículos.
- **Contraseñas** guardadas con hash scrypt y *salt* aleatorio (`werkzeug.security`); nunca se devuelven en las respuestas. Política mínima: 8 caracteres con letras y números.
- **Registro de clientes verificado:** nadie puede crearse una cuenta de empleado. Un cliente solo puede registrarse si su DNI y la matrícula de su coche coinciden con una ficha que creó recepción y que aún no tiene cuenta. El error es el mismo falle lo que falle, para no revelar qué DNIs existen, y hay un máximo de 5 intentos por DNI. Si el vínculo falla, la cuenta creada se borra (no quedan cuentas huérfanas).
- **Comunicación entre servicios:** para el registro, auth-service firma un token de un minuto con el rol interno `SERVICIO`, que ningún usuario puede obtener al iniciar sesión, y solo con él se accede a los endpoints `/interno/...` de clientes-service.
- **Cambio de contraseña:** exige la contraseña actual, aplica la misma política y también se bloquea tras 5 intentos fallidos.
- **Fuerza bruta:** bloqueo temporal tras 5 intentos fallidos por email, y límite de peticiones por IP en el gateway (más estricto en `/auth/login`). El mensaje de error del login es el mismo exista o no el email.
- **Validación de entradas:** DNI/NIE con letra de control, matrícula española, email, teléfono, cantidades y precios positivos, año y kilometraje.
- **SQL parametrizado** en todas las consultas (sin concatenar datos del usuario).
- **Errores controlados:** siempre JSON, sin trazas internas; cabeceras `X-Content-Type-Options` y `Cache-Control: no-store`.
- **Contenedores** sin usuario root y con *healthcheck*.
- **Stock consistente:** el descuento de piezas y las líneas se guardan en una sola transacción con `UPDATE ... WHERE stock >= ?`, así dos peticiones a la vez no dejan el stock en negativo.

## 8. Trazabilidad de requisitos

| Req. | Implementación | Prueba |
|---|---|---|
| RF-01 | `POST /auth/login` · `AuthService.login` | `test_login_correcto_devuelve_jwt_con_rol` |
| RF-02 | `/usuarios` · `AuthService.crear/actualizar/eliminar_usuario` | `test_crud_usuarios_admin` |
| RF-03 | `/clientes` · `ClientesService` | `test_crud_cliente` |
| RF-04 | `POST /clientes/{id}/vehiculos` · matrícula PK | `test_registrar_vehiculo_matricula_unica` |
| RF-05 | `POST /ordenes` · `OrdenesService.abrir_orden` + `ClientesClient` | `test_abrir_orden_recibida`, `..._vehiculo_inexistente_404` |
| RF-06 | `PATCH /ordenes/{id}/mecanico` o `id_mecanico` al abrir | `test_asignar_mecanico_rf06` |
| RF-07 | `GET /ordenes` filtrado por el mecánico del token | `test_flujo_completo_mecanico` |
| RF-08 | `POST /ordenes/{id}/lineas` | `test_flujo_completo_mecanico` |
| RF-09 | `OrdenReparacion.cambiar_estado` + `EstadoOrden` | `test_flujo_completo_de_estados`, `test_no_se_puede_saltar_estados` |
| RF-10 | `OrdenReparacion.calcular_total` (IVA 21 %) | `test_calcular_total_suma_lineas_mas_iva` |
| RF-11 | `Pieza.hay_stock/descontar_stock` + transacción | `test_stock_insuficiente_no_modifica_nada` |
| RF-12 | `/piezas` | `test_crud_piezas_solo_admin` |
| RF-13 | `GET /ordenes` y `/ordenes/{id}` con rol CLIENTE | `test_cliente_solo_ve_sus_ordenes` |
| RF-14 | `GET /ordenes/historial/{matricula}` | `test_historial_por_matricula` |
| RNF-01 | Python 3.12 (imagen `python:3.12-slim`), POO, `requirements.txt` por servicio | — |
| RNF-02 | 3 servicios, 3 BD SQLite, comunicación HTTP/JSON | demo de extremo a extremo |
| RNF-03 | Recursos en plural, GET/POST/PUT/PATCH/DELETE, códigos estándar | pruebas de API |
| RNF-04/05 | `security.py` en cada servicio | `test_token_caducado_401`, `test_rol_no_permitido_403` |
| RNF-06 | `Usuario.establecer_password`, `JWT_SECRET` por entorno | `test_password_se_guarda_como_hash_con_salt` |
| RNF-07 | `validators.py` en cada servicio | `test_dni_invalidos`, `test_matricula_invalida`… |
| RNF-08 | 3 Dockerfile + `docker-compose.yml` | CI (`docker compose build`) |
| RNF-09 | models/ · service.py · routes.py · main.py + este README | — |
| RNF-10 | 101 pruebas pytest | CI |

## 9. Decisiones respecto a la propuesta

- **Rol CLIENTE en auth-service.** El actor Cliente también inicia sesión, así que se añade la subclase `UsuarioCliente`. La ficha de cliente (`clientes-service`) se vincula a ese usuario con `id_usuario`.
- **Métodos de los roles.** En el diagrama, `Recepcionista.abrir_orden()` o `Mecanico.registrar_linea()` vivían en las clases de usuario, pero esas operaciones son de otros microservicios. En el código, cada subclase redefine `permisos()` (polimorfismo) y las operaciones están en el `service.py` de su servicio. El diagrama de clases de `docs/` está actualizado con este cambio.
- **Mecánico verificado.** Al asignar un mecánico, ordenes-service le pregunta a auth-service si existe un usuario con ese id y rol Mecánico (antes aceptaba cualquier número).
- **Registro de clientes y cambio de contraseña.** No estaban en la propuesta: se añaden como ampliación porque encajan con el objetivo de que el cliente consulte sin llamar al taller y con la seguridad de las cuentas.
- **`Vehiculo.historial()`** se implementa como `GET /ordenes/historial/{matricula}` en `ordenes-service`, que es quien tiene las órdenes.
- **Vuelta a diagnóstico.** Además del flujo lineal, se permite `EN_REPARACION → EN_DIAGNOSTICO` por si aparece otra avería al reparar.
- **Códigos 409, 429 y 503** además de los de RNF-03, porque describen mejor los conflictos de negocio, el bloqueo de login y la caída de un servicio dependiente.
- **Hash de contraseñas** con `werkzeug.security` (scrypt con *salt*), que ya viene con Flask; cumple lo mismo que bcrypt sin otra dependencia.
- **Servidor de producción:** dentro de Docker se usa gunicorn en lugar del servidor de desarrollo de Flask.

## 10. Ampliaciones añadidas

Aplicación web con login y vistas por rol · registro de clientes verificado con DNI y matrícula · cambio de contraseña · documentación interactiva OpenAPI/Swagger · API Gateway con nginx y límite de peticiones · bloqueo de login por fuerza bruta · *healthchecks* y arranque ordenado en compose · contenedores sin root · integración continua con GitHub Actions · colección de Postman con pruebas automáticas · script de demostración de extremo a extremo · diagramas UML actualizados.

## 11. Flujo de trabajo con Git

- `main`: versión entregable. `develop`: integración. `feature/<tarea>`: una rama por tarea.
- Cada cambio entra por *pull request* a `develop`; la CI tiene que pasar antes de fusionar.
- Commits pequeños y descriptivos (`feat: abrir orden comprueba el vehículo`, `fix: stock negativo`, `test: transiciones de estado`).
- Nunca se sube el `.env` ni las bases de datos (`.gitignore`).
