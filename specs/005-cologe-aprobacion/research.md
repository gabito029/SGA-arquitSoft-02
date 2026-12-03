# Research: incremento 005

## 1. Dónde y cuándo se decide el camino

- **Decisión**: en `FirmarRequerimiento`, al aprobar el nivel CONFORMIDAD_GU, con
  `ReglaAprobacion.decidir(categoria, monto_total)`. La entidad recibe el camino y cambia de estado.
- **Motivo**: es donde lo pone el diagrama de `docs/`; el dominio no lee la configuración.
- **Descartado**: decidir al enviar y guardarlo en una columna (dato duplicado).

## 2. Registro de la aprobación automática

- **Decisión**: dos entradas en la misma transacción: `FIRMAR` (PENDIENTE_CONFORMIDAD → APROBADA) y
  `APROBACION_AUTOMATICA` (APROBADA → APROBADA), con la regla, el monto y el umbral en el motivo. Su
  usuario es quien dio la conformidad que activó la regla (AC08). No se inserta ninguna firma del
  nivel APROBACION_ALMACEN. La auditoría recibe `REQUERIMIENTO.APROBACION_AUTOMATICA` con
  `firma_de_persona: false`.
- **Motivo**: el sistema no es un actor (principio X) y las columnas de usuario y órgano siguen
  siendo obligatorias.
- **Descartado**: un usuario "sistema" (sería un actor) y columnas de usuario vacías (rompe AC08).

## 3. Valores de enum en PostgreSQL

- **Decisión**: `ALTER TYPE … ADD VALUE IF NOT EXISTS` en la migración 0005. La restricción del
  motivo compara `accion::text`, porque un valor nuevo no se puede usar en la misma transacción.
- **Vuelta atrás**: PostgreSQL no quita valores de un enum; `downgrade` solo repone la restricción.
- **Concurrencia**: producción arranca 2 instancias a la vez y las dos migran. `env.py` toma un
  bloqueo consultivo de transacción para que la segunda espere y no encuentre nada pendiente.

## 4. Visibilidad del COLOGE

- **Decisión**: ve los requerimientos cuyo historial tiene `estado_nuevo =
  PENDIENTE_AUTORIZACION_COLOGE`, con `EXISTS` en SQL y la misma regla al abrir el detalle.
- **Motivo**: cubre los estados posteriores y los rechazos sin una columna nueva.
- **Descartado**: filtrar por categoría (no cubre el monto alto).

## 5. Valor por defecto del umbral automático

- **Decisión**: S/ 500.00. El `.env` de producción no se toca, así que el valor sale del código.
