# Feature Specification: Paneles y administrador general

**Feature Branch**: `006-paneles-administrador`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Incremento 006 del SGA: paneles y administrador general. Trazar a
docs/01-analisis-de-sistema (actualizado el 2026-12-15). (1) HU14 / RF13 / RF09: el almacenero
(almacenero.sinte) tiene un panel de su almacén con el stock actual de cada producto, las alertas de
los ítems por debajo de su umbral, los requerimientos APROBADA que esperan despacho y sus despachos
recientes. Solo ve su propio almacén. (2) HU15 / RF14: cada usuario del conducto regular ve al
ingresar un resumen de sus requerimientos: cuántos esperan su firma (no respondidos), cuántos ya
firmó o rechazó (respondidos) y el total por estado. Los totales cuentan todas las solicitudes, no
solo la página actual, y respetan el aislamiento por rol y órgano. (3) HU11: agregar el usuario
semilla del administrador general (rol administrador, Dirección de Telemática y Estadística) que
gestiona usuarios y el catálogo de ítems. Los paneles y el resumen viven en el módulo Reportes
(ADR-001), que se implementa por primera vez; solo lee datos de otros módulos a través de sus casos
de uso, nunca de sus tablas. Incluir criterios de aceptación verificables, pruebas pytest, Jest y
E2E, y el impacto en EQ-01 (control de acceso de los nuevos endpoints) y EQ-04 (rendimiento del
panel)."

**Input (ampliación, 2026-12-15)**: "(4) Autoescalado horizontal de la API según la demanda: un
servicio 'autoescalador' en docker-compose.despliegue.yml que cada 15 s mide el CPU de las réplicas
de la API (docker stats por el socket de Docker, montado de solo lectura salvo lo necesario para
escalar) y ejecuta docker compose up --scale api=N. Política: si el CPU promedio > 70 % durante
1 min, sube 1 réplica (máximo 4); si < 30 % durante 5 min, baja 1 (mínimo 2). Umbrales, mínimo,
máximo e intervalos en variables de entorno. Cada decisión se registra en un log con fecha, CPU
medido y réplicas antes y después. Si el autoescalador falla, la API sigue con las réplicas que
tenga. (5) Cabecera X-Instancia en cada respuesta de la API (el hostname del contenedor), para
demostrar el balanceo. (6) Nginx con un upstream explícito: least_conn, server api:8000 resolve (con
zone y el resolver de Docker), y reintento en otra réplica si una falla (proxy_next_upstream).
Verifica que la versión de Nginx soporte 'resolve' en upstream; si no, mantén proxy_pass con
variable y documenta por qué. (7) Caché de los paneles de HU14 y HU15 en Redis con TTL de 30 a
60 s, invalidada al firmar, rechazar o despachar. Pruebas y evidencia: un script k6 que sube la
carga para que el autoescalador pase de 2 a 4 réplicas y luego la baja, guardando la línea de
tiempo de réplicas y el p95 en evidencias/EQ-09/autoescalado/. La sustitución del valor fijo
replicas: 2 por un mínimo autoescalado es una desviación de docs/ (C4 nivel 2): regístrala en la
constitución con /speckit-constitution (versión MINOR), con su motivo." Trazado a ADR-012, ADR-013,
DA09 y EQ-09.

## Fuente de verdad y conflictos con el pedido

Según la constitución (principio I), `docs/` prevalece; los conflictos se reportan aquí.

