---
description: "Tareas del incremento 006: paneles, administrador general, autoescalado, balanceo y caché del resumen"
---

# Tasks: Paneles, administrador general, autoescalado y balanceo

**Input**: `specs/006-paneles-administrador/` (plan.md, spec.md, research.md, data-model.md,
contracts/api.md, contracts/operacion.md, quickstart.md)

**Tests**: pedidos por la spec (FR-018 a FR-020, FR-035, FR-036): pytest + EQ-01, pytest de la
política del autoescalador, Jest de la lógica nueva, 1 Playwright, 1 Supertest, Postman, k6 del
panel y k6 del autoescalado.

**Reglas de la autora**: todas las pruebas se ejecutan en **local**. Ninguna tarea ejecuta pruebas
contra producción ni fusiona a `main` sin su confirmación. Cada fase termina con su commit
(Conventional Commits en español).

**Rutas**: backend `tecnologia/backend/`, autoescalador `tecnologia/autoescalador/`, frontend
`tecnologia/frontend/`, Nginx `tecnologia/nginx/`, pruebas externas `tecnologia/pruebas/`.

## Phase 1: Foundational — rol, migración y datos de prueba (fase 1 del plan)

**Purpose**: bloquea US1–US3 y US6.

- [X] T001 Agregar `ADMINISTRADOR` al enum `Rol` en tecnologia/backend/app/modules/identity/dominio/rol.py (research R6)
- [X] T002 Crear tecnologia/backend/migrations/versions/0006_reportes_umbral_administrador.py: valor `ADMINISTRADOR` del enum `rol` en bloque autocommit, columna `stock.umbral` e índices `ix_historial_usuario_accion` e `ix_historial_accion_ocurrido`, con downgrade (data-model.md §1: `stock.umbral`, índices de `historial_requerimiento`)
- [X] T003 Agregar `umbral` a `StockModelo` en tecnologia/backend/app/modules/inventory/infraestructura/modelos.py y los índices a `HistorialRequerimientoModelo` en tecnologia/backend/app/modules/requests/infraestructura/modelos.py (data-model.md §1)
- [X] T004 Agregar al seed el órgano DITELE, el usuario `admin` y un umbral por fila de stock (al menos uno bajo umbral y uno igual al umbral por almacén), idempotentes, en tecnologia/backend/seeds/cargar.py (data-model.md §2)
- [X] T005 [P] Pruebas: seed cargado dos veces sin duplicados; `admin` inicia sesión con rol ADMINISTRADOR y órgano DITELE; `GET /requerimientos` como `admin` devuelve lista vacía, en tecnologia/backend/tests/integracion/test_administrador.py
- [X] T006 `ruff check .` y `pytest` en local; commit `feat(identidad): agregar rol administrador, umbral de stock y datos de prueba`

**Checkpoint**: la base migra, el seed es idempotente y los ocho roles inician sesión.

---

## Phase 2: User Story 1 — Panel del almacenero (P1) 🎯 MVP (fase 2 del plan)

**Goal**: `GET /api/v1/reportes/panel-almacen` con stock, alertas, por despachar y últimos 10 despachos.

**Independent Test**: quickstart §2.

