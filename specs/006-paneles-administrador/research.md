# Research: Paneles y administrador general (006)

No quedan puntos "NEEDS CLARIFICATION": las cinco aclaraciones de la spec (2026-12-15) fijan el
alcance. Estas son las decisiones de diseño.

## R1. Dónde vive el umbral de stock

- **Decision**: columna `umbral INTEGER NOT NULL DEFAULT 0 CHECK (umbral >= 0)` en la tabla `stock`
  (clave almacén + ítem). Alerta si `cantidad < umbral`.
- **Rationale**: el umbral es por producto y almacén (aclaración P1), igual que el stock; no hace
  falta una tabla nueva ni un join. `umbral = 0` equivale a "sin alerta". El invariante EQ-03 no se
  toca porque el umbral no es una cantidad de movimientos.
- **Alternatives considered**: tabla `umbral_stock` aparte (más migración y join, sin beneficio);
  umbral global en la configuración (descartado en P1).

## R2. Cómo lee Reportes sin tocar tablas ajenas

- **Decision**: Reportes define tres puertos de lectura; sus adaptadores llaman casos de uso:
  `ConsultarRequerimientos` (requests), `ServicioDespacho` (inventory) y `ConsultarCatalogo`
  (catalog). Los casos de uso nuevos van en el módulo dueño del dato.
- **Rationale**: principio V y FR-015. Reportes queda probable con dobles.
- **Alternatives considered**: vistas SQL o consultas directas desde Reportes (rompen el principio V).

## R3. "Esperan mi firma" y "respondidas" sin recorrer páginas

- **Decision**:
  - **Total por estado**: el conteo agrupado que la bandeja ya calcula sobre todas las solicitudes
    visibles (`totales_por_estado`, con el mismo `filtro_visibilidad`).
  - **Esperan mi firma**: el total del estado de su nivel: comandante → PENDIENTE_VB_UNIDAD; jefe de
    la Gran Unidad → PENDIENTE_CONFORMIDAD; COLOGE → PENDIENTE_AUTORIZACION_COLOGE; jefe de almacén →
    PENDIENTE_APROBACION; oficial de logística → EN_TRANSITO (acta pendiente). La visibilidad ya
    garantiza que sean de su unidad, jurisdicción o almacén.
  - **Respondidas**: `COUNT(DISTINCT requerimiento_id)` del historial con `usuario_id = yo` y acción
    FIRMAR, RECHAZAR o FIRMAR_ACTA, combinado con el filtro de visibilidad. Se desglosa en firmadas
    y rechazadas.
- **Rationale**: un solo método nuevo en requests (`resumen_por_usuario`), dos consultas SQL de
  agregación, sin cargar filas. La aprobación automática no suma porque su acción es
  APROBACION_AUTOMATICA (escenario 5 de US2).
- **Alternatives considered**: calcular en el frontend con la bandeja paginada (FR-010 lo prohíbe).

## R4. Despachos recientes

- **Decision**: caso de uso `despachos_recientes(almacen_id, limite=10)` en requests, desde el
  historial con acción DESPACHAR, unido al requerimiento del almacén; devuelve código, unidad,
  fecha y usuario. El nombre del usuario lo resuelve el adaptador con `consultar_usuarios`
  (identity).
- **Rationale**: el historial ya tiene usuario, órgano y fecha (AC08); el despacho es un hecho del
  requerimiento. Inventario solo tiene movimientos por ítem.
- **Alternatives considered**: agrupar `movimiento` por `requerimiento_id` (Reportes necesitaría la
  unidad, que es de requests).

## R5. Índices (principio VIII, EQ-04)

- **Decision**: en la migración 0006:
  `ix_historial_usuario_accion (usuario_id, accion, requerimiento_id)` para "respondidas" e
  `ix_historial_accion_ocurrido (accion, ocurrido_en DESC)` para los despachos recientes. Las
  APROBADA por despachar usan el índice existente `ix_requerimiento_bandeja_almacen`.
