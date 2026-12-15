---
description: "Tareas del incremento 006: paneles y administrador general"
---

# Tasks: Paneles y administrador general

**Input**: `specs/006-paneles-administrador/` (plan.md, spec.md, research.md, data-model.md,
contracts/api.md, quickstart.md)

**Tests**: pedidos por la spec (FR-018 a FR-020): pytest + EQ-01, Jest de la lógica nueva,
1 Playwright, 1 Supertest, Postman y k6 del panel.

**Rutas**: backend `tecnologia/backend/`, frontend `tecnologia/frontend/`, pruebas externas
`tecnologia/pruebas/`. Cada fase termina con su commit (Conventional Commits en español).

## Phase 1: Foundational — rol, migración y datos de prueba (fase 1 del plan)

**Purpose**: bloquea las tres historias: rol ADMINISTRADOR, umbral en `stock`, índices y seed.

- [ ] T001 Agregar `ADMINISTRADOR` al enum `Rol` en tecnologia/backend/app/modules/identity/dominio/rol.py (research R6)
- [ ] T002 Crear la migración tecnologia/backend/migrations/versions/0006_reportes_umbral_administrador.py: valor de enum `rol` en bloque autocommit, columna `stock.umbral` e índices `ix_historial_usuario_accion` e `ix_historial_accion_ocurrido`, con downgrade (data-model.md §1: `stock.umbral`, `historial_requerimiento` índices)
- [ ] T003 Agregar `umbral` a `StockModelo` en tecnologia/backend/app/modules/inventory/infraestructura/modelos.py y los índices a `HistorialRequerimientoModelo` en tecnologia/backend/app/modules/requests/infraestructura/modelos.py (data-model.md §1)
- [ ] T004 Agregar al seed el órgano DITELE, el usuario `admin` y los umbrales por fila de stock, idempotentes, con al menos un producto bajo umbral y uno igual al umbral por almacén, en tecnologia/backend/seeds/cargar.py (data-model.md §2)
- [ ] T005 [P] Prueba de integración: el seed cargado dos veces no duplica órgano, usuario ni umbrales; `admin` inicia sesión y `/auth/me` devuelve ADMINISTRADOR y DITELE, en tecnologia/backend/tests/integracion/test_administrador.py
- [ ] T006 [P] Prueba: `GET /requerimientos` como `admin` devuelve lista vacía (FR-014) en tecnologia/backend/tests/integracion/test_administrador.py
- [ ] T007 Ejecutar `ruff check` y `pytest`; commit `feat(identidad): agregar rol administrador, umbral de stock y datos de prueba`

**Checkpoint**: la base migra, el seed es idempotente y los ocho roles inician sesión.

---

## Phase 2: User Story 1 — Panel del almacenero (P1) 🎯 MVP (fases 2–3 del plan)

**Goal**: `GET /api/v1/reportes/panel-almacen` con stock, alertas, por despachar y últimos 10 despachos.

**Independent Test**: `almacenero.sinte` ve solo datos de SINTE; las alertas coinciden con el seed;
otros roles reciben 403 (quickstart §2).

### Pruebas US1

- [ ] T008 [P] [US1] Pruebas unitarias de la regla de alerta (`cantidad < umbral`, igual no alerta, stock 0 alerta) y del orden de las secciones con dobles de los puertos en tecnologia/backend/tests/unitarias/test_reportes_panel.py
- [ ] T009 [P] [US1] Pruebas de integración del panel: secciones, aislamiento SINTE/SMGE, almacenero sin almacén (200 vacío), despacho que mueve la solicitud a "recientes" y baja el stock, en tecnologia/backend/tests/integracion/test_reportes_panel.py

### Implementación US1