| # | Pedido o situación | Lo que fija `docs/` | Cómo queda en esta especificación |
|---|---|---|---|
| C1 | Trazar a HU14, HU15, RF13 y RF14 | La constitución v1.6.0 (principio II) solo nombra HU01–HU13 y RF01–RF12; `docs/` agregó HU14, HU15, RF13 y RF14 el 2026-12-15 (commit 3d1bc77) | Prevalece `docs/`. **Resuelto**: la constitución se enmendó a v1.6.1 (commit e108ae0) |
| C2 | Rol "administrador" | ADR-006: **ocho** roles; actor "Administrador general" de la Dirección de Telemática y Estadística. El código tiene siete roles y no tiene ese órgano | Se agrega el rol `ADMINISTRADOR` y el órgano de la Dirección de Telemática y Estadística (código propuesto `DITELE`) a los datos de prueba |
| C3 | "Ítems por debajo de su umbral" | RF09 pide alertas por umbral y el actor "Jefe de almacén" configura los umbrales, pero `docs/` no fija dónde vive el umbral ni su valor; hoy no existe en los datos | Umbral por producto y almacén, guardado en Inventario y cargado en los datos de prueba (aclaración P1). Su edición por el jefe de almacén (HU10) no se implementa |
| C4 | Módulo Reportes con los paneles | ADR-001 y C4 nivel 3 (`backend/app/modules/reports/`): "panel de control" (RF12). El C4 no menciona aún RF13 ni RF14 | RF13 y RF14 se ubican en Reportes, coherente con su responsabilidad ("consulta de información"). El panel del jefe de logística y del jefe de almacén (HU13, RF12) queda fuera de este incremento |
| C5 | Reportes lee de otros módulos | Principio V: un módulo nunca usa las tablas ni el repositorio de otro | Reportes solo llama casos de uso de Requerimientos, Inventario y Catálogo; no tiene tablas propias |
| C6 | Rendimiento del panel (EQ-04) | EQ-04 fija la mezcla 60 % lista, 30 % detalle, 10 % registro con 20 usuarios y p95 < 2 s | La mezcla de `docs/` no cambia. El panel y el resumen se miden en un escenario k6 adicional con la misma medida (p95 < 2 s, 20 usuarios) y se reportan aparte |
| C7 | Autoescalado de 2 a 4 réplicas | ADR-012 y C4 nivel 2: varias instancias de la API detrás de Nginx; EQ-09: se escala a mano (`--scale api=2`); el despliegue de 004 fija `replicas: 2`. `docs/` no define autoescalado ni un contenedor "autoescalador" | **Desviación DV-12, aprobada en la constitución v1.7.0** (commit 71418a6): el número fijo se reemplaza por un mínimo de 2 y un máximo de 4 que ajusta el autoescalador. El mínimo conserva lo que pide `docs/` (2 instancias); el contenedor nuevo se reporta según los principios I y VIII |
| C8 | Socket de Docker "de solo lectura salvo lo necesario para escalar" | Principio X: mínimo privilegio. Montar `/var/run/docker.sock`, aun con `:ro`, da control total del motor de Docker (el `:ro` no limita las llamadas a la API) | **Resuelto (P6)**: proxy del socket con permisos mínimos (FR-027); si `docker compose` no funciona a través del proxy, socket montado en un contenedor sin red ni puertos, con el motivo y el riesgo documentados en el plan y en la constitución |
| C9 | Caché de los paneles de HU14 y HU15 en Redis | DV-11 (principio VIII): Redis solo para el catálogo; **NO PUEDE** guardar solicitudes, firmas ni stock | **Resuelto (P7)**: DV-11 se amplía en la constitución v1.8.0 (commit e5101e9) **solo** para los contadores agregados del resumen de HU15 (por usuario y estado, sin datos de solicitudes ni firmas). El panel del almacenero (HU14) **no** se cachea: el stock siempre se lee de PostgreSQL |
| C10 | Nginx `upstream` con `server api:8000 resolve` | ADR-012: Nginx reparte entre las instancias. Desde 003 se usa `proxy_pass` con variable y `resolver 127.0.0.11` para que Nginx vea réplicas nuevas | `resolve` en `upstream` existe en Nginx de código abierto desde la 1.27.3. Se fija una imagen ≥ 1.27.3 y se verifica con `nginx -v`; si no está disponible, se mantiene `proxy_pass` con variable y se documenta el motivo |
| C11 | EQ-09 con autoescalado | EQ-09: 40 usuarios con 2 instancias, p95 < 2 s, comparando 1 frente a 2 instancias | La medida de `docs/` se conserva y se ejecuta como hasta ahora. La prueba de autoescalado (2 → 4 → 2) es una evidencia adicional en `evidencias/EQ-09/autoescalado/` |

## Clarifications

### Session 2026-12-15

Contexto dado por la autora: 006 es el **último incremento** y hay **dos días** para implementarlo; lo
que no entre se declara como no implementado en el cierre del Sprint 2.

- Q: ¿De dónde sale el umbral de stock que decide una alerta? → A: Umbral por producto y almacén,
  guardado en Inventario y cargado en los datos de prueba; sin pantalla para editarlo.
- Q: ¿Qué puede hacer el administrador general en este incremento? → A: Rol, órgano y usuario semilla,
  más registrar, editar y desactivar ítems del catálogo. Usuarios, órganos y almacenes no se gestionan.
- Q: ¿Qué roles ven el resumen de solicitudes? → A: Los cinco que firman: oficial de logística (acta),
  comandante, jefe de logística de la Gran Unidad, jefe de logística del COLOGE y jefe de almacén.
- Q: ¿Qué cuenta como "despachos recientes"? → A: Los últimos 10 despachos del almacén, sin límite de
  fecha.
- Q: ¿Dónde aparece el resumen al ingresar? → A: Como tarjetas arriba de la bandeja; tocar una tarjeta
  filtra la bandeja por ese estado o grupo.

### Session 2026-12-15 (segunda pasada: autoescalado, balanceo y caché)

- Q: ¿Cómo accede el autoescalador a Docker sin control total del servidor? → A: Un proxy del socket
  que permite contenedores (listar, estadísticas, crear, iniciar, detener, borrar) y redes, imágenes
  y volúmenes solo en lectura; bloquea exec, build, secrets, swarm, plugins y system. Ni el proxy ni
  el autoescalador publican puertos ni están en la red de la API. Si `docker compose up --scale` no
  funciona a través del proxy, se pasa al socket montado en un contenedor con `network_mode: none`,
  sin puertos, y se documentan el motivo y el riesgo en el plan y en la constitución.
- Q: ¿Cómo se resuelve que la caché de los paneles choque con DV-11? → A: Enmienda v1.8.0 de DV-11
  limitada: Redis solo guarda los contadores agregados del resumen de HU15 (por usuario y estado,
  sin datos de solicitudes ni firmas), TTL 30 s, invalidados al enviar, firmar, rechazar, despachar
  o anular, con caída a PostgreSQL. El panel del almacenero no se cachea.
