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
