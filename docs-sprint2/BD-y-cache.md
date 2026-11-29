# Análisis de la base de datos y de la caché del SGA

Sprint 2, actividad 5: "Analizar el comportamiento de la base de datos y la estrategia de caché".
Este análisis se hizo en el incremento 003 (2026-11-29) sobre Docker Compose en un solo equipo
(Windows 11, 16 núcleos lógicos), con PostgreSQL 16, Redis 7 y k6 en la misma máquina. `docs/` no
se modifica. Las decisiones que se apartan del C4 están registradas en la constitución (Redis:
DV-11, v1.4.0).

| Fuente | Qué contiene |
|---|---|
| [`explain-consultas-criticas.txt`](../evidencias/EQ-04/explain-003/explain-consultas-criticas.txt) | `EXPLAIN (ANALYZE, BUFFERS)` de las consultas críticas, con y sin los índices de 0004 |
| [`analisis-bd-cache-003.json`](../evidencias/EQ-04/analisis-bd-cache-003.json) | k6 y `pg_stat_database` de cada corrida, y los aciertos de Redis |
| [`analisis-bd-cache-003-antes-memoria-peticion.json`](../evidencias/EQ-04/analisis-bd-cache-003-antes-memoria-peticion.json) | La primera corrida con Redis, antes de la corrección de la sección 4.4 |
| Resúmenes de k6 | [Redis](../evidencias/EQ-04/k6-resumen-003-redis.json) · [memoria](../evidencias/EQ-04/k6-resumen-003-memoria.json) · [sin caché](../evidencias/EQ-04/k6-resumen-003-sin-cache.json) · [EQ-09 con Redis](../evidencias/EQ-09/k6-eq09-003-2-instancias-redis.json) |
| Scripts para reproducirlo | [`explain-consultas-criticas.sh`](../tecnologia/pruebas/sql/explain-consultas-criticas.sh) · [`medir-eq04-003.sh`](../tecnologia/pruebas/k6/medir-eq04-003.sh) |

---

## 1. Consultas críticas y sus planes de ejecución

El script corre en **una sola transacción que termina en `ROLLBACK`**. Agrega 10 000 solicitudes
ficticias de BIM-11 (11 168 en total), mide con los índices actuales, elimina los tres índices de
la migración `0004` dentro de la misma transacción y vuelve a medir. La base queda como estaba. Las
consultas son el SQL equivalente al que genera SQLAlchemy en los repositorios.

| # | Consulta (quién la usa) | Antes de 0004 | Después de 0004 | Mejora |
|---|---|---|---|---|
| 1 | Bandeja de la unidad, página 1: `WHERE unidad_id = … ORDER BY creado_en DESC, id LIMIT 20` (oficial, comandante) | Seq Scan de 11 168 filas + top-N heapsort: **5,75 ms** | Index Scan `ix_requerimiento_unidad_creado`, lee 20 filas: **0,51 ms** | 11 veces |
| 2 | Bandeja de la División sin borradores, página 1 (jefe de logística) | Seq Scan + sort: **5,37 ms** | Index Scan `ix_requerimiento_gran_unidad_creado`: **0,67 ms** | 8 veces |
| 3 | Bandeja del almacén, página 50 (`OFFSET 980`) | Seq Scan + sort (351 kB): **8,45 ms** | Index Scan `ix_requerimiento_almacen_creado`, 1 000 filas: **0,75 ms** | 11 veces |
| 4 | Total de la bandeja (`count(*)` para la paginación) | Seq Scan: 4,72 ms | Seq Scan: 3,79 ms | — (ver abajo) |
| 5 | Detalle: la solicitud, sus ítems y su línea de tiempo | — | Index Scan por clave primaria y por `ix_historial_requerimiento_linea_tiempo`: 0,05 + 0,03 + 0,14 ms | ya indexada desde 001 |
| 6 | Catálogo: ítems activos de una categoría (lo que se cachea) | — | Index Scan `ix_item_categoria_activos`: 0,18 ms | ya indexada desde 001 |
| 7 | Stock del almacén (pantalla de stock) | — | Bitmap Index Scan `pk_stock`: 0,25 ms | ya indexada |
| 8 | Stock al despachar: `SELECT … FOR UPDATE` de una fila | — | Index Scan `pk_stock`: 0,06 ms | ya indexada |

**Lectura de los resultados**

- Sin los índices de `0004`, el costo de la bandeja crece de forma lineal con la tabla, porque
  PostgreSQL recorre y ordena todas las solicitudes del órgano para devolver 20. Con los índices
  `(órgano, creado_en DESC, id)` lee solo las 20 filas de la página, en el orden del índice, sin
  ordenar. El orden incluye `id` porque la API desempata por `id`, y el índice lo cubre.