- Q: ¿Qué se recorta primero si no alcanza el tiempo? → A: Primero la caché del resumen (US6),
  luego el `upstream` con `resolve` (se mantiene el `proxy_pass` actual) y luego la edición de
  ítems. Nunca se recortan el autoescalador, `X-Instancia`, EQ-01 ni pytest.
- Q: ¿En cuánto tiempo debe el autoescalador ir de 2 a 4 réplicas y volver? → A: Subir a 4 en 5 min
  como máximo y volver a 2 en 15 min como máximo, bajo la carga de prueba.
- Q: ¿El autoescalador queda activo siempre en producción? → A: Sí, activo siempre en el despliegue
  con un interruptor por variable de entorno; la prueba EQ-09 de `docs/` lo apaga mientras corre.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Panel del almacenero (HU14, RF13, RF09) (Priority: P1)

El almacenero entra al sistema y ve el panel de **su** almacén: el stock actual de cada producto,
las alertas de los productos cuyo stock está por debajo de su umbral, las solicitudes aprobadas que
esperan despacho y sus despachos recientes. Con eso organiza su trabajo del día sin recorrer la
bandeja.

**Why this priority**: es la historia nueva con más valor operativo y la que estrena el módulo
Reportes; el almacenero hoy solo tiene la bandeja y una lista de stock sin alertas.

**Independent Test**: iniciar sesión como `almacenero.sinte`, abrir el panel y comprobar que las
cuatro secciones coinciden con los datos de prueba del almacén de Intendencia y que no aparece nada
del almacén de Material de Guerra.

**Acceptance Scenarios**:

1. **Given** `almacenero.sinte` con sesión iniciada, **When** abre el panel, **Then** ve el stock
   actual de cada producto de su almacén (código, nombre, unidad de medida y cantidad), y el número
   de productos coincide con el stock del almacén de Intendencia.
2. **Given** un producto de Intendencia con stock menor que su umbral, **When** el almacenero abre
   el panel, **Then** el producto aparece en las alertas con su stock y su umbral; un producto con
   stock igual o mayor que su umbral no aparece.
3. **Given** dos solicitudes de Intendencia en estado APROBADA y una en PENDIENTE_APROBACION,
   **When** abre el panel, **Then** la sección "Por despachar" muestra exactamente las dos
   aprobadas, con su código, unidad, monto y fecha de aprobación, y permite ir al detalle para
   despacharlas.
4. **Given** solicitudes despachadas desde su almacén, **When** abre el panel, **Then** ve sus
   despachos recientes ordenados del más nuevo al más antiguo, con el código de la solicitud, la
   unidad, la fecha y quién despachó.
5. **Given** una solicitud APROBADA y stock bajo en el almacén de Material de Guerra, **When**
   `almacenero.sinte` abre su panel, **Then** no aparece ninguna de ellas.
6. **Given** el almacenero despacha una solicitud, **When** vuelve al panel, **Then** la solicitud
   ya no está en "Por despachar", aparece en "Despachos recientes" y el stock y las alertas reflejan
   las cantidades descontadas.
7. **Given** un usuario de otro rol (por ejemplo, `jalm.sinte` u `oficial.bim11`), **When** pide el
   panel del almacenero por la API, **Then** recibe 403; sin sesión, 401.

---

### User Story 2 - Resumen de mis solicitudes (HU15, RF14) (Priority: P2)

Cada persona que participa en el conducto regular ve, al ingresar, un resumen de sus solicitudes:
cuántas esperan su firma, cuántas ya respondió (firmó o rechazó) y cuántas hay en cada estado. Los
números cuentan todas las solicitudes que puede ver, no solo las de la página que tiene abierta.

**Why this priority**: da a todos los firmantes una vista inmediata de lo pendiente; reutiliza la
visibilidad que ya existe, por lo que depende menos de datos nuevos que el panel del almacenero.

**Independent Test**: con los datos de prueba y algunas solicitudes en distintos estados, iniciar
sesión como `cmdte.bim11`, `jlog.1de` y `jalm.sinte` y comparar los números del resumen con un
conteo manual de las solicitudes visibles para cada uno.

**Acceptance Scenarios**:

1. **Given** `cmdte.bim11` con 3 solicitudes de su unidad en PENDIENTE_VB_UNIDAD, 2 que ya firmó y
   1 que rechazó, **When** ingresa, **Then** el resumen muestra "Esperan mi firma: 3" y
   "Respondidas: 3" (2 firmadas y 1 rechazada).
2. **Given** más de 20 solicitudes visibles para un usuario (más de una página de la bandeja),
   **When** ve el resumen, **Then** los totales por estado suman todas sus solicitudes visibles,
   no solo las de la página actual.
3. **Given** solicitudes de BIM-11 (1.ª DE) y de BIM-21 (2.ª DE), **When** `jlog.1de` ve su resumen,
   **Then** solo cuenta las de su jurisdicción; las de la 2.ª DE no suman en ningún número.
4. **Given** una solicitud que el comandante firmó y que luego rechazó la Gran Unidad, **When** el
   comandante ve su resumen, **Then** cuenta como respondida por él (la firmó) y aparece en el total
   de RECHAZADA; no cuenta como pendiente.
5. **Given** una solicitud aprobada automáticamente (sin firma del almacén), **When** `jalm.sinte`
   ve su resumen, **Then** no cuenta como pendiente ni como respondida por él.