- [X] T007 [P] [US1] Pruebas unitarias de la regla de alerta (menor alerta, igual no, 0 alerta) y del orden de las secciones con dobles de los puertos, en tecnologia/backend/tests/unitarias/test_reportes_panel.py
- [X] T008 [P] [US1] Pruebas de integración: secciones, aislamiento SINTE/SMGE, almacenero sin almacén (200 vacío), despacho que mueve la solicitud a "recientes" y baja el stock, en tecnologia/backend/tests/integracion/test_reportes_panel.py
- [X] T009 [P] [US1] Caso de uso `stock_con_umbral(almacen_id)` en tecnologia/backend/app/modules/inventory/aplicacion/servicio_despacho.py y su consulta en tecnologia/backend/app/modules/inventory/infraestructura/repositorio_postgres.py
- [X] T010 [P] [US1] Casos de uso `despachos_recientes(almacen_id, limite=10)` (historial con acción DESPACHAR) y `por_despachar(actor)` (todas las APROBADA, de la más antigua a la más nueva) en tecnologia/backend/app/modules/requests/aplicacion/consultar_requerimientos.py y tecnologia/backend/app/modules/requests/infraestructura/repositorio_postgres.py (research R4)
- [X] T011 [US1] Crear tecnologia/backend/app/modules/reports/ con `dominio/vistas.py` (PanelAlmacen y regla de alerta) y `dominio/puertos.py` (LecturaRequerimientos, LecturaInventario, LecturaCatalogo) (data-model.md §3 PanelAlmacen)
- [X] T012 [US1] Caso de uso tecnologia/backend/app/modules/reports/aplicacion/consultar_panel_almacen.py
- [X] T013 [US1] Adaptadores sobre los casos de uso de requests, inventory, catalog e identity, y su armado, en tecnologia/backend/app/modules/reports/infraestructura/adaptadores.py y dependencias.py
- [X] T014 [US1] Endpoint `GET /api/v1/reportes/panel-almacen` (solo ALMACENERO, sin caché) con `documentar(...)` y registro en `ROUTERS`, en tecnologia/backend/app/modules/reports/presentacion/router.py (contracts/api.md)
- [X] T015 [US1] `pytest` en local; commit `feat(reportes): panel del almacenero con stock, alertas y despachos`

---

## Phase 3: User Story 2 — Resumen de mis solicitudes (P2) (fase 3 del plan)

**Goal**: `GET /api/v1/reportes/resumen` con esperan mi firma, respondidas y total por estado.

**Independent Test**: quickstart §3.

- [X] T016 [P] [US2] Pruebas unitarias del mapa rol → estado de su nivel y del armado del resumen en tecnologia/backend/tests/unitarias/test_reportes_resumen.py
- [X] T017 [P] [US2] Pruebas de integración: 25 solicitudes (más de una página), firmadas y rechazadas por el comandante, aislamiento 1.ª/2.ª DE, aprobación automática que no cuenta para `jalm.sinte`, oficial con actas pendientes, 403 para almacenero, auditor y administrador, en tecnologia/backend/tests/integracion/test_reportes_resumen.py
- [X] T018 [US2] Caso de uso `resumen_por_usuario(actor)` en requests (totales por estado sobre todas las visibles y `COUNT(DISTINCT)` de FIRMAR/FIRMAR_ACTA y RECHAZAR del usuario con el mismo filtro de visibilidad) en tecnologia/backend/app/modules/requests/aplicacion/consultar_requerimientos.py y repositorio_postgres.py (research R3)
- [X] T019 [US2] Vista `ResumenSolicitudes` y mapa `estado_de_mi_nivel` en tecnologia/backend/app/modules/reports/dominio/vistas.py y caso de uso en tecnologia/backend/app/modules/reports/aplicacion/consultar_resumen.py (data-model.md §3 ResumenSolicitudes)
- [X] T020 [US2] Endpoint `GET /api/v1/reportes/resumen` (cinco roles firmantes) en tecnologia/backend/app/modules/reports/presentacion/router.py (contracts/api.md)
- [X] T021 [US2] `pytest` en local; commit `feat(reportes): resumen de solicitudes por usuario`

---

## Phase 4: User Story 3 — Gestión de ítems del administrador (P3) (fase 4 del plan)

**Goal**: alta, edición y desactivación de ítems, solo ADMINISTRADOR, auditadas.

**Independent Test**: quickstart §1. **Recorte P8 (tercero)**: si falta tiempo, se quita solo la
edición (T025 parcial) y se declara no implementada.