- **Rationale**: las dos consultas nuevas filtran por esas columnas; el resto ya tiene índice desde
  0004.

## R6. Rol ADMINISTRADOR en PostgreSQL

- **Decision**: la migración 0006 ejecuta `ALTER TYPE rol ADD VALUE IF NOT EXISTS 'ADMINISTRADOR'`
  en un bloque autocommit (Alembic `autocommit_block`). `filtro_visibilidad` ya devuelve "ninguno"
  para un rol no listado, así que el administrador no ve solicitudes sin cambiar la política.
- **Rationale**: el enum `rol` es nativo; agregar un valor no puede ir en la misma transacción que
  su primer uso.

## R7. Gestión de ítems

- **Decision**: caso de uso `GestionarItems` en catalog con `registrar`, `editar` (nombre, unidad de
  medida, valor unitario) y `desactivar` (`activo = false`). El código y la categoría no se editan.
  Código repetido → 409 `CODIGO_DUPLICADO`. Cada operación registra un `EventoAuditoria` por
  `RegistroAuditoria` en la misma transacción y, tras el commit, invalida la caché del catálogo con
  `invalidar_cache.py` (memoria y Redis).
- **Rationale**: RF10 (parte de ítems), principio IX (no se borra), AC08, DV-11. Las solicitudes
  guardan cantidad e ítem; el valor unitario de una solicitud ya enviada queda fijado en su
  `monto_total`, así que editar el valor no cambia solicitudes pasadas.
- **Alternatives considered**: reactivar ítems (fuera del alcance aclarado; se declara no
  implementado).

## R8. Pantalla inicial por rol

- **Decision**: `logica/navegacion.ts` decide la ruta tras iniciar sesión: ALMACENERO → `/panel`,
  ADMINISTRADOR → `/items`, los demás → bandeja con `ResumenTarjetas` arriba. Tocar una tarjeta
  aplica el filtro `estado` de la bandeja ("esperan mi firma" = estado de su nivel). "Respondidas"
  es informativa (la bandeja no filtra por historial).
- **Rationale**: aclaración P5; sin rutas nuevas para los firmantes.

## R9. EQ-04 del panel

- **Decision**: `k6/eq04_panel.js` con 20 VU durante 5 minutos: 50 % panel del almacenero
  (almacenero.sinte y almacenero.smge) y 50 % resumen (firmantes). Umbral `p(95)<2000` y errores
  < 1 %. Evidencia en `evidencias/EQ-04/006-panel/`. La mezcla de `docs/` (`eq04_rendimiento.js`)
  no cambia.

---

# Segunda pasada (US4–US6, 2026-12-15)

## R10. Cómo mide y escala el autoescalador

- **Decision**: servicio en Python (biblioteca estándar) sobre la imagen `docker:27-cli`, que trae
  `docker` y el plugin `docker compose`. Cada `INTERVALO_SEGUNDOS` (15) ejecuta
  `docker stats --no-stream --format '{{json .}}'` filtrado por la etiqueta
  `com.docker.compose.service=api` del proyecto `sga` y promedia `CPUPerc`. Para escalar ejecuta
  `docker compose -p sga -f docker-compose.despliegue.yml up -d --no-build --no-deps --no-recreate
  --scale api=N api`, con la carpeta del proyecto montada **de solo lectura en la misma ruta** que en
  el servidor (`/opt/sga/tecnologia`), para que las rutas relativas y el `.env` se resuelvan igual.
- **CPU comparable**: la API recibe un límite de CPU (`deploy.resources.limits.cpus`,
  `API_CPUS`, 1.0 por defecto). **Corregido en la implementación**: `CPUPerc` es el porcentaje de
  un núcleo, no del límite; el autoescalador lo divide por el límite de cada réplica
  (`HostConfig.NanoCpus`), así 70 % significa lo mismo con 2 o con 4 réplicas.