6. **Given** el oficial de logística `oficial.bim11`, **When** ingresa, **Then** "Esperan mi firma"
   cuenta las solicitudes de su unidad despachadas que esperan su acta de recepción, y "Respondidas"
   las actas que ya firmó.
7. **Given** un usuario sin sesión, **When** pide el resumen, **Then** recibe 401. Ningún usuario
   puede pedir el resumen de otro.

---

### User Story 3 - Administrador general en los datos de prueba (HU11) (Priority: P3)

Los datos de prueba incluyen al administrador general, de la Dirección de Telemática y Estadística,
con el rol administrador. Puede iniciar sesión y gestionar el catálogo de ítems: registrar ítems
nuevos, editarlos y desactivarlos (RF10, solo la parte de ítems).

**Why this priority**: completa los ocho roles de ADR-006 y da al administrador la parte de RF10 que
cabe en el plazo (ítems); depende menos del resto que las dos primeras historias.

**Independent Test**: cargar los datos de prueba dos veces seguidas, iniciar sesión como el
administrador, comprobar su rol y su órgano, registrar un ítem, editarlo y desactivarlo, y comprobar
que no ve solicitudes ni paneles de otros roles.

**Acceptance Scenarios**:

1. **Given** los datos de prueba cargados, **When** el administrador inicia sesión con la contraseña
   de demo, **Then** su perfil muestra el rol "Administrador general" y el órgano "Dirección de
   Telemática y Estadística".
2. **Given** los datos de prueba ya cargados, **When** se cargan de nuevo, **Then** no se duplica el
   usuario ni el órgano.
3. **Given** el administrador con sesión iniciada, **When** pide la bandeja de solicitudes, **Then**
   no ve ninguna; **When** intenta firmar, aprobar, despachar o abrir el panel del almacenero,
   **Then** recibe 403 (o 404 si el recurso no es visible para él).
4. **Given** el administrador, **When** registra un ítem con código, nombre, categoría, unidad de
   medida y valor unitario, **Then** el ítem queda activo y aparece en el catálogo que usa el
   formulario de solicitudes.
5. **Given** un ítem existente, **When** el administrador lo edita, **Then** cambian su nombre, unidad
   de medida o valor unitario; su código y su categoría no cambian, y las solicitudes ya registradas
   conservan sus datos.
6. **Given** un ítem activo, **When** el administrador lo desactiva, **Then** deja de ofrecerse en el
   formulario de solicitudes nuevas, pero sigue visible en las solicitudes, el stock y el historial
   que ya lo usan; no se borra (principio IX).
7. **Given** un código de ítem que ya existe, **When** el administrador intenta registrarlo, **Then**
   recibe 409; datos inválidos (valor negativo, categoría desconocida), 422.
8. **Given** cualquier otro rol, **When** intenta registrar, editar o desactivar un ítem, **Then**
   recibe 403; sin sesión, 401.

---

### User Story 4 - Autoescalado de la API según la demanda (ADR-012, ADR-013, DA09, EQ-09) (Priority: P4)

Cuando la carga sube, el sistema agrega réplicas de la API sin intervención; cuando baja, las quita,
sin bajar nunca de 2 ni subir de 4. Cada decisión queda registrada para demostrar el comportamiento.

**Why this priority**: muestra la escalabilidad de DA09 con datos; no cambia las funciones de
negocio, así que va después de las historias funcionales.

**Independent Test**: en el despliegue, con el script k6 de autoescalado, comprobar en el log que
las réplicas pasan de 2 a 4 con la carga alta y vuelven a 2 cuando la carga baja.

**Acceptance Scenarios**:

1. **Given** 2 réplicas y un CPU promedio mayor que 70 % durante 1 minuto, **When** el autoescalador
   mide, **Then** sube a 3 réplicas y registra la fecha, el CPU medido y las réplicas antes (2) y
   después (3).
2. **Given** 4 réplicas y CPU alto sostenido, **When** mide, **Then** no sube más y registra que está
   en el máximo.
3. **Given** 3 réplicas y un CPU promedio menor que 30 % durante 5 minutos, **When** mide, **Then**
   baja a 2 y lo registra; con 2 réplicas no baja más.
4. **Given** un CPU entre 30 % y 70 %, o un pico más corto que la ventana, **When** mide, **Then** no
   cambia las réplicas.
5. **Given** que se cambian los umbrales, el mínimo, el máximo o los intervalos en las variables de
   entorno, **When** se reinicia el autoescalador, **Then** aplica los valores nuevos sin cambiar el
   código.
6. **Given** que el autoescalador se detiene o falla, **When** llegan peticiones, **Then** la API
   sigue atendiendo con las réplicas que tenga y `/health` responde.
7. **Given** la carga del script k6 de autoescalado, **When** termina, **Then** en
   `evidencias/EQ-09/autoescalado/` quedan la línea de tiempo de réplicas y el p95 de cada tramo.

---

### User Story 5 - Balanceo visible y tolerante a fallas (ADR-012) (Priority: P5)

Cada respuesta de la API dice qué réplica la atendió, y Nginx reparte las peticiones a la réplica con
menos conexiones y reintenta en otra si una falla.

