# Implementation Plan: Paneles y administrador general

**Branch**: `006-paneles-administrador` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/006-paneles-administrador/spec.md`

## Summary

Último incremento del Sprint 2, con un plazo de dos días. Se crea el módulo **Reportes**
(`app/modules/reports/`, ADR-001), sin tablas propias, que arma dos vistas de solo lectura llamando a
casos de uso de Requerimientos, Inventario y Catálogo: el **panel del almacenero** (stock, alertas por
umbral, APROBADA por despachar, últimos 10 despachos; HU14, RF13, RF09) y el **resumen de mis
solicitudes** (esperan mi firma, respondidas, total por estado; HU15, RF14). Inventario gana el
**umbral por producto y almacén** (columna nueva en `stock`, migración 0006 y seed). Identidad gana
el rol **ADMINISTRADOR**; los datos de prueba, el órgano **DITELE** y el usuario **admin**. Catálogo
gana el **alta, edición y desactivación de ítems**, solo para el administrador, con auditoría e
invalidación de la caché. En el frontend: el panel del almacenero, las tarjetas del resumen arriba de
la bandeja y una página de ítems del administrador.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript 5 + React 18 (frontend)
**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2; React Router; sin dependencias nuevas
**Storage**: PostgreSQL 16 (migración 0006); Redis opcional solo para el catálogo (DV-11)
**Testing**: pytest + httpx + pytest-cov, Ruff; Jest (frontend); Playwright; Jest + Supertest; Postman/Newman; k6
**Target Platform**: Docker Compose (Nginx + API + PostgreSQL), navegador de escritorio y celular
**Project Type**: aplicación web (backend + frontend) en `tecnologia/`
**Performance Goals**: panel y resumen con p95 < 2 s y 20 usuarios simultáneos (EQ-04)
**Constraints**: dos días; Reportes no lee tablas ajenas (principio V); nada se borra (IX); 401/403/404 (X)
**Scale/Scope**: 2 almacenes, ~30 ítems, cientos de solicitudes de prueba; 5 endpoints nuevos, 3 pantallas

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | Reportes es el módulo de ADR-001/C4 nivel 3 (`backend/app/modules/reports/`). Rol 8 de ADR-006. Sin componentes ni contenedores nuevos. `docs/` no se toca | ✅ |
| II. SDD | Spec trazada a HU11, HU14, HU15, RF09, RF10, RF13 y RF14 (constitución v1.6.1) | ✅ |
| III. Incremental | Último incremento; lo que queda fuera se declara no implementado (spec, Assumptions) | ✅ |
| IV. API REST documentada | 5 endpoints bajo `/api/v1`, con `documentar(...)` (roles, alcance, errores, trazabilidad) | ✅ |
| V. Diseño limpio | Reportes depende de **casos de uso** (puertos de aplicación) de los otros módulos; Catálogo registra la auditoría por su puerto `RegistroAuditoria` | ✅ |
| VI. Pruebas | pytest unitarias e integración, Jest en la lógica nueva, 1 recorrido Playwright, 1 caso Supertest y Postman; CI sin cambios de estructura | ✅ |
| VII. Calidad | EQ-01 ampliado con los endpoints nuevos; EQ-04 con un escenario k6 adicional del panel y el resumen | ✅ |
| VIII. Datos y caché | Índices: historial por usuario y acción, y por acción DESPACHAR; conteos en SQL, no por páginas. La edición de ítems invalida la caché del catálogo (memoria y Redis) | ✅ |
| IX. Dominio | Sin transiciones nuevas. Ítems: solo desactivación, sin borrado; alta/edición/desactivación auditadas en la misma transacción | ✅ |
| X. Seguridad | Panel: solo ALMACENERO. Resumen: solo el usuario de la sesión. Ítems: solo ADMINISTRADOR. Administrador sin visibilidad de solicitudes | ✅ |
| XI. Español | Documentos, código y commits en español | ✅ |

**Re-evaluación tras el diseño (Phase 1)**: sin cambios; ninguna violación que justificar.

## Patrones (principio V)

- **Fachada de consulta (Reportes)**: `ConsultarPanelAlmacen` y `ConsultarResumenSolicitudes` reciben
  por inyección tres puertos de lectura (`LecturaRequerimientos`, `LecturaInventario`,
  `LecturaCatalogo`) implementados con los casos de uso existentes o nuevos de cada módulo. Permite
  probar Reportes con dobles, sin base de datos.
- **Repository / Unit of Work**: se reutilizan; cada consulta abre una sola unidad de trabajo.
- **Inyección de dependencias**: `reports/infraestructura/dependencias.py` arma los adaptadores.
- No se agregan patrones nuevos.

## Project Structure

### Documentation (this feature)

```text
specs/006-paneles-administrador/
├── plan.md              # este archivo
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/api.md     # Phase 1
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tecnologia/backend/
├── app/modules/reports/                 # NUEVO (ADR-001)
│   ├── dominio/vistas.py                # PanelAlmacen, ResumenSolicitudes, reglas puras
│   ├── dominio/puertos.py               # LecturaRequerimientos, LecturaInventario, LecturaCatalogo
│   ├── aplicacion/consultar_panel_almacen.py
│   ├── aplicacion/consultar_resumen.py
│   ├── infraestructura/adaptadores.py   # llaman casos de uso de requests/inventory/catalog
│   ├── infraestructura/dependencias.py
│   └── presentacion/router.py           # /api/v1/reportes/...
├── app/modules/requests/aplicacion/consultar_requerimientos.py   # + resumen_por_usuario, despachos_recientes
├── app/modules/requests/infraestructura/repositorio_postgres.py  # + conteos y despachos en SQL
├── app/modules/inventory/aplicacion/servicio_despacho.py         # + stock_con_umbral
├── app/modules/inventory/infraestructura/modelos.py              # stock.umbral
├── app/modules/catalog/aplicacion/gestionar_items.py             # NUEVO: alta, edición, desactivación
├── app/modules/catalog/presentacion/router.py                    # + POST/PATCH ítems
├── app/modules/identity/dominio/rol.py                           # + ADMINISTRADOR
├── migrations/versions/0006_reportes_umbral_administrador.py     # NUEVO
├── seeds/cargar.py                                               # + DITELE, admin, umbrales
└── tests/{unitarias,integracion}/                                # test_reportes_*, test_items_admin, EQ-01