- [X] T022 [P] [US3] Pruebas unitarias de validación en tecnologia/backend/tests/unitarias/test_gestionar_items.py (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.categoria, Ítem.unidad_medida, Ítem.valor_unitario, Ítem.activo)
- [X] T023 [P] [US3] Pruebas de integración: 201, 409 `CODIGO_DUPLICADO`, 422 `CAMPO_NO_EDITABLE`, desactivación (deja de listarse, sigue en solicitudes pasadas, 409 `ITEM_INACTIVO`), auditoría en la misma transacción y caché del catálogo invalidada, en tecnologia/backend/tests/integracion/test_items_admin.py
- [X] T024 [US3] Caso de uso `GestionarItems` (registrar, editar, desactivar) con `RegistroAuditoria` en tecnologia/backend/app/modules/catalog/aplicacion/gestionar_items.py (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.categoria, Ítem.unidad_medida, Ítem.valor_unitario, Ítem.activo)
- [X] T025 [US3] Escritura en tecnologia/backend/app/modules/catalog/infraestructura/repositorio_postgres.py, invalidación de la caché tras el commit con invalidar_cache.py y endpoints `POST /catalogo/items`, `PATCH /catalogo/items/{id}`, `POST /catalogo/items/{id}/desactivar` y `?incluir_inactivos=true` en tecnologia/backend/app/modules/catalog/presentacion/router.py (contracts/api.md)
- [X] T026 [US3] `pytest` en local; commit `feat(catalogo): alta, edición y desactivación de ítems por el administrador`

---

## Phase 5: User Story 5 — Balanceo visible y tolerante a fallas (P5) (fase 5 del plan)

**Goal**: `X-Instancia` en toda respuesta y Nginx con `upstream` (`least_conn`, `resolve`, reintentos
solo idempotentes). Va antes de US4 porque el autoescalador depende de que Nginx descubra réplicas.

**Independent Test**: quickstart §5. **Recorte P8 (segundo)**: si `resolve` no está disponible o
falta tiempo, se deja `proxy_pass` con variable (T030) y se documenta; `X-Instancia` nunca se recorta.

- [X] T027 [P] [US5] Middleware `X-Instancia` (hostname del contenedor) registrado en `crear_app`, también en respuestas de error, en tecnologia/backend/app/core/instancia.py y tecnologia/backend/app/main.py (contracts/operacion.md §4)
- [X] T028 [P] [US5] Pruebas: `X-Instancia` presente en 200, 401, 403, 404, 422 y `/health`, en tecnologia/backend/tests/integracion/test_instancia.py
- [X] T029 [US5] Fijar `FROM nginx:1.28-alpine` en tecnologia/frontend/Dockerfile y verificar en local `docker run --rm nginx:1.28-alpine nginx -v` (≥ 1.27.3) (research R15)
- [X] T030 [US5] `upstream api_sga` (zone, least_conn, `server api:8000 resolve`) en tecnologia/nginx/default.conf.template y `proxy_pass http://api_sga;` con `proxy_next_upstream error timeout http_502 http_503`, 2 intentos y 5 s, sin `non_idempotent`, en tecnologia/nginx/rutas.conf; validar con `nginx -t` en local (contracts/operacion.md §3)
- [X] T031 [US5] Documentar `X-Instancia` y el balanceo en la portada de Swagger (tecnologia/backend/app/core/documentacion.py)
- [X] T032 [US5] Verificación local (quickstart §5): con 2 réplicas, ≥ 2 valores de `X-Instancia`; al escalar a 3, aparece un tercer valor en ≤ 20 s sin reiniciar Nginx (descubrimiento con `resolve`); con una réplica detenida, las lecturas responden 200; un POST de firma enviado mientras su réplica cae **no** se reintenta en otra (un solo efecto o 409 `ESTADO_CAMBIADO`, FR-030). Commit `feat(balanceo): cabecera X-Instancia y upstream con least_conn`

---

## Phase 6: User Story 4 — Autoescalado de la API (P4) (fase 6 del plan)

**Goal**: autoescalador 2–4 réplicas por CPU, con proxy del socket de permisos mínimos y log de
decisiones (DV-12). **Nunca se recorta** (P8).

