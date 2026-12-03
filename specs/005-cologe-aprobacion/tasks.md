# Tasks: Autorización del COLOGE y aprobación automática (incremento 005)

**Input**: `specs/005-cologe-aprobacion/` (spec, plan, research, data-model, contracts, quickstart)

**Pruebas**: pedidas por la autora y la constitución (VI). Cada commit debe quedar con el CI en verde.

## Phase 1: Setup

- [X] T001 Enmendar `.specify/memory/constitution.md` a v1.6.0 (cierre de las desviaciones de RN03 y RN04)

## Phase 2: Foundational

- [X] T002 Crear `tecnologia/backend/migrations/versions/0005_cologe_y_aprobacion_automatica.py` según data-model.md (`usuario.rol`, `firma.nivel`, `historial_requerimiento.accion` e `historial_requerimiento.motivo`)
- [X] T003 Serializar las migraciones concurrentes en `tecnologia/backend/migrations/env.py` (research §3)
- [X] T004 [P] Agregar el rol en `app/modules/identity/dominio/rol.py`, el nivel en `app/modules/signing/dominio/tipos.py` y la acción en `app/modules/requests/dominio/estado.py` (data-model.md: `usuario.rol`, `firma.nivel`, `historial_requerimiento.accion`)
- [X] T005 [P] Agregar `umbral_aprobacion_automatica` a `app/core/config.py` y a `tecnologia/.env.example` (FR-010)
- [X] T006 Agregar `jlog.cologe` a `seeds/cargar.py` (FR-012; data-model.md `usuario.rol`)

## Phase 3: User Story 1 - Autorización del COLOGE (P1)

**Prueba independiente**: material de guerra de punta a punta con cuatro sellos.

- [X] T007 [P] [US1] Pruebas en `tests/unitarias/test_requerimiento_estados.py`, `test_politica_acceso.py` y `tests/integracion/test_cologe.py`, incluido el PDF de cuatro sellos AUTENTICO y ALTERADO (FR-001 a FR-007, SC-004)
- [X] T008 [US1] Caminos de la conformidad y estado del COLOGE en `app/modules/requests/dominio/firma_nivel.py` y `requerimiento.py`; quitar `RequiereCologe` de `errores.py` (FR-001, FR-003, FR-005)
- [X] T009 [US1] Simplificar `app/modules/requests/aplicacion/enviar_requerimiento.py` y sus dependencias (FR-001)
- [X] T010 [US1] Visibilidad y acciones del COLOGE en `politica_acceso.py`, `puertos.py`, `repositorio_postgres.py` y `cargar_visible` (FR-004, FR-007)
- [X] T011 [US1] Sello del COLOGE en `app/modules/signing/dominio/documento.py` (FR-006) y rol firmante en `requests/presentacion/router.py` (FR-004)
- [X] T012 [US1] Frontend: tipos, estados, filtro, mensajes, historial y sello en `tecnologia/frontend/src/`; quitar el aviso de bloqueo de `NuevaSolicitud.tsx` (FR-011), con sus pruebas Jest

## Phase 4: User Story 2 - Aprobación automática (P2)

**Prueba independiente**: 1 ración queda APROBADA con dos firmas y explicada en el historial.

- [X] T013 [P] [US2] Pruebas en `tests/unitarias/test_regla_aprobacion.py` y `tests/integracion/test_aprobacion_automatica.py` (FR-008, FR-009)
- [X] T014 [US2] `ReglaAutomaticaBajoRiesgo` y `PoliticaAprobacion` en `app/modules/rules/dominio/regla_aprobacion.py` (FR-002, FR-008)
- [X] T015 [US2] Decidir y registrar en `app/modules/requests/aplicacion/firmar_requerimiento.py` (FR-002, FR-009)
- [X] T016 [US2] Entrada automática en `tecnologia/frontend/src/componentes/LineaTiempo.tsx`, con prueba Jest (FR-011)

## Phase 5: User Story 3 - Reglas en la configuración (P3)

**Prueba independiente**: el mismo requerimiento cambia de camino con otro umbral.

- [X] T017 [US3] Pruebas de los dos umbrales y del valor por defecto en `tests/integracion/test_aprobacion_automatica.py` y `tests/unitarias/test_regla_aprobacion.py` (FR-010)

## Phase 6: Polish

- [X] T018 EQ-08 con el flujo de material de guerra en `tests/integracion/test_eq08_trazabilidad.py` (SC-001)
- [X] T019 [P] Jest + Supertest de los dos caminos en `tecnologia/pruebas/jest-api/`; subir a más de S/ 500 los montos de las pruebas actuales del nivel manual (SC-001 a SC-004)
- [X] T020 [P] E2E de los dos casos en `tecnologia/pruebas/e2e/pruebas/`; subir a más de S/ 500 el monto del flujo completo (SC-001, SC-002)
- [X] T021 [P] Actualizar la colección de `tecnologia/pruebas/postman/` (casos nuevos y monto del flujo manual) y ejecutarla con Newman
- [X] T022 Actualizar `evidencias/README.md` y guardar los resultados
- [ ] T023 Merge, despliegue y verificación en producción, solo si todo está en verde antes de las 03:00 de Lima; si no, dejar la rama subida y avisar

### Polish: documentación de la API [DOC]

Observación de la docente: la documentación "debe ser más entendible y cuidado con el acceso de los
roles". Solo cambia la documentación y las pruebas; la lógica queda igual.

- [X] T024 [DOC] Prueba `tecnologia/backend/tests/unitarias/test_documentacion_api.py`: falla si un endpoint no tiene "Roles permitidos" o si sus roles no son los que exige el código
- [X] T025 [DOC] Título, versión 1.0.0, portada con la tabla de roles por endpoint y secciones en el orden del flujo, en `tecnologia/backend/app/core/documentacion.py` y `app/main.py`
- [X] T026 [DOC] Resumen sin códigos internos, roles, estado requerido, errores y trazabilidad en cada endpoint (`app/core/salud.py` y los routers de `app/modules/*/presentacion/`)
- [X] T027 [DOC] Ejemplos de login, registrar, firmar, despachar, acta y verificación, en `app/modules/requests/presentacion/ejemplos.py` y `app/modules/identity/presentacion/router.py`
- [X] T028 [DOC] EQ-01 con la autorización del COLOGE y la aprobación automática en `tests/integracion/test_eq01_control_acceso.py`; actualizar `evidencias/`
- [ ] T029 [DOC] Merge a `main`, despliegue y verificación de `/docs` en producción, solo con el CI en verde antes de las 06:15 de Lima del 2026-12-03

## Dependencies

Fase 2 → US1 y US2 → US3 → Polish. US1 y US2 comparten `firmar_requerimiento.py` y los caminos de la
entidad, así que se hacen en ese orden. En paralelo: T004 y T005; T019, T020 y T021.

## Implementation Strategy

MVP: US1. US2 reutiliza el punto de decisión de US1. El código y sus pruebas van en un mismo commit,
porque las pruebas E2E del CI ejercitan el backend y el frontend juntos.
