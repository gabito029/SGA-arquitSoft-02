# Solicitud de prueba en producción para la demostración del 16 de diciembre (007)

**REQ-2026-000006 es una solicitud de prueba**, creada a propósito para mostrar el aviso de pedido
inusual (HU16, RF15, ADR-014) en la demostración del 2026-12-16. No es un pedido real.

| Dato | Valor |
|---|---|
| Entorno | Producción (https://sga.bluescreen404.me), commit `ecfde5f` |
| Código | `REQ-2026-000006` (id `dac20ccc-bf54-4bff-bae9-8f08d7249b4b`) |
| Registrada y enviada por | `oficial.bim11` (BIM-11), el 2026-12-16 a las 17:16 UTC, por la API |
| Pedido | INT-003, botas de combate: 90 pares (S/ 19 800) |
| Justificación | Ninguna: la API de registro no tiene ese campo |
| Estado | `PENDIENTE_VB_UNIDAD`: nadie la firmó; queda para el visto bueno de `cmdte.bim11` |
| Modelo | `2026-12-16T17:08:04Z-n450` (450 líneas de historial) |

Fila creada en `aviso_inusual` al enviarla: variable CANTIDAD, referencia UNIDAD, pedido 90,
promedio 8,75, factor 10,29. Texto del aviso que ve el comandante en el detalle:

> Pide 10 veces más que el promedio de su unidad para este ítem (promedio: 9; pedido: 90).

Antes de crearla, producción tenía 5 solicitudes, 23 registros de auditoría, 21 de historial y 14
movimientos (respaldo `sga-20261216-170116Z-antes-de-007.dump`). Esta solicitud suma a esos
conteos.