- Los índices de 001 `(órgano, estado, creado_en DESC)` siguen sirviendo cuando se filtra por estado.
- **Pendiente: el `count(*)` del total** sigue haciendo un Seq Scan. Aquí todas las filas son de
  una sola unidad, así que contarlas exige leerlas todas; con muchas unidades usaría el índice. Si
  la tabla crece, la salida es la paginación por cursor sin total exacto (sección 5).
- La prueba `tests/integracion/test_indices_bandeja.py` verifica en el CI que la consulta real de la
  API no hace Seq Scan con 10 000 solicitudes (SC-006).

---

## 2. Pool de conexiones, transacciones y bloqueos (ADR-003)

### Pool de conexiones

- SQLAlchemy con `DB_POOL_SIZE=10` y `DB_MAX_OVERFLOW=10` por instancia (configurables desde 003),
  `pool_pre_ping=True` (descarta conexiones caídas) y `pool_recycle=1800` (renueva cada 30 min).
- Regla: `instancias × (pool + overflow) ≤ max_connections (100) − 10 reservadas`. Con los valores
  por defecto caben 4 instancias. Para EQ-09 (2 instancias) sobra margen. Lo verifica
  `tests/unitarias/test_configuracion_003.py`.
- **Por qué**: cada contenedor corre un proceso uvicorn con un pool de hilos para los endpoints
  síncronos. Un pool de 10 conexiones cubre los hilos que llegan a la base a la vez, y el overflow
  absorbe los picos sin dejar a PostgreSQL sin conexiones.

### Transacciones: Unidad de Trabajo

- Cada caso de uso abre **una** transacción (`UnidadTrabajo`, patrón Unit of Work). El cambio de
  estado, la firma, el movimiento de stock, el historial y el registro de auditoría encadenado se
  confirman juntos o no se confirma nada (RN07, ADR-005).
- Las mediciones lo confirman: **~2 transacciones por petición** en todas las corridas (2,01 a
  2,02), sin importar la caché ni la carga: las Unidades de Trabajo no se fragmentan.

### Bloqueos

| Situación | Mecanismo | Por qué |
|---|---|---|
| Despacho | `SELECT cantidad FROM stock … FOR UPDATE` de cada fila, **en orden de `item_id`** | Dos despachos del mismo ítem no pueden dejar el stock negativo (EQ-03). El orden fijo evita interbloqueos entre despachos con varios ítems |
| Firma y envío | `SELECT … FROM requerimiento … FOR UPDATE` de la solicitud | Dos firmantes a la vez: uno firma (201) y el otro recibe 409 `ESTADO_CAMBIADO`; ningún nivel firma dos veces (RN01) |
| Registros firmados | Disparadores de la migración `0002` que rechazan `UPDATE` y `DELETE` en firmas, actas y movimientos | Inmutabilidad (RF06); la verificación de integridad (EQ-02) parte de que nada cambia |

El nivel de aislamiento es el de PostgreSQL por defecto (`READ COMMITTED`). Con `FOR UPDATE` sobre
la fila exacta no hace falta `SERIALIZABLE`, que obligaría a reintentar transacciones.

---

## 3. Estrategia de caché

### Qué se cachea

| Dato | Clave en Redis | Por qué |
|---|---|---|
| Ítems activos por categoría | `sga:catalogo:v1:items:<categoria>` | Lo pide cada formulario de registro; cambia solo con los seeds o una migración |
| Órganos | `sga:catalogo:v1:organo:<uuid>` | La bandeja y el detalle muestran la unidad y la Gran Unidad de cada fila |
| Almacén por categoría y por id | `sga:catalogo:v1:almacen_categoria:<cat>` · `…:almacen:<uuid>` | Se resuelve al registrar y al mostrar cada solicitud |

- **TTL: 300 s** (`SET … EX 300`). El catálogo casi no cambia, y 5 min acotan cualquier dato viejo.
- **Invalidación**: (1) vence sola por el TTL; (2) al terminar `seeds.cargar` se borran todas las
  claves `sga:catalogo:v1:*` con `SCAN` + `DEL` (nunca `KEYS`, que bloquea Redis); (3) a mano, con
  `python -m app.modules.catalog.infraestructura.invalidar_cache`. Con Redis, la invalidación se ve
  en todas las instancias a la vez (lo prueba `test_cache_redis_real.py`). La versión `v1` de la
  clave permite cambiar el formato sin leer entradas viejas.