- [ ] T010 [P] [US1] Caso de uso `stock_con_umbral(almacen_id)` (todas las filas, ordenadas por código de ítem vía catálogo en el adaptador) en tecnologia/backend/app/modules/inventory/aplicacion/servicio_despacho.py y su consulta en tecnologia/backend/app/modules/inventory/infraestructura/repositorio_postgres.py
- [ ] T011 [P] [US1] Caso de uso `despachos_recientes(almacen_id, limite=10)` desde el historial con acción DESPACHAR, en tecnologia/backend/app/modules/requests/aplicacion/consultar_requerimientos.py y el repositorio tecnologia/backend/app/modules/requests/infraestructura/repositorio_postgres.py (research R4)
- [ ] T012 [P] [US1] Caso de uso `por_despachar(actor)`: todas las APROBADA del almacén sin paginar, de la más antigua a la más nueva, en tecnologia/backend/app/modules/requests/aplicacion/consultar_requerimientos.py
- [ ] T013 [US1] Crear el módulo tecnologia/backend/app/modules/reports/ con `dominio/vistas.py` (PanelAlmacen, regla de alerta) y `dominio/puertos.py` (LecturaRequerimientos, LecturaInventario, LecturaCatalogo) (data-model.md §3 PanelAlmacen)
- [ ] T014 [US1] Caso de uso `ConsultarPanelAlmacen` en tecnologia/backend/app/modules/reports/aplicacion/consultar_panel_almacen.py
- [ ] T015 [US1] Adaptadores que llaman los casos de uso de requests, inventory, catalog e identity (nombre del que despachó), y su armado, en tecnologia/backend/app/modules/reports/infraestructura/adaptadores.py y dependencias.py
- [ ] T016 [US1] Endpoint `GET /api/v1/reportes/panel-almacen` (solo ALMACENERO) con `documentar(...)`, y registro del router en la lista `ROUTERS` de la app, en tecnologia/backend/app/modules/reports/presentacion/router.py (contracts/api.md)
- [ ] T017 [US1] Commit `feat(reportes): panel del almacenero con stock, alertas y despachos`

**Checkpoint**: el panel responde y sus pruebas están en verde.

---

## Phase 3: User Story 2 — Resumen de mis solicitudes (P2) (fase 4 del plan)

**Goal**: `GET /api/v1/reportes/resumen` con esperan mi firma, respondidas y total por estado.

**Independent Test**: los números de `cmdte.bim11`, `jlog.1de` y `jalm.sinte` coinciden con el conteo
de su bandeja con más de una página (quickstart §3).

### Pruebas US2

- [ ] T018 [P] [US2] Pruebas unitarias del mapa rol → estado de su nivel y del armado del resumen en tecnologia/backend/tests/unitarias/test_reportes_resumen.py
- [ ] T019 [P] [US2] Pruebas de integración: 25 solicitudes (más de una página), firmadas y rechazadas por el comandante, aislamiento entre 1.ª y 2.ª DE, aprobación automática que no cuenta para `jalm.sinte`, oficial con actas pendientes, en tecnologia/backend/tests/integracion/test_reportes_resumen.py

### Implementación US2

- [ ] T020 [US2] Caso de uso `resumen_por_usuario(actor)` en requests: `totales_por_estado` sobre todas las visibles y `COUNT(DISTINCT)` de FIRMAR/FIRMAR_ACTA y RECHAZAR del usuario con el mismo filtro de visibilidad, en tecnologia/backend/app/modules/requests/aplicacion/consultar_requerimientos.py y repositorio_postgres.py (research R3)
- [ ] T021 [US2] Vista `ResumenSolicitudes` y mapa `estado_de_mi_nivel` en tecnologia/backend/app/modules/reports/dominio/vistas.py; caso de uso en tecnologia/backend/app/modules/reports/aplicacion/consultar_resumen.py (data-model.md §3 ResumenSolicitudes)
- [ ] T022 [US2] Endpoint `GET /api/v1/reportes/resumen` (cinco roles firmantes) en tecnologia/backend/app/modules/reports/presentacion/router.py (contracts/api.md)
- [ ] T023 [US2] Commit `feat(reportes): resumen de solicitudes por usuario`

---