- **Política** (`decidir`, pura): guarda las muestras de la ventana; sube si **todas** las muestras de
  la ventana de subida (60 s) superan el umbral alto; baja si todas las de la ventana de bajada
  (300 s) están bajo el umbral bajo; tras un cambio vacía el historial (enfriamiento natural). Un
  ciclo sin métricas no decide y se registra.
- **Rationale**: lo pidió la autora (`docker stats` y `docker compose up --scale`); la política
  pura cumple FR-036.
- **Alternatives considered**: la API de Docker con un SDK (más dependencias, mismo acceso); el
  modo swarm (fuera de `docs/`).

## R11. Proxy del socket con permisos mínimos (P6)

- **Decision**: `wollomatic/socket-proxy`, con listas permitidas por método y ruta (expresiones
  regulares):
  - `GET`: `_ping`, `version`, `info`, `containers/json`, `containers/{id}/json`,
    `containers/{id}/stats`, `networks`, `images`, `volumes` (lectura).
  - `POST`: `containers/create`, `containers/{id}/(start|stop|wait)`.
  - `DELETE`: `containers/{id}`.
  - Todo lo demás (exec, build, secrets, swarm, plugins, system, escritura en redes, imágenes y
    volúmenes) se rechaza con 403.
  El proxy monta el socket y está solo en una red interna `red_docker` (`internal: true`) compartida
  únicamente con el autoescalador, que usa `DOCKER_HOST=tcp://proxy-docker:2375`. Ninguno publica
  puertos ni está en la red de la API.
- **Rationale**: `tecnativa/docker-socket-proxy` no sirve: su `POST=1` habilita la escritura en todas
  las secciones permitidas, así que no puede dejar redes, imágenes y volúmenes en solo lectura y a la
  vez crear contenedores.
- **Riesgo y salida (constitución v1.8.0)**: `docker compose` puede llamar a rutas no listadas (por
  ejemplo, versiones distintas de la API o `events`). La tarea de verificación ejecuta un
  `--scale` real en el entorno local a través del proxy y ajusta la lista con lo que registre el
  proxy (solo agregando lectura). Si exige escritura fuera de contenedores, se pasa a la opción B
  (socket montado en el autoescalador con `network_mode: none`) y se registra en la constitución y en
  este plan.
- **Nota**: `network_mode: none` y la red interna son excluyentes: en la opción B el autoescalador
  habla con el socket local, no por TCP.

## R12. Log de decisiones

- **Decision**: JSON Lines en el volumen `registro_autoescalador`
  (`/var/log/autoescalador/decisiones.jsonl`) y la misma línea en la salida estándar. Campos:
  `fecha` (ISO 8601 con zona), `cpu_promedio`, `cpu_por_replica`, `replicas_antes`,
  `replicas_despues`, `accion` (`SUBIR`, `BAJAR`, `MANTENER_EN_MAXIMO`, `MANTENER_EN_MINIMO`,
  `SIN_METRICAS`, `ERROR_ESCALADO`, `LATIDO`), `motivo`. Solo se escriben los ciclos con decisión o anomalía,
  más un latido cada 5 minutos con el CPU medido.
- **Rationale**: FR-025; el script de evidencia arma la línea de tiempo de réplicas desde este log.

## R13. Falla del autoescalador (FR-026)

- **Decision**: la API no depende del autoescalador (`depends_on` solo del autoescalador al proxy).
  `restart: unless-stopped` en ambos. Si `docker compose` falla, se registra `ERROR_ESCALADO` y se
  reintenta en el ciclo siguiente; nunca baja de las réplicas existentes por un error. Al arrancar,
  si hay menos réplicas que el mínimo, sube al mínimo.
- **Despliegue**: `desplegar.sh` deja de depender de `replicas: 2`: el despliegue usa
  `--scale api=${API_REPLICAS_MIN:-2}` en el `up`, y el autoescalador ajusta desde ahí.

## R14. `X-Instancia` (US5)