**Independent Test**: quickstart §6, en local.

- [X] T033 [P] [US4] Pruebas de la política sin Docker: subir tras 60 s sobre 70 %, no subir de 4, bajar tras 300 s bajo 30 %, no bajar de 2, pico corto sin cambio, zona intermedia sin cambio, ventanas reiniciadas tras un cambio, ciclo sin métricas, en tecnologia/autoescalador/tests/test_politica.py (data-model.md §7)
- [X] T034 [P] [US4] Pruebas de configuración (valores por defecto, inválidos que detienen con error claro) y del registro JSON Lines, en tecnologia/autoescalador/tests/test_configuracion.py y test_registro.py (data-model.md §6 Decisión.fecha, Decisión.accion, Decisión.cpu_promedio, Decisión.cpu_por_replica, Decisión.replicas_antes, Decisión.replicas_despues, Decisión.motivo; §7 todas las variables)
- [X] T035 [US4] Política pura `decidir(...)` en tecnologia/autoescalador/autoescalador/politica.py y configuración por entorno en tecnologia/autoescalador/autoescalador/configuracion.py (research R10; data-model.md §7 Política.AUTOESCALADO_ACTIVO, Política.INTERVALO_SEGUNDOS, Política.UMBRAL_SUBIDA, Política.UMBRAL_BAJADA, Política.VENTANA_SUBIDA_SEGUNDOS, Política.VENTANA_BAJADA_SEGUNDOS, Política.REPLICAS_MIN, Política.REPLICAS_MAX, Política.PROYECTO_DIR, Política.PROYECTO_NOMBRE, Política.COMPOSE_ARCHIVO)
- [X] T036 [US4] Registro de decisiones (archivo y salida estándar, latido cada 5 min) en tecnologia/autoescalador/autoescalador/registro.py (research R12; data-model.md §6 Decisión.fecha, Decisión.accion, Decisión.cpu_promedio, Decisión.cpu_por_replica, Decisión.replicas_antes, Decisión.replicas_despues, Decisión.motivo)
- [X] T037 [US4] Adaptadores `MedidorDocker` (`docker stats` por etiqueta del servicio) y `EscaladorCompose` (`docker compose ... up -d --no-build --no-deps --no-recreate --scale api=N api`), bucle principal y subida al mínimo al arrancar, en tecnologia/autoescalador/autoescalador/docker_cli.py y principal.py (research R10, R13)
- [X] T038 [US4] tecnologia/autoescalador/Dockerfile (`docker:27-cli` + python3, usuario sin privilegios), pyproject.toml con Ruff y pytest
- [X] T039 [US4] En tecnologia/docker-compose.despliegue.yml: quitar `replicas: 2`, agregar `deploy.resources.limits.cpus: ${API_CPUS:-1.0}` a `api`, servicios `proxy-docker` (wollomatic/socket-proxy con las listas de research R11) y `autoescalador`, red `red_docker` interna y volumen `registro_autoescalador`, sin puertos (contracts/operacion.md §1)
- [X] T040 [US4] Actualizar tecnologia/despliegue/desplegar.sh (`up -d --scale api=${REPLICAS_MIN:-2}`) y las variables nuevas en tecnologia/despliegue/generar-env-produccion.sh (sin ejecutar en producción)
- [X] T041 [US4] Verificar en local que `docker compose up --scale` funciona a través del proxy y que el proxy rechaza `exec` (quickstart §6.1). Si no funciona, aplicar la opción B (socket con `network_mode: none`) y registrar motivo y riesgo en .specify/memory/constitution.md (PATCH) y en plan.md (Complexity Tracking)
- [X] T042 [US4] Agregar Ruff y pytest de tecnologia/autoescalador/ al pipeline en .github/workflows/ci.yml
- [X] T043 [US4] Commit `feat(despliegue): autoescalador de la API con proxy del socket`

---

## Phase 7: User Story 6 — Caché de los contadores del resumen (P6) (fase 7 del plan)

