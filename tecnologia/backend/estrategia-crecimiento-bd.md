# Estrategia de crecimiento de la base de datos del SGA

Incremento 003 (FR-013). Este documento **propone** cómo crecer y fija cuándo aplicar cada medida.
No modifica `docs/`. Todo cambio debe respetar ADR-003 (PostgreSQL con transacciones y bloqueo del
stock), ADR-005 (auditoría encadenada), RF06 (los movimientos no se modifican) y RN07 (la
auditoría se escribe en la misma transacción que el cambio). Lo implementado hoy está marcado con
✅; lo demás es una propuesta con su disparador.

## 1. Situación medida

- Evidencia de 001 (`evidencias/EQ-04/analisis-bd-cache-001.json`): el 99,99 % de las lecturas se
  resuelve en la memoria de PostgreSQL y la CPU de la base estuvo entre 11 % y 37 % con 2 000 VU.
  El cuello de botella fue la CPU de la API, no la base.
- El único problema de crecimiento observado: la bandeja sin filtro de estado hacía `Seq Scan`
  sobre `requerimiento`, con un costo que crecía de forma lineal con la tabla (de 1 644 a 10 540
  filas recorridas por petición).

## 2. Índices

| Índice | Columnas | Consulta | Estado |
|---|---|---|---|
| `ix_requerimiento_bandeja_unidad` (y `_gran_unidad`, `_almacen`) | `(órgano, estado, creado_en DESC)` | Bandeja filtrada por estado | ✅ 001 |
| `ix_requerimiento_unidad_creado` | `(unidad_id, creado_en DESC, id)` | Bandeja de la unidad sin filtro, primera página | ✅ 003 (migración `0004`) |
| `ix_requerimiento_gran_unidad_creado` | `(gran_unidad_id, creado_en DESC, id)` | Bandeja de la División/Brigada | ✅ 003 |
| `ix_requerimiento_almacen_creado` | `(almacen_id, creado_en DESC, id)` | Bandeja del almacén | ✅ 003 |
| `ix_historial_requerimiento_linea_tiempo` | `(requerimiento_id, ocurrido_en)` | Línea de tiempo | ✅ 001 |
| `ix_movimiento_almacen_id_item_id` | `(almacen_id, item_id)` | Stock y Σ movimientos (EQ-03) | ✅ 001 |

Comprobación: `tests/integracion/test_indices_bandeja.py` inserta 10 000 solicitudes de una unidad
y verifica con `EXPLAIN` que la consulta real de la bandeja usa `ix_requerimiento_unidad_creado`
y no recorre la tabla (SC-006).

**Reglas para índices nuevos**

- Solo con una consulta medida que lo necesite (`EXPLAIN (ANALYZE, BUFFERS)` y
  `pg_stat_user_tables.seq_scan`); cada índice encarece las escrituras de las firmas y despachos.
- En producción, con la tabla en uso, se crean con `CREATE INDEX CONCURRENTLY` en una migración
  marcada fuera de transacción (`with op.get_context().autocommit_block():`), para no bloquear las
  escrituras. Con el volumen del proyecto (miles de filas) la migración `0004` usa el
  `CREATE INDEX` normal.
- Paginación por desplazamiento (`OFFSET`) hoy; si las bandejas superan ~100 páginas, pasar a
  paginación por cursor (`WHERE (creado_en, id) < (:ultimo_creado, :ultimo_id)`), que usa los
  mismos índices sin recorrer las filas saltadas.

## 3. Pool de conexiones

✅ Configurable en 003 con `DB_POOL_SIZE` (10) y `DB_MAX_OVERFLOW` (10), con `pool_pre_ping` y
`pool_recycle=1800`. Cada contenedor de la API corre un proceso uvicorn.

Regla de dimensionamiento:

```
instancias × (DB_POOL_SIZE + DB_MAX_OVERFLOW) ≤ max_connections − 10 reservadas
```