## Phase 4: User Story 3 — Gestión de ítems del administrador (P3) (fase 5 del plan)

**Goal**: alta, edición y desactivación de ítems, solo para ADMINISTRADOR, auditadas.

**Independent Test**: quickstart §1.

### Pruebas US3

- [ ] T024 [P] [US3] Pruebas unitarias de validación (código, nombre, unidad, valor, campos no editables) en tecnologia/backend/tests/unitarias/test_gestionar_items.py (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.categoria, Ítem.unidad_medida, Ítem.valor_unitario, Ítem.activo)
- [ ] T025 [P] [US3] Pruebas de integración: 201, 409 `CODIGO_DUPLICADO`, 422 `CAMPO_NO_EDITABLE`, desactivación (deja de listarse, sigue en solicitudes pasadas, 409 `ITEM_INACTIVO` al repetir), evento de auditoría en la misma transacción y caché invalidada, en tecnologia/backend/tests/integracion/test_items_admin.py

### Implementación US3

- [ ] T026 [US3] Caso de uso `GestionarItems` (registrar, editar, desactivar) con `RegistroAuditoria` y errores de dominio en tecnologia/backend/app/modules/catalog/aplicacion/gestionar_items.py (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.categoria, Ítem.unidad_medida, Ítem.valor_unitario, Ítem.activo)
- [ ] T027 [US3] Métodos de escritura en el repositorio tecnologia/backend/app/modules/catalog/infraestructura/repositorio_postgres.py e invalidación de la caché tras el commit con tecnologia/backend/app/modules/catalog/infraestructura/invalidar_cache.py
- [ ] T028 [US3] Endpoints `POST /catalogo/items`, `PATCH /catalogo/items/{id}`, `POST /catalogo/items/{id}/desactivar` y `?incluir_inactivos=true` para el administrador en tecnologia/backend/app/modules/catalog/presentacion/router.py (contracts/api.md)
- [ ] T029 [US3] Commit `feat(catalogo): alta, edición y desactivación de ítems por el administrador`

---

## Phase 5: EQ-01 de los endpoints nuevos (cierre del backend)

- [ ] T030 Ampliar tecnologia/backend/tests/integracion/test_eq01_control_acceso.py con la matriz de contracts/api.md (5 endpoints × sin sesión, almacenero, 5 firmantes, auditor, administrador)
- [ ] T031 Ejecutar `ruff check .` y `pytest --cov`; confirmar ≥ 60 % en los módulos críticos; commit `test(eq01): control de acceso de reportes y gestión de ítems`

---

## Phase 6: Frontend (fase 6 del plan)

- [ ] T032 [P] [US1] Cliente `obtenerPanelAlmacen` y tipos en tecnologia/frontend/src/api/reportes.ts y src/api/tipos.ts
- [ ] T033 [P] [US1] Lógica pura del panel (textos de alerta, vacíos) en tecnologia/frontend/src/logica/panel.ts
- [ ] T034 [US1] Página tecnologia/frontend/src/paginas/PanelAlmacen.tsx (4 secciones, carga, vacío, error, botón Actualizar, enlace al detalle) y ruta `/panel` en src/App.tsx
- [ ] T035 [P] [US2] Cliente `obtenerResumen` en tecnologia/frontend/src/api/reportes.ts y lógica de tarjetas → filtro de la bandeja en tecnologia/frontend/src/logica/resumen.ts
- [ ] T036 [US2] Componente tecnologia/frontend/src/componentes/ResumenTarjetas.tsx arriba de la bandeja en src/paginas/Bandeja.tsx; tocar una tarjeta aplica el filtro `estado`
- [ ] T037 [P] [US3] Cliente de ítems en tecnologia/frontend/src/api/items.ts y validación en tecnologia/frontend/src/logica/validacionItem.ts (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.unidad_medida, Ítem.valor_unitario)
- [ ] T038 [US3] Página tecnologia/frontend/src/paginas/GestionItems.tsx (lista con inactivos, alta, edición, desactivación con confirmación) y ruta `/items`
- [ ] T039 Pantalla inicial por rol (ALMACENERO → `/panel`, ADMINISTRADOR → `/items`, resto → bandeja) y etiqueta del rol en tecnologia/frontend/src/logica/navegacion.ts y src/logica/formato.ts (research R8)
- [ ] T040 [P] Pruebas Jest: tecnologia/frontend/tests/logica/panel.test.ts, resumen.test.ts, validacionItem.test.ts, navegacion por rol, tests/api/reportes.test.ts e items.test.ts, tests/paginas/PanelAlmacen.test.tsx, GestionItems.test.tsx y ResumenTarjetas en Bandeja.test.tsx
- [ ] T041 Ejecutar `npm run lint` y `npm test -- --coverage` (≥ 60 % en la lógica); commit `feat(frontend): panel del almacenero, resumen de solicitudes y gestión de ítems`