**Goal**: contadores del resumen en Redis (TTL 30 s, generación), invalidados al escribir; el panel
sin caché (DV-11 v1.8.0). **Recorte P8 (primero)**: si falta tiempo, se omite toda esta fase y se
declara no implementada.

**Independent Test**: quickstart §7.

- [X] T044 [US6] Mover `crear_cliente` a tecnologia/backend/app/core/redis_cliente.py y re-exportarlo desde tecnologia/backend/app/modules/catalog/infraestructura/cache_redis.py (research R16)
- [X] T045 [P] [US6] Pruebas unitarias del decorador `ResumenConCache` (acierto, fallo, generación nueva, Redis caído → PostgreSQL, valor con solo enteros) en tecnologia/backend/tests/unitarias/test_cache_resumen.py (data-model.md §5)
- [X] T046 [US6] Puerto `CacheContadores`, `CacheContadoresRedis`, `SinCache` y decorador `ResumenConCache` en tecnologia/backend/app/modules/reports/dominio/puertos.py, tecnologia/backend/app/modules/reports/infraestructura/cache_resumen.py y tecnologia/backend/app/modules/reports/aplicacion/consultar_resumen.py; variables `RESUMEN_CACHE_ACTIVA` y `RESUMEN_CACHE_SEGUNDOS` en tecnologia/backend/app/core/config.py (data-model.md §5 ContadoresResumen.clave, ContadoresResumen.valor, ContadoresResumen.vencimiento, ContadoresResumen.generacion)
- [X] T047 [US6] Puerto `AvisoCambios` en tecnologia/backend/app/modules/requests/dominio/puertos.py (`requerimientos_cambiaron()`), con un adaptador nulo por defecto; los casos de uso de enviar, firmar/rechazar (incluida la aprobación automática), despachar, firmar el acta y anular lo llaman **después del commit**. Reportes lo implementa con `InvalidarResumen` en tecnologia/backend/app/modules/reports/infraestructura/aviso_cambios.py y se conecta en tecnologia/backend/app/main.py, sin que Requerimientos importe Reportes (contracts/operacion.md §5; research R16)
- [X] T048 [US6] Pruebas de integración con Redis real (como test_cache_redis_real.py): firma → siguiente resumen actualizado; panel sin claves en Redis; Redis detenido → 200, en tecnologia/backend/tests/integracion/test_cache_resumen_redis.py
- [X] T049 [US6] `pytest` en local; commit `feat(reportes): caché de los contadores del resumen en Redis`

---

## Phase 8: EQ-01 y frontend (fase 8 del plan)

- [X] T050 Ampliar tecnologia/backend/tests/integracion/test_eq01_control_acceso.py con la matriz de contracts/api.md; `ruff check .` y `pytest --cov` (≥ 60 % en módulos críticos); commit `test(eq01): control de acceso de reportes y gestión de ítems`
- [X] T051 [P] [US1] Cliente `obtenerPanelAlmacen` y tipos en tecnologia/frontend/src/api/reportes.ts y src/api/tipos.ts; lógica en src/logica/panel.ts; página src/paginas/PanelAlmacen.tsx (4 secciones, carga, vacío, error, Actualizar) y ruta `/panel` en src/App.tsx
- [X] T052 [P] [US2] Cliente `obtenerResumen`, lógica de tarjetas → filtro en tecnologia/frontend/src/logica/resumen.ts y componente src/componentes/ResumenTarjetas.tsx arriba de src/paginas/Bandeja.tsx
- [X] T053 [P] [US3] Cliente tecnologia/frontend/src/api/items.ts, validación src/logica/validacionItem.ts y página src/paginas/GestionItems.tsx con ruta `/items` (data-model.md §4 Ítem.codigo, Ítem.nombre, Ítem.unidad_medida, Ítem.valor_unitario)
- [X] T054 Pantalla inicial por rol y etiqueta del rol ADMINISTRADOR en tecnologia/frontend/src/logica/navegacion.ts y src/logica/formato.ts (research R8)
- [X] T055 Pruebas Jest de T051–T054 en tecnologia/frontend/tests/{logica,api,paginas,componentes}/; `npm run lint` y `npm test -- --coverage` (≥ 60 % en la lógica); commit `feat(frontend): panel del almacenero, resumen de solicitudes y gestión de ítems`

