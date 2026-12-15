# Data Model: Paneles y administrador general (006)

Solo se listan los cambios respecto de 005. Migración: `0006_reportes_umbral_administrador`.

## 1. Cambios de esquema

| Tabla / tipo | Cambio | Regla |
|---|---|---|
| tipo `rol` | + valor `ADMINISTRADOR` | `ALTER TYPE ... ADD VALUE` en bloque autocommit (research R6) |
| `stock` | + `umbral INTEGER NOT NULL DEFAULT 0` | `CHECK (umbral >= 0)`; alerta si `cantidad < umbral` |
| `historial_requerimiento` | + índice `ix_historial_usuario_accion (usuario_id, accion, requerimiento_id)` | "Respondidas" (R3) |
| `historial_requerimiento` | + índice `ix_historial_accion_ocurrido (accion, ocurrido_en DESC)` | Despachos recientes (R4) |
| `item` | sin cambio de esquema (`activo` ya existe) | Desactivar = `activo = false`; nunca se borra |

`downgrade`: quita los índices y la columna `umbral`; el valor del enum no se puede quitar en
PostgreSQL y queda documentado.

## 2. Datos de prueba (seed, idempotente)

| Dato | Valor |
|---|---|
| Órgano | `DITELE`, "Dirección de Telemática y Estadística", tipo SERVICIO, sin padre |
| Usuario | `admin`, "Administrador general", rol ADMINISTRADOR, órgano DITELE, sin almacén; contraseña de demo por variable de entorno |
| Umbrales | Un umbral por cada fila de `stock`; al menos un producto por almacén con `cantidad < umbral` y uno con `cantidad = umbral` (caso borde) |

Los usuarios y umbrales ya cargados no se duplican (`INSERT ... ON CONFLICT DO NOTHING` y
actualización del umbral solo si es 0).

## 3. Vistas de Reportes (sin tabla, solo lectura)

### PanelAlmacen

| Campo | Origen (caso de uso) |
|---|---|
| `almacen` (id, código, nombre) | catalog `ConsultarCatalogo` |
| `stock[]`: ítem (código, nombre, unidad), cantidad, umbral, `bajo_umbral` | inventory `stock_con_umbral(almacen_id)` + catalog |
| `alertas[]`: los de `stock` con `cantidad < umbral` | regla pura de Reportes |
| `por_despachar[]`: id, código, unidad, monto, fecha de aprobación (`actualizado_en`, que en APROBADA es el momento de la aprobación) | requests `bandeja(actor, estado=APROBADA)`, todas las páginas |
| `despachos_recientes[]` (máx. 10): id, código, unidad, fecha, despachado por | requests `despachos_recientes(almacen_id, 10)` + identity |

### ResumenSolicitudes

| Campo | Regla |
|---|---|
| `esperan_mi_firma` | `totales_por_estado[estado_de_mi_nivel]` (R3); 0 si el rol no firma |
| `respondidas` = `firmadas` + `rechazadas` | historial con `usuario_id = yo` (FIRMAR/FIRMAR_ACTA, RECHAZAR), solo solicitudes visibles |
| `totales_por_estado` | conteo agrupado sobre todas las visibles (mismo filtro que la bandeja) |
| `estado_de_mi_nivel` | COMANDANTE_UNIDAD → PENDIENTE_VB_UNIDAD; JEFE_LOGISTICA_GU → PENDIENTE_CONFORMIDAD; JEFE_LOGISTICA_COLOGE → PENDIENTE_AUTORIZACION_COLOGE; JEFE_ALMACEN → PENDIENTE_APROBACION; OFICIAL_LOGISTICA → EN_TRANSITO |

Roles con resumen: los cinco anteriores. ALMACENERO, AUDITOR y ADMINISTRADOR reciben 403.

## 4. Ítem (gestión del administrador)

| Campo | Alta | Edición | Validación |
|---|---|---|---|
| `codigo` | obligatorio | no editable | único (409 `CODIGO_DUPLICADO`), 3–20 caracteres `[A-Z0-9-]` (como `INT-001`) |
| `nombre` | obligatorio | sí | 3–120 caracteres |
| `categoria` | obligatorio | no editable | INTENDENCIA o MATERIAL_GUERRA |
| `unidad_medida` | obligatorio | sí | 1–20 caracteres |
| `valor_unitario` | obligatorio | sí | decimal ≥ 0, 2 decimales |
| `activo` | `true` | solo por "desactivar" | sin reactivación en 006 |

Auditoría (`EventoAuditoria`, entidad `item`): `CATALOGO.ITEM_REGISTRAR`, `CATALOGO.ITEM_EDITAR`,
`CATALOGO.ITEM_DESACTIVAR`, con usuario, órgano, fecha y los
valores nuevos, en la misma transacción.

## 5. ContadoresResumen: contadores cacheados del resumen (US6, DV-11 v1.8.0)

| Campo | Valor |
|---|---|
| `clave` | `sga:resumen:v1:g{generacion}:{usuario_id}` |
| `valor` | JSON con **solo enteros**: `esperan_mi_firma`, `firmadas`, `rechazadas`, `totales_por_estado` (estado → entero) |
| `vencimiento` | 30 s (`RESUMEN_CACHE_SEGUNDOS`, entre 30 y 60) |
| `generacion` | `sga:resumen:generacion` (entero; `INCR` en cada invalidación) |
| Prohibido | códigos, ids o datos de solicitudes, firmas o stock (DV-11) |

`estado_de_mi_nivel` y `total` se calculan al responder, no se guardan.

## 6. Decisión: decisión del autoescalador (US4, log JSON Lines)

| Campo | Tipo | Regla |
|---|---|---|
| `fecha` | texto ISO 8601 con zona | momento de la decisión |
| `accion` | enum | `SUBIR`, `BAJAR`, `MANTENER_EN_MAXIMO`, `MANTENER_EN_MINIMO`, `SIN_METRICAS`, `ERROR_ESCALADO`, `LATIDO` |
| `cpu_promedio` | decimal (1 decimal) o nulo | promedio de `cpu_por_replica`; nulo si `SIN_METRICAS` |
| `cpu_por_replica` | objeto nombre → decimal | réplicas medidas en el ciclo |
| `replicas_antes` / `replicas_despues` | entero | `MIN ≤ valor ≤ MAX`; iguales salvo en `SUBIR`/`BAJAR` |
| `motivo` | texto | p. ej. "CPU > 70 % durante 60 s" |

## 7. Política: política del autoescalador (variables de entorno)

| Variable | Defecto | Validación |
|---|---|---|
| `AUTOESCALADO_ACTIVO` | `true` | booleano; `false` solo registra un latido |
| `INTERVALO_SEGUNDOS` | 15 | entero ≥ 5 |
| `UMBRAL_SUBIDA` / `UMBRAL_BAJADA` | 70 / 30 | 0 < bajada < subida ≤ 100 |
| `VENTANA_SUBIDA_SEGUNDOS` / `VENTANA_BAJADA_SEGUNDOS` | 60 / 300 | múltiplos del intervalo, ≥ intervalo |
| `REPLICAS_MIN` / `REPLICAS_MAX` | 2 / 4 | 1 ≤ min ≤ max |
| `PROYECTO_DIR`, `PROYECTO_NOMBRE`, `COMPOSE_ARCHIVO` | `/opt/sga/tecnologia`, `sga`, `docker-compose.despliegue.yml` | la carpeta se monta de solo lectura en la misma ruta |

Una configuración inválida detiene el autoescalador con un error claro (la API sigue igual).