tecnologia/frontend/src/
├── api/reportes.ts, api/items.ts                # NUEVOS
├── logica/resumen.ts, logica/panel.ts, logica/validacionItem.ts
├── componentes/ResumenTarjetas.tsx              # tarjetas arriba de la bandeja
├── paginas/PanelAlmacen.tsx, paginas/GestionItems.tsx
└── logica/navegacion.ts                         # pantalla inicial por rol
tecnologia/frontend/tests/{api,logica,componentes,paginas}/  # Jest de lo anterior

tecnologia/pruebas/
├── e2e/pruebas/panel-almacenero.spec.ts         # 1 recorrido
├── jest-api/pruebas/reportes.test.ts            # 1 caso (control de acceso)
├── postman/sga-001.postman_collection.json      # + carpeta "006 Reportes"
└── k6/eq04_panel.js                             # escenario adicional EQ-04
```

**Structure Decision**: se mantiene la estructura de 001–005; el único módulo nuevo es `reports`,
previsto en `docs/`.

## Fases de implementación y commits (Conventional Commits)

| Fase | Contenido | Commit |
|---|---|---|
| 1 | Migración 0006, rol, seed (DITELE, admin, umbrales) | `feat(identidad): agregar rol administrador y usuario semilla` |
| 2 | Inventario: umbral y stock con alerta | `feat(inventario): agregar umbral de stock por producto y almacén` |
| 3 | Reportes: panel del almacenero (API + pruebas) | `feat(reportes): panel del almacenero` |
| 4 | Reportes: resumen de solicitudes (API + pruebas) | `feat(reportes): resumen de solicitudes por usuario` |
| 5 | Catálogo: gestión de ítems del administrador | `feat(catalogo): alta, edición y desactivación de ítems` |
| 6 | Frontend: panel, tarjetas, gestión de ítems + Jest | `feat(frontend): ...` |
| 7 | E2E, Supertest, Postman, k6, evidencias EQ-01/EQ-04 | `test(006): ...` |
| 8 | Swagger verificado, cierre y lista de no implementados | `docs(006): ...` |

## Complexity Tracking

Sin violaciones de la constitución que justificar.