---

## Phase 9: Pruebas externas y evidencias locales (fase 9 del plan)

Todas contra el Docker Compose **local**; nada contra producción sin confirmación de la autora.

- [X] T056 [P] [US1] Recorrido Playwright del almacenero en tecnologia/pruebas/e2e/pruebas/panel-almacenero.spec.ts
- [X] T057 [P] Caso Supertest de control de acceso de `/reportes/*` e ítems y de `X-Instancia` en tecnologia/pruebas/jest-api/pruebas/reportes.test.ts
- [X] T058 [P] Carpeta "006 Reportes" (panel, resumen, alta de ítem, 403) en tecnologia/pruebas/postman/sga-001.postman_collection.json (recortable con P8 si falta tiempo)
- [X] T059 [P] Escenario k6 tecnologia/pruebas/k6/eq04_panel.js (20 VU, 5 min, 50 % panel / 50 % resumen, p95 < 2 s, errores < 1 %), con y sin caché del resumen (research R9)
- [X] T060 [P] [US4] Script k6 tecnologia/pruebas/k6/eq09_autoescalado.js (tramos de research R17) y tecnologia/pruebas/autoescalado/linea-de-tiempo.sh (log + k6 → csv y json); además, un tramo de **carga constante** medido con el autoescalador apagado, primero con 2 réplicas y luego con 4, para comparar el p95 bajo la misma carga (SC-009)
- [X] T061 Ejecutar en local T056–T060 y la prueba EQ-09 de `docs/` (autoescalador apagado); guardar evidencias en evidencias/EQ-01/, evidencias/EQ-04/006-panel/, evidencias/EQ-09/autoescalado/, evidencias/E2E/ y evidencias/NEWMAN/; commit `test(006): E2E, Supertest, Postman, EQ-04 del panel y autoescalado en local`

---

## Phase 10: Cierre (fase 10 del plan)

- [X] T062 Verificar en `/docs` (Swagger local) los 5 endpoints nuevos y la nota de `X-Instancia`
- [X] T063 Recorrer quickstart.md §1–§7 en local y marcar los resultados
- [X] T064 Escribir specs/006-paneles-administrador/cierre.md y actualizar evidencias/README.md con lo **no implementado** del Sprint 2 y su HU/RF: HU13/RF12, HU10 (edición de umbrales), notificaciones de alertas, RF10 (usuarios, órganos, unidades, almacenes, reglas; reactivación de ítems) y todo lo recortado por P8
- [X] T065 Commit `docs(006): cierre del incremento y lista de lo no implementado`. **Pedir confirmación a la autora** antes de: desplegar en producción, correr el autoescalado o k6 contra producción, y abrir o fusionar el PR a `main`

---

## Dependencies & Execution Order

- Phase 1 bloquea todo lo funcional.
- US1 → US2 (US2 reutiliza el módulo `reports` de T011). US3 solo depende de Phase 1.
- US5 no depende de US1–US3; va antes de US4 porque el autoescalador necesita que Nginx descubra
  réplicas (T030), aunque US4 funciona también con el `proxy_pass` actual.
- US6 depende de US2 y de los endpoints de escritura existentes; es la primera en recortarse.
- Phase 8 necesita los endpoints de su historia; Phase 9 necesita backend, frontend y compose;
  Phase 10 al final.

### Parallel Opportunities

- T007/T008/T009/T010; T016/T017; T022/T023; T027/T028; T033/T034; T045; T051/T052/T053;
  T056–T060.

## Implementation Strategy