---

## Phase 7: Pruebas externas y evidencias (fase 7 del plan)

- [ ] T042 [P] [US1] Recorrido Playwright del almacenero (ingresa, ve alertas, despacha una APROBADA, la ve en recientes) en tecnologia/pruebas/e2e/pruebas/panel-almacenero.spec.ts
- [ ] T043 [P] Caso Supertest de control de acceso de `/reportes/*` e ítems (401/403/200) en tecnologia/pruebas/jest-api/pruebas/reportes.test.ts
- [ ] T044 [P] Carpeta "006 Reportes" (panel, resumen, alta de ítem, 403) en tecnologia/pruebas/postman/sga-001.postman_collection.json
- [ ] T045 [P] Escenario k6 tecnologia/pruebas/k6/eq04_panel.js (20 VU, 5 min, 50 % panel / 50 % resumen, `p(95)<2000`, errores < 1 %) (research R9)
- [ ] T046 Ejecutar las suites contra Docker Compose y guardar evidencias en evidencias/EQ-01/, evidencias/EQ-04/006-panel/, evidencias/E2E/ y evidencias/NEWMAN/; commit `test(006): E2E, Supertest, Postman y EQ-04 del panel`

---

## Phase 8: Cierre (fase 8 del plan)

- [ ] T047 Verificar en `/docs` (Swagger) los 5 endpoints nuevos con roles, errores y trazabilidad
- [ ] T048 Recorrer quickstart.md completo y marcar los resultados
- [ ] T049 Escribir la lista de lo **no implementado** del Sprint 2, con su HU/RF: HU13/RF12 (panel de control), HU10 (edición de umbrales por el jefe de almacén), notificaciones de alertas, RF10 (usuarios, órganos, unidades, almacenes, reglas; reactivación de ítems), en specs/006-paneles-administrador/cierre.md y evidencias/README.md
- [ ] T050 Commit `docs(006): cierre del incremento y lista de lo no implementado`

---

## Dependencies & Execution Order

- Phase 1 bloquea todo.
- US1 (Phase 2), US2 (Phase 3) y US3 (Phase 4) dependen solo de Phase 1. US2 reutiliza el módulo
  `reports` que crea US1 (T013): hacer US1 primero.
- Phase 5 después de las tres historias. Phase 6 necesita los endpoints de su historia. Phase 7
  necesita backend y frontend. Phase 8 al final.

### Parallel Opportunities

- T005/T006; T008/T009/T010/T011/T012; T018/T019; T024/T025; T032/T033/T035/T037/T040;
  T042–T045.

## Implementation Strategy

- **Día 1**: Phase 1, US1 (MVP: el panel del almacenero funcionando y probado) y US2.
- **Día 2**: US3, EQ-01, frontend, pruebas externas, evidencias y cierre.
- Si falta tiempo, se recorta en este orden y se agrega a la lista de no implementado: Postman
  (T044), luego la edición de ítems (dejando alta y desactivación). Nunca se recortan EQ-01 ni las
  pruebas pytest.