**Why this priority**: hace demostrable el balanceo que ya existe y lo hace más robusto ante el alta
y baja de réplicas que trae US4.

**Independent Test**: con 2 o más réplicas, 20 peticiones seguidas a `/health` muestran al menos dos
valores distintos de `X-Instancia`; al detener una réplica, las peticiones de lectura siguen
respondiendo 200.

**Acceptance Scenarios**:

1. **Given** cualquier respuesta de la API (incluidos los errores 401/403/404 y `/health`), **When**
   se revisan sus cabeceras, **Then** trae `X-Instancia` con el nombre del contenedor que respondió.
2. **Given** 2 réplicas, **When** se envían 20 peticiones, **Then** aparecen al menos 2 valores
   distintos de `X-Instancia`.
3. **Given** el autoescalador agrega una réplica, **When** pasan como máximo 20 segundos, **Then**
   Nginx empieza a enviarle peticiones sin reiniciarse.
4. **Given** una réplica que se detiene o no responde, **When** llega una petición de lectura,
   **Then** Nginx la reintenta en otra réplica y el usuario recibe la respuesta correcta.

---

### User Story 6 - Resumen de solicitudes más rápido con caché (EQ-04, DV-11 v1.8.0) (Priority: P6)

Los contadores del resumen de HU15 se sirven desde la caché compartida durante 30 s, sin mostrar
números viejos después de enviar, firmar, rechazar, despachar o anular. El panel del almacenero no
se cachea: su stock siempre se lee de la base de datos.

**Why this priority**: mejora el rendimiento del resumen, que se consulta en cada ingreso; es lo
primero que se recorta si falta tiempo (P8).

**Independent Test**: medir el resumen con y sin caché en el escenario k6 del panel; firmar o
despachar y comprobar que la siguiente consulta ya refleja el cambio.

**Acceptance Scenarios**:

1. **Given** el resumen recién consultado, **When** se consulta otra vez dentro de 30 s y sin cambios,
   **Then** los contadores salen de la caché.
2. **Given** un envío, una firma, un rechazo, un despacho o una anulación, **When** un usuario
   consulta su resumen, **Then** ve los números actualizados, sin esperar el TTL.
3. **Given** que Redis no está disponible, **When** se consulta el resumen, **Then** se responde
   leyendo de PostgreSQL, sin error.
4. **Given** dos usuarios distintos, **When** consultan, **Then** ninguno recibe los contadores del
   otro.
5. **Given** cualquier consulta del panel del almacenero, **When** se responde, **Then** el stock se
   leyó de PostgreSQL, nunca de la caché.

---

### Edge Cases

- Almacenero sin almacén asignado: el panel responde vacío, sin error, como hoy la lista de stock.
- Producto con stock exactamente igual a su umbral: **no** genera alerta ("por debajo").
- Producto con stock 0: aparece en el panel y en las alertas.
- Almacén sin solicitudes aprobadas ni despachos: las secciones muestran un mensaje "No hay…", no
  un error.
- Una solicitud cambia de estado mientras el almacenero mira el panel: el panel muestra la foto del
  momento en que se cargó; al actualizar, refleja el cambio.
- Usuario que pasa a ver solicitudes rechazadas en otro nivel: el resumen usa exactamente la misma
  regla de visibilidad que la bandeja (si no la ve en la bandeja, no cuenta en el resumen).
- Solicitudes ANULADA o en BORRADOR: cuentan en el total por estado solo para quien las ve en la
  bandeja (los borradores, solo el oficial de su unidad).
- Auditor y almacenero: no firman niveles del conducto regular; su resumen no tiene "Esperan mi
  firma" ni "Respondidas" (el almacenero tiene su panel; el auditor, su bandeja).
- Una réplica se quita mientras atiende una petición que escribe (firmar, despachar): Nginx no
  reintenta peticiones que no son idempotentes, para no firmar ni despachar dos veces; el usuario
  recibe un error y puede reintentar (el 409 `ESTADO_CAMBIADO` evita el doble efecto).
- El autoescalador no puede leer las métricas de una réplica en un ciclo: ese ciclo no decide y lo
  registra.
- Alguien escala a mano (por ejemplo, la prueba EQ-09 con 1 instancia): el autoescalador puede
  desactivarse con una variable de entorno para no interferir.
- Redis cae entre una escritura y la invalidación: al volver, ningún contador cacheado vive más de
  30 s.

## Requirements *(mandatory)*

### Functional Requirements

**Panel del almacenero (HU14, RF13, RF09)**

- **FR-001**: El sistema DEBE ofrecer al rol ALMACENERO un panel de su almacén con cuatro secciones:
  stock actual por producto, alertas de stock bajo, solicitudes APROBADA por despachar y despachos
  recientes.
- **FR-002**: El panel DEBE mostrar solo datos del almacén asignado al almacenero; ninguna sección
  PUEDE incluir datos de otro almacén.
- **FR-003**: El sistema DEBE marcar como alerta todo producto cuyo stock sea estrictamente menor
  que su umbral (RF09), mostrando el stock y el umbral.
- **FR-004**: La sección "Por despachar" DEBE listar todas las solicitudes del almacén en estado
  APROBADA, de la más antigua a la más nueva según su aprobación, con acceso al detalle.