- **Día 1**: Phase 1, US1 (MVP), US2, US3, US5.
- **Día 2**: US4, EQ-01, frontend, pruebas externas locales, US6 si queda tiempo, cierre.
- **Orden de recorte (P8)**: 1) Phase 7 completa (US6); 2) T030 (se mantiene `proxy_pass`);
  3) la edición de ítems; luego Postman (T058). Nunca: autoescalador, `X-Instancia`, EQ-01, pytest.

## Notas de implementación

Hallazgos del análisis que la autora pidió resolver durante la implementación:

- **U1** (`desplegar.sh` vuelve al mínimo): se acepta y se documenta. Cada despliegue levanta con
  `--scale api=${REPLICAS_MIN:-2}`; si la carga sigue alta, el autoescalador vuelve a subir tras
  la ventana de subida (1 min). Documentado en `desplegar.sh` y en contracts/operacion.md §2.
- **A2** (versión de la CLI de Docker): fijada en `docker:27.5.1-cli` (Docker Compose v2.33.0) en
  tecnologia/autoescalador/Dockerfile. El proxy queda en `wollomatic/socket-proxy:1.14.0`.
- **D1** (P7 frente a FR-033): sin cambio; FR-033 manda (incluye la aprobación automática y el acta
  entre los eventos que invalidan los contadores).

Hallazgos de la implementación:

- **T037, CPU de `docker stats`**: `CPUPerc` es el porcentaje de **un núcleo** del servidor, no del
  límite de la réplica (con 0.5 CPU al máximo marca 50 %). El medidor lo divide por el límite de
  cada réplica (`HostConfig.NanoCpus`, con `docker inspect`), así 70 % significa el 70 % de su
  límite. Con `API_CPUS=1.0` (valor por defecto) el resultado es el mismo. Corrige research R10.
- **T041, verificación en local con el proxy** (proyecto de prueba aparte, no el SGA ni producción,
  intervalo 5 s y ventanas 10/20 s): subió 2 → 3 → 4 y se mantuvo en el máximo con CPU al 100 %;
  bajó 4 → 3 → 2 y se mantuvo en el mínimo en reposo. El proxy rechazó con 403 por ruta: `exec`,
  `volume create`, `network create`, `image tag`, `build`, `secret ls`, `plugin ls`, `swarm init`,
  `system df` y un contenedor con montaje de `/` (`-allowbindmountfrom`). Queda la **opción A**
  (proxy); no hace falta la opción B. Recrear réplicas (`--force-recreate`) pide `rename`, que no
  está permitido; el autoescalador siempre usa `--no-recreate`.
- **T039, permisos**: el `.env` de producción tiene permisos 600 del usuario de despliegue, así que
  el autoescalador corre con ese usuario (`UID_DESPLIEGUE`/`GID_DESPLIEGUE`) y el proxy con el grupo
  dueño del socket (`DOCKER_GID`); `desplegar.sh` exporta los tres. Ambos contenedores son de solo
  lectura, sin capacidades y sin puertos.
- **T029–T032, balanceo verificado en local** (`docker-compose.yml`, puerto 8080): `nginx:1.28-alpine`
  es la 1.28.3, con `resolve` en `upstream`; `nginx -t` correcto. Con 2 réplicas, 2 valores de
  `X-Instancia` (15/15); al escalar a 3, el tercer valor apareció a los **16 s** sin reiniciar Nginx.
  Con una réplica detenida, la primera prueba dio 19 × 200 y 1 × 504: conectar a la réplica caída
  esperaba los 60 s por defecto y agotaba la ventana de 5 s del reintento. Se agregó
  `proxy_connect_timeout 2s` y quedó 40 × 200. Un POST cuya conexión falla **no llegó** a la réplica,
  así que Nginx lo manda a otra (12 × 401 de un login inválido, sin pérdidas); un POST que ya llegó
  nunca se reintenta (sin `non_idempotent`), así que una firma no se aplica dos veces (FR-030).