- **Formato**: JSON con una etiqueta de tipo, nunca `pickle` (leer `pickle` de la red permitiría
  ejecutar código si Redis se comprometiera).
- **Si Redis falla**, la API lee de PostgreSQL, registra una advertencia y deja de usar Redis. Un
  hilo en segundo plano prueba `PING` cada 30 s y, cuando responde, reanuda. Medido: con Redis
  detenido la bandeja siguió en 200, y salvo la primera petición de cada instancia respondió en
  ~50 ms.
- **Cómo se elige**: `CACHE_BACKEND=redis` (Compose) o `memoria` (una caché por proceso, como en
  001 y 002); `CATALOGO_CACHE_ACTIVA=false` desactiva toda caché. El caso de uso solo conoce el
  protocolo `CacheCatalogo`, que cumplen `CacheTTL`, `CacheRedis` y `MemoriaDePeticion`.

### Qué NUNCA se cachea, y por qué

| Dato | Por qué no |
|---|---|
| **Solicitudes** (estado, ítems, bandeja) | Cambian en cada firma. Una bandeja cacheada mostraría a un firmante una solicitud que ya firmó otro y lo llevaría a un 409, o le escondería una pendiente. La regla "ningún nivel se omite ni firma dos veces" (RN01, RN02) exige leer el estado vigente |
| **Stock** | El despacho lo lee y lo descuenta con `FOR UPDATE` dentro de la transacción (ADR-003). Un stock cacheado permitiría aprobar despachos sobre un saldo que ya no existe, y rompería EQ-03 (stock = Σ movimientos) |
| **Firmas y PDF verificados** | La verificación (EQ-02) debe comparar la firma con los datos actuales de la base. Si se cacheara el resultado, una alteración posterior no se detectaría |
| **Sesiones y tokens** | La API no guarda estado de sesión (ADR-006, ADR-012); el JWT se valida en cada petición |
| **Respuestas HTTP en una CDN** | La API responde `Cache-Control: no-store` (salvo el catálogo, que usa `private, max-age=300`); los datos dependen del usuario y de su órgano (EQ-01) |
| **Ítems por id con su estado `activo`** | `items_por_id` se lee siempre de la base: un ítem desactivado no debe poder solicitarse |

---

## 4. Comparación medida con k6 (EQ-04)

Las tres configuraciones usan el mismo estímulo de EQ-04: 20 usuarios durante 5 min con 1 s de
pausa, con 60 % bandeja, 30 % detalle y 10 % registro. La base se reinicia antes de cada corrida,
una instancia de la API. "Filas obtenidas" es `tup_fetched` de `pg_stat_database` dividido por las
peticiones, y "bloques" es `blks_hit` dividido por las peticiones.

| Medida | Sin caché | Caché en memoria | Caché en Redis |
|---|---|---|---|
| **p95 global** | 687,3 ms | **33,0 ms** | **40,4 ms** |
| p95 bandeja | 863,2 ms | 27,2 ms | 35,7 ms |
| p95 detalle | 128,4 ms | 19,7 ms | 28,6 ms |
| p95 registro | 309,5 ms | 54,7 ms | 58,9 ms |
| Throughput | 16,9 req/s | 19,6 req/s | 19,5 req/s |
| Peticiones en 5 min | 5 089 | 5 907 | 5 888 |
| Errores | 0 % | 0 % | 0 % |
| Filas obtenidas en PostgreSQL por petición | 101,1 | 42,0 | 40,4 |
| Bloques leídos (memoria de PostgreSQL) por petición | 171 | 56 | 56 |
| Lecturas de disco en toda la corrida | 122 | 122 | 122 |
| Transacciones por petición | 2,02 | 2,02 | 2,02 |
| Tasa de aciertos de la caché | — | sin contadores (ver nota) | **99,97 %** (24 668 aciertos, 8 fallos) |

**EQ-09 con Redis** (40 usuarios, 2 instancias detrás de Nginx): p95 de **55,9 ms**, 38,9 req/s,
0 % de errores, 99,99 % de aciertos en Redis (49 267 aciertos y 7 fallos). Cumple la meta de
`docs/` (p95 < 2 s). En 001, con memoria y 2 instancias, el p95 fue de 48,2 ms. La diferencia es el
costo de ir a Redis, a cambio de que ambas instancias vean el mismo catálogo y la misma
invalidación.

### 4.1 Lectura

- **Cualquier caché divide por 2,5 las filas leídas y por 3 los bloques**, y baja el p95 de la
  bandeja de 863 ms a ~30 ms. Sin caché, cada fila de la bandeja consulta su unidad, su Gran Unidad
  y su almacén. Con caché esas lecturas salen de memoria.