- **Decision**: middleware en `app/core/instancia.py` que agrega `X-Instancia: socket.gethostname()`
  (id corto del contenedor) a **toda** respuesta, incluidos los errores de los manejadores. Nginx no
  la oculta.
- **Rationale**: no expone la IP ni datos del servidor; el id del contenedor es aleatorio.

## R15. Nginx `upstream` con `resolve` (US5, C10)

- **Decision**: `nginx:1.28-alpine` (la rama estable con `resolve` en `upstream`, presente desde
  1.27.3) en `frontend/Dockerfile`. En `default.conf.template` (contexto `http`):
  `upstream api_sga { zone api_sga 64k; least_conn; server api:8000 resolve; }` con el `resolver
  127.0.0.11 valid=10s` existente. En `rutas.conf`, `proxy_pass http://api_sga;` (se quita la variable
  `$api_sga`), `proxy_next_upstream error timeout http_502 http_503;`,
  `proxy_next_upstream_tries 2;` y `proxy_next_upstream_timeout 5s;`. Nginx no reintenta POST, PATCH
  ni DELETE salvo con `non_idempotent`, que **no** se pone (FR-030).
- **Verificación**: tarea con `docker run --rm nginx:1.28-alpine nginx -v` y `nginx -t` sobre la
  configuración. Si `resolve` no está disponible, se vuelve a `proxy_pass` con variable (sin
  `least_conn` ni reintentos) y se documenta (FR-031); es también el segundo recorte de P8.

## R16. Caché de los contadores del resumen (US6, DV-11 v1.8.0)

- **Decision**: puerto `CacheContadores` en Reportes con dos adaptadores: `CacheContadoresRedis` y
  `SinCache`. Clave `sga:resumen:v1:g{generacion}:{usuario_id}` con TTL 30 s; el valor es solo el
  diccionario de contadores (enteros por estado y grupo). La invalidación hace `INCR
  sga:resumen:generacion` (O(1), invalida a todos los usuarios a la vez; las claves viejas vencen
  solas). Requerimientos define el puerto `AvisoCambios` y lo llama **después del commit** de enviar,
  firmar (incluida la aprobación automática), rechazar, despachar, firmar el acta y anular, antes de
  responder. Reportes lo implementa con su caso de uso `InvalidarResumen` y se conecta en
  `main.py`. Así no hay dependencia circular: Reportes lee de Requerimientos, y Requerimientos solo
  conoce su propio puerto (inversión de dependencias, principio V). Si Redis falla, se lee de PostgreSQL y se pausa la caché 30 s, como la
  del catálogo.
- **Rationale**: una firma cambia el resumen de varios usuarios (quien firmó, el siguiente nivel, el
  oficial); calcular exactamente a quiénes afecta es frágil. Invalidar todo es correcto y barato con
  TTL de 30 s.
- **Cliente compartido**: `crear_cliente` pasa de `catalog/infraestructura/cache_redis.py` a
  `app/core/redis_cliente.py` (Catálogo lo re-exporta), para que Reportes no dependa de la
  infraestructura de Catálogo.
- **Alternatives considered**: invalidar por usuario afectado (frágil); caché en memoria (descartada
  en P7).

## R17. Evidencia del autoescalado sin tocar producción

- **Decision**: `k6/eq09_autoescalado.js` con tramos: 2 min de calentamiento (10 VU), subida a 60 VU
  sostenida hasta 6 min, y bajada a 2 VU durante 16 min; reporta el p95 por tramo con etiquetas.
  `pruebas/autoescalado/linea-de-tiempo.sh` cruza el log del autoescalador con los tramos y escribe
  `evidencias/EQ-09/autoescalado/{linea-de-tiempo.csv,resumen.json,k6.json}`. Por la regla de la
  autora, la corrida se hace **primero en local** con `docker-compose.despliegue.yml` y un `.env` de
  prueba; la corrida contra producción solo con su confirmación.