- **T017–T021, resumen**: la consulta de conteos une el historial con alias; sin alias, los `EXISTS`
  del filtro de visibilidad (jefe COLOGE con `paso_por` y rechazos visibles con
  `rechazados_desde`) se autocorrelacionaban con las filas del propio usuario y la consulta fallaba.
  Se agregó una prueba del jefe COLOGE. La prueba de la aprobación automática usa ahora un pedido
  de bajo riesgo (S/ 35.50) con el umbral fijado en 500.
- **T023, datos de prueba**: el seed no pisa ítems que ya existen (`on_conflict_do_nothing`), así que
  los ítems creados o editados por una prueba quedaban para las siguientes. `conftest.py` vacía
  también `item` y el seed lo repone con los mismos UUID fijos.
- **T046, carrera en la caché**: la generación se lee **una vez** por consulta y lo calculado se
  guarda bajo esa misma clave; si una invalidación llega mientras se calcula, el valor queda en la
  generación vieja, que nadie lee. Si Redis falla al invalidar, la caché de esa instancia se pausa
  60 s (más que el vencimiento de 30 s), así no sirve contadores viejos.
- **T047, eventos**: además de los de FR-033, el registro de un borrador también avisa (cambia el
  total del oficial). El aviso se llama en el router, después de cerrar la unidad de trabajo
  (commit); un fallo del aviso se registra y no convierte en error la escritura confirmada.
- **T051–T054, frontend**: la ruta del panel quedó en `/panel-almacen` (commit de US1) y el resumen
  es `componentes/MiResumen.tsx` (no `ResumenTarjetas.tsx`). Tocar "Esperan mi firma" lleva a
  `/bandeja?estado=<estado de su nivel>` y "Total que veo" a la bandeja sin filtro; la bandeja lee
  el filtro de la URL. No hay etiquetas de rol en la interfaz (la cabecera muestra el nombre), así
  que `formato.ts` no cambió; el menú del administrador muestra Ítems y Verificar PDF.
- **T056, pantalla inicial en E2E**: `iniciarSesion` espera ahora la pantalla inicial del rol (el
  almacenero entra a su panel y el administrador a ítems), así que `flujo-completo.spec.ts` sigue
  pasando sin cambios.
- **T060–T061, autoescalado en local**: `docker-compose.despliegue.yml` no se puede levantar tal
  cual en Windows: el autoescalador monta el proyecto en la misma ruta dentro de su contenedor
  Linux (`/opt/sga/tecnologia`). Por eso el comportamiento del autoescalador quedó verificado con el
  proyecto de prueba de T041, y la corrida de tramos de `linea-de-tiempo.sh` con el SGA completo
  (SC-008) queda para el servidor, **con confirmación de la autora**. El script se probó en local
  con un log de decisiones sintético. Sí se midió en local el tramo de carga constante con el
  autoescalador apagado (SC-009): 40 VU durante 5 min, p95 de 54,7 ms con 2 réplicas y 40,5 ms con
  4, 0 % de errores; Nginx repartió entre las 4 réplicas sin reiniciarse. La corrida con 2
  réplicas es también la prueba EQ-09 de `docs/` (SC-012).
- **T063, quickstart en local**: §1 ítems (Supertest, Newman y Jest de la página), §2 panel (E2E y
  Newman), §3 resumen (pytest, Supertest), §4 EQ-01 (896/896), §5 balanceo (T032 y 4 valores de
  `X-Instancia` al escalar a 4), §6 autoescalado (T041; la corrida de tramos queda para el
  servidor), §7 caché del resumen (pytest con Redis real y EQ-04 con y sin caché).
- **SC-008 en producción (2026-12-15)**: hubo dos corridas con carga solo de lectura. Con 60 VU no
  escaló (CPU de 14 %). Con 400 VU subió de 2 a 3 en 3,4 min y volvió a 2 en 5,2 min. Con 2 vCPU no
  hay capacidad para una cuarta réplica, así que la autora redefinió SC-008 (ver spec.md, "Revisión
  de SC-008"). Con el criterio nuevo, **cumple**. Evidencia en `evidencias/EQ-09/autoescalado/`.