Con `max_connections = 100` (valor por defecto de `postgres:16`) caben 4 instancias con los valores
por defecto (80 conexiones). Para 2 instancias (EQ-09) sobra margen; para 6 u 8 instancias, bajar
a `DB_POOL_SIZE=5` y `DB_MAX_OVERFLOW=5`, o subir `max_connections` (cada conexión usa unos 10 MB
de memoria en PostgreSQL). La prueba `tests/unitarias/test_configuracion_003.py` verifica que los
valores por defecto admiten 2 instancias (FR-012).

**Disparador de PgBouncer**: si hacen falta más de ~8 instancias o varios workers por contenedor,
agregar PgBouncer en modo `transaction` delante de PostgreSQL. Sería un contenedor nuevo, es
decir, una desviación del C4 nivel 2 que requiere una enmienda de la constitución, como Redis
(DV-11).

## 4. Particionado del historial y de los movimientos

**Disparador**: `historial_requerimiento`, `registro_auditoria` o `movimiento` superan ~10 millones
de filas, o el mantenimiento (`VACUUM`, copias de seguridad) deja de caber en la ventana nocturna.
Con el uso estimado (decenas de unidades, cientos de solicitudes al mes) eso tardaría años.

**Propuesta**: particionado declarativo por **rango de fecha** (`ocurrido_en` o `creado_en`), una
partición por año, creada con anticipación por una migración.

| Restricción de `docs/` | Cómo se respeta |
|---|---|
| RF06 / inmutabilidad (migración `0002`) | Los disparadores que rechazan `UPDATE` y `DELETE` se definen en la tabla particionada y se heredan en cada partición. Nunca se borra una partición antigua: se puede mover a un tablespace más barato, pero sigue consultable |
| ADR-005 (cadena de auditoría) | La cadena enlaza cada registro con la huella del anterior, no con su ubicación física: el particionado no la cambia. La verificación recorre las particiones en orden de fecha |
| RN07 (misma transacción) | Las particiones son tablas de la misma base: el cambio de estado y su registro siguen en una sola transacción |
| ADR-003 (stock con bloqueo) | `stock` **no** se particiona: es una fila por almacén e ítem y se bloquea con `SELECT … FOR UPDATE` |
| Línea de tiempo | La clave primaria de una tabla particionada debe incluir la fecha: `(id, ocurrido_en)`. El índice `(requerimiento_id, ocurrido_en)` se crea en cada partición |

## 5. Réplicas de lectura

**Disparador**: la CPU de la base primaria pasa de forma sostenida el 70 % en horas de uso, o los
reportes de la Inspectoría (consultas largas) afectan a las firmas. Hoy está entre 11 % y 37 %
con 2 000 VU, así que no hace falta.

**Propuesta**: réplica con replicación en streaming de PostgreSQL y una segunda URL
(`DATABASE_URL_LECTURA`). Solo la usarían consultas que toleran unos segundos de retraso:

| Puede ir a la réplica | Siempre en la primaria |
|---|---|
| Listados de la bandeja del auditor y reportes | Firmar, rechazar, despachar y firmar el acta (escrituras con bloqueo, ADR-003) |
| Historial y verificación de un acta ya cerrada | Leer el stock antes de despachar (debe ser el dato confirmado, EQ-03) |
| Exportaciones | Lo que el usuario acaba de escribir (leer lo propio justo después de firmar) |

El patrón Repository facilita el cambio: un repositorio de solo lectura apuntaría a la réplica sin
tocar los casos de uso. Sería otro contenedor y, por tanto, una desviación del C4 nivel 2 que
requiere una enmienda.

## 6. Caché

✅ 003: Redis comparte el catálogo entre instancias (DV-11), con un tiempo de vida de 300 s,
invalidación al cargar los seeds y una orden manual. **No** se cachean solicitudes, firmas ni
stock: la consistencia del inventario (AC03) exige leerlos de la base dentro de la transacción.

## 7. Orden recomendado si el sistema crece

1. Medir: `pg_stat_statements`, `EXPLAIN (ANALYZE, BUFFERS)` y la CPU de la base.
2. Índice o paginación por cursor para la consulta que lo necesite.
3. Más instancias de la API ajustando el pool (§3); PgBouncer si no alcanza.
4. Réplica de lectura para reportes (§5).
5. Particionado del historial y de los movimientos (§4).