- **FR-005**: La sección "Despachos recientes" DEBE listar los últimos 10 despachos del almacén,
  sin límite de fecha, del más nuevo al más antiguo, con el código de la solicitud, la unidad, la fecha y el usuario que despachó.
- **FR-006**: Solo el rol ALMACENERO PUEDE consultar el panel del almacenero; cualquier otro rol
  recibe 403 y una petición sin sesión, 401.

**Resumen de mis solicitudes (HU15, RF14)**

- **FR-007**: El sistema DEBE mostrar a cada usuario de los roles del conducto regular (oficial de
  logística, comandante, jefe de logística de la Gran Unidad, jefe de logística del COLOGE y jefe
  de almacén), al ingresar, un resumen con: solicitudes que esperan su firma, solicitudes que ya
  respondió (firmó o rechazó) y el total por estado.
- **FR-008**: "Esperan mi firma" DEBE contar las solicitudes visibles para el usuario que están en
  el estado que corresponde a su nivel (visto bueno, conformidad, autorización del COLOGE,
  aprobación del almacén o acta de recepción) y que él puede firmar.
- **FR-009**: "Respondidas" DEBE contar las solicitudes en las que el propio usuario dejó una firma
  o un rechazo, cualquiera que sea su estado actual.
- **FR-010**: Los totales DEBEN calcularse sobre todas las solicitudes visibles para el usuario,
  con la misma regla de visibilidad por rol y órgano que la bandeja, independientemente de la
  página o del filtro que tenga abierto.
- **FR-011**: El resumen DEBE ser siempre el del usuario de la sesión; no PUEDE pedirse el de otra
  persona.

**Administrador general (HU11)**

- **FR-012**: El sistema DEBE reconocer el rol ADMINISTRADOR, octavo rol de ADR-006.
- **FR-013**: Los datos de prueba DEBEN incluir el órgano Dirección de Telemática y Estadística y un
  usuario administrador de ese órgano, cargados sin duplicarse al repetir la carga.
- **FR-014**: El administrador NO DEBE ver solicitudes ni poder firmar, aprobar, despachar o
  consultar paneles de otros roles (mínimo privilegio, EQ-01).
- **FR-014a**: Solo el rol ADMINISTRADOR PUEDE registrar, editar y desactivar ítems del catálogo. El
  código es único (409 si se repite) y, junto con la categoría, no cambia después del registro.
- **FR-014b**: Un ítem desactivado NO DEBE ofrecerse para solicitudes nuevas y DEBE seguir visible en
  los registros que ya lo usan; ningún ítem se borra físicamente. Cada alta, edición y desactivación
  DEBE registrarse en la auditoría encadenada con usuario, órgano, fecha y hora (AC08).
- **FR-014c**: El umbral de stock DEBE guardarse por producto y almacén en Inventario y cargarse en
  los datos de prueba, con al menos un producto bajo su umbral en cada almacén. Este incremento no
  ofrece una acción para editarlo.

**Módulo Reportes y calidad**

- **FR-015**: El panel y el resumen DEBEN pertenecer al módulo Reportes y obtener los datos solo de
  los casos de uso de Requerimientos, Inventario y Catálogo, sin leer sus tablas ni sus
  repositorios.
- **FR-016**: Los endpoints nuevos DEBEN estar documentados en Swagger con roles, alcance, errores
  (401, 403, 422) y trazabilidad, como los existentes.
- **FR-017**: Después de iniciar sesión, la interfaz DEBE mostrar al almacenero su panel y a los
  roles del conducto regular el resumen como tarjetas arriba de la bandeja; tocar una tarjeta filtra
  la bandeja por ese estado o grupo. Ambos con estados de carga, vacío y error. El administrador
  llega a la gestión de ítems.
- **FR-018**: Las pruebas DEBEN cubrir: reglas del panel y del resumen (pytest unitario),
  endpoints y control de acceso (pytest + httpx, EQ-01), lógica y componentes nuevos de la
  interfaz (Jest), un recorrido del almacenero en el navegador (Playwright) y un caso de acceso
  por HTTP en Jest + Supertest y en Postman. Por el plazo, no se amplían más las suites externas.
- **FR-019**: EQ-01 DEBE ampliarse con los endpoints nuevos: cada rol no autorizado recibe 403, sin
  sesión 401, y ningún usuario ve datos de otro almacén u órgano.
- **FR-020**: EQ-04 DEBE medir el panel y el resumen con 20 usuarios simultáneos, sin cambiar la
  mezcla de operaciones de `docs/`.

**Autoescalado (ADR-012, ADR-013, DA09, EQ-09)**

- **FR-021**: El despliegue DEBE incluir un servicio autoescalador que, cada intervalo configurable
  (15 s por defecto), mida el CPU de cada réplica de la API y calcule el promedio.
- **FR-022**: Si el CPU promedio supera el umbral alto (70 % por defecto) durante toda la ventana de
  subida (1 min), el autoescalador DEBE subir 1 réplica, sin pasar del máximo (4).
- **FR-023**: Si el CPU promedio está por debajo del umbral bajo (30 %) durante toda la ventana de
  bajada (5 min), DEBE bajar 1 réplica, sin bajar del mínimo (2). Después de cada cambio, las
  ventanas empiezan de nuevo.
