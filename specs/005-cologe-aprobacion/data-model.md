# Data model: incremento 005 (migración 0005)

| Enum | Valor nuevo |
|---|---|
| `rol` | `JEFE_LOGISTICA_COLOGE` |
| `nivel_firma` | `AUTORIZACION_COLOGE` |
| `accion_historial` | `APROBACION_AUTOMATICA` |

- `estado_requerimiento` no cambia: `PENDIENTE_AUTORIZACION_COLOGE` existe desde 0001.
- `historial_requerimiento`: el motivo también es obligatorio en `APROBACION_AUTOMATICA`.
- `accion_historial.ENVIO_BLOQUEADO` se conserva para las entradas antiguas; ya no se genera.
- Seed: `jlog.cologe`, "Jefe de logística del COLOGE", rol `JEFE_LOGISTICA_COLOGE`, órgano COLOGE.

## Transiciones nuevas

| Desde | Acción | Condición | Hasta |
|---|---|---|---|
| PENDIENTE_CONFORMIDAD | firma CONFORMIDAD_GU | material de guerra o monto ≥ `UMBRAL_MONTO_ALTO` | PENDIENTE_AUTORIZACION_COLOGE |
| PENDIENTE_CONFORMIDAD | firma CONFORMIDAD_GU | no va al COLOGE, es intendencia y monto ≤ `UMBRAL_APROBACION_AUTOMATICA` | APROBADA |
| PENDIENTE_CONFORMIDAD | firma CONFORMIDAD_GU | los demás casos | PENDIENTE_APROBACION |
| PENDIENTE_AUTORIZACION_COLOGE | firma AUTORIZACION_COLOGE | — | PENDIENTE_APROBACION |
| PENDIENTE_AUTORIZACION_COLOGE | rechazo con motivo | — | RECHAZADA |

## Configuración

| Variable | Por defecto | Regla |
|---|---|---|
| `UMBRAL_MONTO_ALTO` | 50000 | RN03 |
| `UMBRAL_APROBACION_AUTOMATICA` | 500 | RN04 |