- **Redis cuesta unos 7 ms de p95 más que la memoria** (40,4 frente a 33,0 ms): es un viaje de red
  por clave, más la decodificación. A cambio, todas las instancias comparten los datos y la
  invalidación, que es lo que justifica DV-11 (EQ-09).
- Con 20 VU y 1 s de pausa, el techo teórico es ~20 req/s. Con caché el sistema llega a ese techo
  (19,5 a 19,6); sin caché baja a 16,9 porque cada iteración dura más.
- PostgreSQL resuelve todo en memoria: 122 lecturas de disco por corrida, las mismas en las tres
  (las del arranque). La base no es el cuello de botella; el costo está en la cantidad de consultas
  por petición.
- **Nota sobre la caché en memoria**: `CacheTTL` no expone contadores de aciertos. Su efecto se ve
  en las filas obtenidas, que son las mismas que con Redis (42,0 frente a 40,4). La tasa de Redis
  sale de `INFO stats` (`keyspace_hits` y `keyspace_misses`), con los contadores reiniciados antes
  de cada corrida. Los 8 fallos son las primeras lecturas de cada clave.

### 4.2 Hallazgo: la primera medición con Redis no cumplía EQ-04

La primera corrida con Redis dio **p95 de 3 447 ms** y 7,2 req/s, peor que sin caché
([evidencia](../evidencias/EQ-04/analisis-bd-cache-003-antes-memoria-peticion.json)). Redis
registró 268 466 aciertos para 2 196 peticiones: **~122 lecturas a Redis por petición**. Al
contarlas por endpoint, una página de la bandeja hacía 80 lecturas, porque leía el mismo órgano y
el mismo almacén en cada una de sus 20 filas. Una lectura aislada costaba 0,27 ms (medido dentro
del contenedor). Con 20 usuarios a la vez el costo se multiplicó, probablemente porque los hilos de
un solo proceso Python compiten por el GIL en cada viaje de red y cada decodificación.

**Corrección** (commit `fix(catalogo): memoria por petición…`): `MemoriaDePeticion`, una memoria
que vive solo durante la petición y cumple el mismo protocolo, delante de la caché compartida. La
página de la bandeja pasó de **80 a 4 lecturas** a Redis, y el p95 de **3 447 a 40,4 ms**. Como no
guarda nada entre peticiones, la invalidación compartida sigue viéndose en la petición siguiente.

---

## 5. Estrategia de crecimiento

El detalle, con los disparadores de cada medida, está en
[`estrategia-crecimiento-bd.md`](../tecnologia/backend/estrategia-crecimiento-bd.md). En resumen:

| Medida | Estado | Disparador | Restricción de `docs/` |
|---|---|---|---|
| Índices de la bandeja `(órgano, creado_en DESC, id)` | ✅ 003 (migración `0004`) | Seq Scan medido en 001 | Solo índices, ningún dato cambia |
| `CREATE INDEX CONCURRENTLY` para índices nuevos en producción | Propuesta | Tabla grande en uso | Migración fuera de transacción |
| Paginación por cursor `(creado_en, id) < (…)` y total estimado | Propuesta | Bandejas de más de ~100 páginas, o `count(*)` lento | Usa los mismos índices de 0004 |
| Más instancias de la API ajustando el pool; PgBouncer | Pool ✅; PgBouncer propuesto | Más de ~8 instancias | PgBouncer sería un contenedor nuevo y requiere una enmienda |
| **Particionado del historial** (`historial_requerimiento`, `registro_auditoria`, `movimiento`) por rango de fecha, una partición por año | Propuesta | ~10 millones de filas o mantenimiento fuera de la ventana | Los disparadores de inmutabilidad se heredan (RF06); la cadena de auditoría no depende de la ubicación física (ADR-005); todo sigue en una transacción (RN07); `stock` no se particiona (ADR-003) |
| **Réplicas de lectura** (replicación en streaming) | Propuesta | CPU de la primaria por encima del 70 % de forma sostenida | Solo consultas y reportes. Firmas, despachos, stock y "lo que el usuario acaba de escribir" siempre en la primaria (ADR-003, EQ-03) |
| Caché compartida del catálogo | ✅ 003 (Redis, DV-11) | Varias instancias (EQ-09) | Solo catálogo; nunca solicitudes, stock ni firmas (sección 3) |

Orden recomendado si el sistema crece: medir (`pg_stat_statements`, `EXPLAIN`), luego índice o
cursor, después más instancias, réplica para reportes y, al final, particionado.