- **FR-024**: Umbrales, mínimo, máximo, intervalo, ventanas y un interruptor para activarlo o
  desactivarlo DEBEN leerse de variables de entorno, con los valores anteriores por defecto. El
  autoescalador está activo por defecto en el despliegue; la prueba EQ-09 de `docs/` lo apaga
  mientras corre.
- **FR-025**: Cada decisión (subir, bajar o mantener en el límite) DEBE registrarse con fecha y hora,
  CPU medido, réplicas antes y después y motivo, en un log persistente y en la salida del
  contenedor.
- **FR-026**: Una falla o detención del autoescalador NO DEBE afectar a la API: las réplicas
  existentes siguen atendiendo y se reinician solas como hasta ahora (ADR-013).
- **FR-027**: El autoescalador DEBE acceder a Docker solo a través de un proxy del socket que
  permite contenedores (listar, estadísticas, crear, iniciar, detener, borrar) y redes, imágenes y
  volúmenes solo en lectura, y bloquea exec, build, secrets, swarm, plugins y system. Ni el proxy ni
  el autoescalador publican puertos ni comparten la red de la API. Si `docker compose up --scale`
  no funciona a través del proxy, el socket se monta en el autoescalador con `network_mode: none` y
  sin puertos, y el motivo y el riesgo se documentan en el plan y en la constitución.

**Balanceo (ADR-012)**

- **FR-028**: Toda respuesta de la API DEBE incluir la cabecera `X-Instancia` con el nombre del
  contenedor que la atendió.
- **FR-029**: Nginx DEBE repartir las peticiones a la API con un grupo de servidores que elige la
  réplica con menos conexiones y descubre las réplicas nuevas o quitadas sin reiniciarse.
- **FR-030**: Si una réplica falla o no responde, Nginx DEBE reintentar las peticiones idempotentes
  en otra réplica; las que escriben NO DEBEN reintentarse.
- **FR-031**: La versión de Nginx DEBE fijarse en una que soporte el descubrimiento de réplicas en
  el grupo de servidores; si no es posible, se mantiene el mecanismo actual y se documenta el
  motivo (C10).

**Caché del resumen (EQ-04, DV-11 v1.8.0)**

- **FR-032**: Solo los contadores agregados del resumen de HU15 (por usuario y estado: esperan mi
  firma, firmadas, rechazadas y totales por estado) PUEDEN guardarse en Redis, con TTL de 30 s y una
  entrada por usuario. NO PUEDEN guardarse datos de solicitudes, firmas ni stock. El panel del
  almacenero NO DEBE cachearse.
- **FR-033**: Enviar, firmar, rechazar, despachar o anular una solicitud (incluidas la aprobación
  automática que ocurre al firmar y la firma del acta) DEBE invalidar los contadores cacheados antes
  de responder, de modo que la siguiente consulta de cualquier usuario refleje el cambio.
- **FR-034**: Si Redis falla, el resumen DEBE responder leyendo de PostgreSQL, sin error.

**Pruebas del autoescalado**

- **FR-035**: Un script de carga DEBE subir la carga hasta que el autoescalador llegue a 4 réplicas y
  luego bajarla hasta que vuelva a 2, y guardar en `evidencias/EQ-09/autoescalado/` la línea de
  tiempo de réplicas (desde el log) y el p95 de cada tramo.
- **FR-036**: La política del autoescalador (subir, bajar, límites, ventanas, ciclo sin métricas)
  DEBE tener pruebas automatizadas que no necesiten Docker.

### Key Entities

- **Umbral de stock**: cantidad mínima de un producto en un almacén por debajo de la cual se genera
  una alerta (RF09). Nuevo dato de Inventario, por producto y almacén, cargado en los datos de prueba.
- **Ítem**: ya tiene el indicador activo/inactivo; ahora el administrador lo registra, edita y
  desactiva.
- **Panel del almacén**: vista de solo lectura con el stock, las alertas, las solicitudes por
  despachar y los despachos recientes de un almacén.
- **Resumen de solicitudes**: conteos de un usuario: esperan su firma, respondidas y total por
  estado.
- **Usuario / Rol**: se agrega el rol "Administrador general".
- **Órgano**: se agrega la Dirección de Telemática y Estadística.
- **Decisión de escalado**: fecha y hora, CPU promedio medido, réplicas antes y después, motivo.
- **Política de escalado**: umbral alto y bajo, ventanas de subida y bajada, intervalo, mínimo y
  máximo de réplicas, activo o no.
- **Contadores cacheados del resumen**: por usuario, solo números por estado y grupo; vencen a los
  30 s o al invalidarse.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El almacenero ve su stock, sus alertas, sus pendientes de despacho y sus despachos
  recientes en una sola pantalla, sin navegar a otra.
- **SC-002**: El 100 % de los productos con stock bajo su umbral aparece en las alertas y el 0 % de
  los que están en o sobre el umbral.
- **SC-003**: En el 100 % de los casos probados, los números del resumen coinciden con el conteo
  manual de las solicitudes visibles para ese usuario, con más de una página de solicitudes.
- **SC-004**: El 100 % de los intentos de acceso no autorizado a los endpoints nuevos se rechaza
  (401/403) y ningún panel o resumen incluye datos de otro almacén u órgano (EQ-01).
