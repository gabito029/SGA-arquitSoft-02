# Data Model: Calidad final para el despliegue (003)

Este incremento **no crea tablas ni cambia datos de negocio**. Agrega índices y una caché
desechable.

## 1. Índices de la bandeja (migración `0004_indices_bandeja`)

| Índice | Tabla | Columnas | Consulta que sirve |
|---|---|---|---|
| `ix_requerimiento_unidad_creado` | `requerimiento` | `unidad_id, creado_en DESC, id` | Bandeja de la unidad sin filtro de estado, ordenada por fecha (`ORDER BY creado_en DESC, id LIMIT 20`) |
| `ix_requerimiento_gran_unidad_creado` | `requerimiento` | `gran_unidad_id, creado_en DESC, id` | Bandeja de la División/Brigada |
| `ix_requerimiento_almacen_creado` | `requerimiento` | `almacen_id, creado_en DESC, id` | Bandeja del almacén |

- Se conservan los índices de 001 `(…, estado, creado_en DESC)` para el filtro por estado.
- Reversible: `downgrade` elimina solo estos tres índices. Ningún dato cambia (RF06, RN07).
- Los mismos `Index` se declaran en `RequerimientoModelo.__table_args__` para que el modelo y la
  migración coincidan.

## 2. Entrada de la caché del catálogo (Redis)

| Campo | Valor |
|---|---|
| Clave | `sga:catalogo:v1:<tipo>:<argumento>`; `<tipo>` ∈ `items`, `organo`, `almacen_categoria`, `almacen`; `<argumento>` = categoría, UUID o `*` (todas las categorías) |
| Valor | JSON: `{"t": "lista", "v": [...]}`, `{"t": "Item", ...}`, `{"t": "Organo", ...}`, `{"t": "Almacen", ...}` o `{"t": "nulo"}`; UUID y `Decimal` como texto, enumeraciones por su valor |
| Vida | 300 s (`SEGUNDOS_CACHE`), con `EX` |
| Invalidación | todas las claves `sga:catalogo:v1:*` al cargar los seeds y con la orden manual; una clave con `invalidar(clave)` |
| Restricción | solo datos del catálogo; nunca sesiones, solicitudes, firmas ni stock (FR-010) |

La caché en memoria (`CacheTTL`) guarda los mismos valores como objetos, con las claves como
tuplas (`("items", categoria)`); `CacheRedis` traduce esas tuplas a la clave de texto.

## 3. Reportes de evidencia

| Carpeta | Contenido |
|---|---|
| `evidencias/EQ-04/` | `k6-resumen-003-redis.json`, `k6-resumen-003-memoria.json`, `k6-resumen-003-sin-cache.json` |
| `evidencias/EQ-09/` | `k6-eq09-003-2-instancias-redis.json` |
| `evidencias/EQ-05/` | `login`, `nueva-solicitud` y `bandeja` en `.report.html` y `.report.json`; `resumen-eq05.json` |
| `evidencias/E2E/` | `resultado-e2e.txt` (salida de Playwright) y `reporte/` (HTML) |
