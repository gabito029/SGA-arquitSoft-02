# Contrato de la API: incremento 006

Prefijo `/api/v1`, JWT en `Authorization: Bearer`. Errores con el formato existente
`{"codigo": "...", "mensaje": "..."}`. Todos los endpoints se documentan en Swagger con
`documentar(...)`.

## Reportes (`/reportes`, módulo `reports`)

### GET /reportes/panel-almacen — HU14, RF13, RF09

- **Roles**: ALMACENERO. **Alcance**: solo el almacén del usuario.
- **200**:

```json
{
  "almacen": {"id": "uuid", "codigo": "SINTE", "nombre": "Almacén de Intendencia"},
  "stock": [{"item": {"id": "uuid", "codigo": "INT-001", "nombre": "Ración de campaña",
             "unidad_medida": "unidad"}, "cantidad": 40, "umbral": 50, "bajo_umbral": true}],
  "alertas": [{"item": {"...": "igual que arriba"}, "cantidad": 40, "umbral": 50}],
  "por_despachar": [{"id": "uuid", "codigo": "REQ-2026-000012", "unidad": "BIM-11",
                     "monto_total": "1250.00", "aprobada_en": "2026-12-15T10:00:00-05:00"}],
  "despachos_recientes": [{"id": "uuid", "codigo": "REQ-2026-000010", "unidad": "BIM-12",
                           "despachado_en": "2026-12-15T09:00:00-05:00",
                           "despachado_por": "Almacenero de Intendencia"}]
}
```

- Almacenero sin almacén: 200 con `almacen: null` y listas vacías.
- `stock` ordenado por código; `alertas` por `cantidad - umbral` ascendente; `por_despachar` del más
  antiguo al más nuevo; `despachos_recientes` del más nuevo al más antiguo, máximo 10.
- **Errores**: 401 sin sesión; 403 `SIN_PERMISO` para cualquier otro rol.

### GET /reportes/resumen — HU15, RF14

- **Roles**: OFICIAL_LOGISTICA, COMANDANTE_UNIDAD, JEFE_LOGISTICA_GU, JEFE_LOGISTICA_COLOGE,
  JEFE_ALMACEN. **Alcance**: el usuario de la sesión; no recibe parámetros de usuario.
- **200**:

```json
{
  "estado_de_mi_nivel": "PENDIENTE_VB_UNIDAD",
  "esperan_mi_firma": 3,
  "respondidas": 3,
  "firmadas": 2,
  "rechazadas": 1,
  "totales_por_estado": {"PENDIENTE_VB_UNIDAD": 3, "PENDIENTE_CONFORMIDAD": 2, "RECHAZADA": 1},
  "total": 6
}
```

- `totales_por_estado` solo incluye estados con al menos una solicitud; `total` es su suma.
- **Errores**: 401; 403 para ALMACENERO, AUDITOR y ADMINISTRADOR.

## Catálogo (`/catalogo/items`, módulo `catalog`)

`GET /catalogo/items` (existente) sigue devolviendo solo ítems activos. Se agrega
`?incluir_inactivos=true`, válido solo para ADMINISTRADOR (otros roles: se ignora).

### POST /catalogo/items — HU11, RF10

- **Roles**: ADMINISTRADOR.
- **Entrada**: `{"codigo": "INT-010", "nombre": "Mochila de campaña", "categoria": "INTENDENCIA",
  "unidad_medida": "unidad", "valor_unitario": "95.00"}`
- **201**: el ítem con `id` y `activo: true`.
- **Errores**: 401; 403; 409 `CODIGO_DUPLICADO`; 422 (campos inválidos, categoría desconocida,
  valor negativo).

### PATCH /catalogo/items/{id} — HU11, RF10

- **Roles**: ADMINISTRADOR.
- **Entrada** (parcial): `{"nombre": "...", "unidad_medida": "...", "valor_unitario": "..."}`;
  `codigo` o `categoria` en el cuerpo → 422 `CAMPO_NO_EDITABLE`.
- **200**: el ítem actualizado. **Errores**: 401, 403, 404, 422.

### POST /catalogo/items/{id}/desactivar — HU11, RF10

- **Roles**: ADMINISTRADOR. Sin cuerpo.
- **200**: el ítem con `activo: false`. Repetir sobre un ítem inactivo → 409 `ITEM_INACTIVO`.
- **Errores**: 401, 403, 404, 409.

## Cambios en endpoints existentes

- **Todas las respuestas** de la API incluyen `X-Instancia: <hostname del contenedor>` (US5; ver
  operacion.md §4).

- `GET /auth/me` y el JWT: pueden devolver `rol: "ADMINISTRADOR"`.
- `GET /requerimientos` con el administrador: 200 con lista vacía (mínimo privilegio).
- `GET /inventario/stock`: sin cambios (no agrega el umbral; el panel lo trae).

## Matriz EQ-01 de los endpoints nuevos

| Endpoint | Sin sesión | ALMACENERO | Firmantes (5) | AUDITOR | ADMINISTRADOR |
|---|---|---|---|---|---|
| GET /reportes/panel-almacen | 401 | 200 (su almacén) | 403 | 403 | 403 |
| GET /reportes/resumen | 401 | 403 | 200 (lo suyo) | 403 | 403 |
| POST /catalogo/items | 401 | 403 | 403 | 403 | 201 |
| PATCH /catalogo/items/{id} | 401 | 403 | 403 | 403 | 200 |
| POST /catalogo/items/{id}/desactivar | 401 | 403 | 403 | 403 | 200 |