- **SC-005**: El 95 % de las consultas al panel y al resumen responde en menos de 2 segundos con 20
  usuarios simultáneos (EQ-04).
- **SC-006**: Los datos de prueba permiten iniciar sesión con los ocho roles de `docs/`.
- **SC-007**: El administrador registra, edita y desactiva un ítem en menos de 1 minuto cada uno, y un
  ítem desactivado no aparece en el formulario de una solicitud nueva.
- **SC-008** (redefinido el 2026-12-15; ver [Revisión de SC-008](#revisión-de-sc-008-2026-12-15)):
  El autoescalador sube réplicas cuando el CPU promedio supera el umbral durante la ventana de
  subida, vuelve al mínimo en ≤ 15 min sin carga y no escala sin necesidad, sin intervención, y el
  100 % de las decisiones queda registrado con CPU y réplicas.
- **SC-009**: Durante la prueba de autoescalado, menos del 1 % de las peticiones falla y el p95 de
  cada tramo se reporta; con 4 réplicas, el p95 es menor que con 2 bajo la misma carga.
- **SC-010**: Al detener una réplica, el 100 % de las peticiones de lectura sigue respondiendo bien.
- **SC-011**: Después de un envío, una firma, un rechazo, un despacho o una anulación, la siguiente
  consulta del panel o del resumen refleja el cambio en el 100 % de los casos probados.
- **SC-012**: La medida de EQ-09 de `docs/` (40 usuarios, 2 instancias, p95 < 2 s) se sigue
  cumpliendo.

### Revisión de SC-008 (2026-12-15)

**Criterio original:** "Con la carga del script de autoescalado, las réplicas pasan de 2 a 4 en 5
minutos como máximo y vuelven a 2 en 15 minutos como máximo después de bajar la carga, sin
intervención, y el 100 % de las decisiones queda registrado con CPU y réplicas."

**Por qué cambió:** el servidor de producción tiene 2 vCPU, compartidos por la API, PostgreSQL,
Redis y Nginx. En la corrida 2 (400 VU, solo lectura), el autoescalador subió de 2 a 3 réplicas en
3,4 min, con el CPU en 74,6 %. Con 3 réplicas la carga se repartió y cada una quedó en ~50 %: no
hay capacidad para una cuarta. Para subir de 3 a 4, el promedio de 3 réplicas tendría que pasar del
70 %, o sea 2,1 CPU, más de lo que tiene la máquina. Además, con 3 réplicas el servidor ya no
atendía más peticiones: unas 185 por segundo con 2 réplicas y unas 180 con 3, con una carga del
sistema de 19. Con este hardware, una cuarta réplica no agrega capacidad.

La autora eligió **redefinir el criterio**. Las otras opciones eran bajar `UMBRAL_SUBIDA` o pasar a
una instancia con más vCPU. No se cambiaron los umbrales ni el tipo de instancia.

**Evidencia** (en [evidencias/EQ-09/autoescalado/](../../evidencias/EQ-09/autoescalado/README.md)):

| Corrida | Carga | Resultado |
|---|---|---|
| 1 | 60 VU, 22 min | CPU de 14 %, siempre 2 réplicas: no escala sin necesidad |
| 2 | 400 VU durante 5,5 min y 17 min sin carga | Sube de 2 a 3 en 3,4 min y vuelve a 2 en 5,2 min |

En las dos: 1 error en 83 173 peticiones y 0 filas nuevas en la base. **Con el criterio redefinido,
SC-008 cumple.**

## Assumptions

- El panel y el resumen son de solo lectura; no agregan acciones nuevas (el despacho sigue en el
  detalle de la solicitud).
- El panel se actualiza al abrirlo o con un botón "Actualizar"; no se actualiza solo.
- El código del órgano de la Dirección de Telemática y Estadística es `DITELE` y el usuario semilla
  es `admin` (nombre "Administrador general"); su contraseña es la de demo, por variable de entorno.
- La base de producción se reinicia con los datos de prueba si el incremento se publica.
- El autoescalador solo corre en el despliegue (`docker-compose.despliegue.yml`); el entorno local
  sigue sin él. Escala con las imágenes ya construidas, sin reconstruir.
- HU16, RF15 y ADR-014 (detección de pedidos inusuales con IA, agregados a `docs/` en el commit
  265838f) quedan fuera de 006: serán el incremento 007.
- Orden de recorte si falta tiempo (P8): la caché del resumen (US6), luego el `upstream` con
  `resolve` (se mantiene el `proxy_pass` actual) y luego la edición de ítems. Lo recortado se declara
  no implementado. Nunca se recortan el autoescalador, `X-Instancia`, EQ-01 ni pytest.
- El servidor de producción tiene CPU suficiente para 4 réplicas; si no la tiene, el máximo se baja
  por variable de entorno y se documenta.
- 006 es el último incremento y tiene un plazo de dos días. Lo que queda fuera se declara como **no
  implementado** en el cierre del Sprint 2, no como pospuesto: el panel de control de HU13/RF12
  (jefe de logística y jefe de almacén), la edición de umbrales por el jefe de almacén (HU10), las
  notificaciones de alertas y, de RF10, la gestión de usuarios, órganos, unidades, almacenes y
  reglas de aprobación.
