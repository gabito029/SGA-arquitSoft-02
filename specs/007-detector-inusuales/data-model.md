# Data Model: Detector de pedidos inusuales (007)

Migración `0007_detector_inusuales`. Las dos tablas son del módulo **Reglas** (ADR-001).

## 1. `historial_pedido`

Es la base del entrenamiento y de los promedios. No es una solicitud: no aparece en bandejas,
resúmenes, paneles ni auditoría (aclaración Q1).

| Columna | Tipo | Reglas |
|---|---|---|
| `id` | uuid PK | En los seeds es un id fijo (`id_fijo("historial", …)`), para que sean idempotentes |
| `unidad_id` | uuid FK → `organo.id` | Una unidad (`TipoOrgano.UNIDAD`) |
| `item_id` | uuid FK → `item.id` | |
| `cantidad` | integer | `CHECK (cantidad > 0)` |
| `monto` | numeric(14,2) | `CHECK (monto >= 0)`; es cantidad × valor unitario al pedir |
| `pedido_en` | timestamptz | |
| `origen` | text | `CHECK (origen IN ('SEMILLA','SOLICITUD'))` |
| `requerimiento_id` | uuid null | Solo con origen `SOLICITUD`. No es FK, para no acoplar el borrado |

**Índices**:
- `ix_historial_pedido_unidad_item (unidad_id, item_id)`, para los promedios por unidad e ítem.
- Unicidad parcial `(requerimiento_id, item_id) WHERE requerimiento_id IS NOT NULL`, para que
  reentrenar no duplique las líneas de las solicitudes reales.

**Volumen**: unas 450 filas de los seeds y luego una por cada línea aprobada. Crece despacio.

Las solicitudes reales aprobadas o despachadas se leen por el puerto `LecturaPedidosAprobados`
(Requerimientos) al reentrenar y se agregan con `origen = 'SOLICITUD'`. Las rechazadas y anuladas
no entran (aclaración Q3).

## 2. `aviso_inusual`

El resultado de evaluar una solicitud al enviarla (FR-008). Hay una fila por **línea marcada**. Si
la evaluación no marcó ninguna línea, se guarda una fila de cabecera con `item_id` nulo, para
distinguir "evaluada sin avisos" de "no evaluada".

| Columna | Tipo | Reglas |
|---|---|---|
| `id` | bigint identity PK | |
| `requerimiento_id` | uuid FK → `requerimiento.id` | |
| `item_id` | uuid FK → `item.id`, null | Nulo en la fila de cabecera "evaluada, sin avisos" |
| `cantidad` | integer null | Cantidad pedida del ítem |
| `pedido` | numeric(14,2) null | Lo pedido en la variable del motivo: unidades (`CANTIDAD`) o soles (`MONTO`); agregado en la implementación para no perder centavos al mostrar un motivo por monto |
| `promedio` | numeric(14,2) null | El promedio de referencia |
| `factor` | numeric(6,2) null | pedido ÷ promedio |
| `referencia` | text null | `CHECK (referencia IN ('UNIDAD','GENERAL'))` |
| `variable` | text null | `CHECK (variable IN ('CANTIDAD','MONTO'))`, según qué disparó el aviso |
| `motivo` | text null | El texto en lenguaje claro, ya armado |
| `modelo_version` | text | Por ejemplo `2026-12-15T21:00:00Z-n450` |
| `evaluado_en` | timestamptz default now() | |

**Índices**: `ix_aviso_inusual_requerimiento (requerimiento_id)`, que es lo único que consulta el
detalle.

**Invariantes**:
- Una solicitud se evalúa una sola vez, al enviarse. Nunca se actualiza; si el envío se repite, el
  409 ocurre antes.
- Un ítem solo tiene fila si el modelo lo marcó **y** su factor es ≥ 3.

## 3. Modelo serializado (volumen `modelos_ia`, `/datos/modelos/detector.joblib`)

Es un diccionario joblib con:
- `formato: 1`;
- `sklearn: "<versión>"`;
- `version: str`, `entrenado_en: datetime`, `lineas: int`;
- `modelo: IsolationForest`;
- `promedios: {(unidad_id, item_id): (cantidad_media, monto_medio, n)}`;
- `generales: {item_id: (cantidad_media, monto_medio, n)}`;
- `parametros: {factor_minimo, minimo_pedidos_unidad, minimo_lineas}`.

Si el formato o la versión de scikit-learn no coinciden, se trata como **sin modelo** (research R6).

## 4. Entidades de dominio (`rules/dominio/deteccion.py`, puras)

- `LineaPedido(unidad_id, item_id, cantidad, monto)`.
- `Referencia(promedio_cantidad, promedio_monto, n, ambito: UNIDAD | GENERAL)`.
- `Motivo(item_id, variable, factor, promedio, pedido, referencia, texto)`.
- `EvaluacionInusual(modelo_version, motivos: list[Motivo])`. Si la lista está vacía, es una
  evaluación sin avisos.

## 5. Configuración (`app/core/config.py`)

| Variable | Valor por defecto | Uso |
|---|---|---|
| `DETECTOR_ACTIVO` | `true` | Apagado, usa `DetectorNulo` |
| `MODELOS_DIR` | `/datos/modelos` | Carpeta del volumen |
| `DETECTOR_FACTOR_MINIMO` | `3` | FR-004 |
| `DETECTOR_MINIMO_PEDIDOS_UNIDAD` | `5` | FR-006 |
| `DETECTOR_MINIMO_LINEAS` | `200` | FR-007 |
