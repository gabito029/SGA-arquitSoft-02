# Implementation Plan: Autorización del COLOGE y aprobación automática (incremento 005)

**Branch**: `005-cologe-aprobacion` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/005-cologe-aprobacion/spec.md`

## Summary

Al dar la conformidad, el caso de uso de firma consulta las reglas configuradas (RF04, ADR-008) y la
entidad toma uno de los tres caminos del diagrama de `docs/`: COLOGE, almacén o APROBADA. Se agrega
el nivel de firma `AUTORIZACION_COLOGE`, el rol `JEFE_LOGISTICA_COLOGE` y la acción de historial
`APROBACION_AUTOMATICA`. Se elimina el bloqueo REQUIERE_COLOGE del envío. Decisiones en
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 · TypeScript 5 · SQL (PostgreSQL 16).

**Primary Dependencies**: las actuales; ninguna nueva.

**Storage**: migración 0005: tres valores de enum y la restricción del motivo. Sin tablas nuevas.

**Testing**: pytest (unitarias e integración), Jest (frontend), Jest + Supertest (API), Playwright,
Postman/Newman.

**Target Platform**: Docker Compose local y servidor de producción (004).

**Project Type**: aplicación web (API REST + SPA).

**Performance Goals**: los de EQ-04; la regla se evalúa en memoria.

**Constraints**: `docs/` no se modifica; el `.env` de producción no se toca, así que el umbral nuevo
tiene valor por defecto; merge solo con todo en verde antes de las 03:00 (hora de Lima).

**Scale/Scope**: 1 migración, 1 usuario de datos de prueba, 4 módulos del backend (`rules`,
`requests`, `signing`, `identity`) y etiquetas y acciones del frontend.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | Estados y rol con los nombres de `docs/`; conflictos C1 a C5 en la spec | ✅ |
| II. SDD | Spec, plan y tareas antes del código; HU04, HU06, RF04, RC09 | ✅ |
| III. Incremental | El flujo normal sigue igual | ✅ |
| IV. API REST | Mismo endpoint de firmas; OpenAPI actualizado | ✅ |
| V. Diseño limpio | Strategy en `rules`; State en la entidad; sin dependencias nuevas | ✅ |
| VI. Pruebas | pytest, Jest y E2E de los dos casos; CI en verde | ✅ |
| VII. Calidad | EQ-08 con el flujo de material de guerra que pide `docs/`; EQ-02 con el sello nuevo; EQ-07 | ✅ |
| VIII. Datos | Migración versionada y seeds idempotentes; el filtro del COLOGE usa el índice de la línea de tiempo | ✅ |
| IX. Reglas de dominio | Cierra RN03 y RN04; ningún nivel se omite | ✅ |
| X. Seguridad | Rol nuevo con mínimo privilegio; la regla no es un actor | ✅ |
| XI. Español | Todo en español | ✅ |

**Re-check post-diseño**: sin cambios. La constitución pasa a v1.6.0 para cerrar las desviaciones.

## Patrones (principio V)

- **Strategy**: `ReglaCologePorCategoriaOMonto` (existente) y `ReglaAutomaticaBajoRiesgo` (nueva).
  `PoliticaAprobacion` las combina, primero la del COLOGE, y cumple el protocolo `ReglaAprobacion`
  del que depende `requests`.
- **State**: `PENDIENTE_CONFORMIDAD` recibe el camino ya decidido; `PENDIENTE_AUTORIZACION_COLOGE`
  es otro estado que espera la firma de un nivel.

## Project Structure

### Documentation (this feature)

```text
specs/005-cologe-aprobacion/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/api.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
tecnologia/backend/
├── migrations/versions/0005_cologe_y_aprobacion_automatica.py
├── migrations/env.py                       # Una migración a la vez (2 instancias de la API)
├── seeds/cargar.py                         # jlog.cologe
├── app/core/config.py                      # UMBRAL_APROBACION_AUTOMATICA
├── app/modules/{rules,requests,signing,identity}/
└── tests/{unitarias,integracion}/
tecnologia/frontend/{src,tests}/
tecnologia/pruebas/{e2e,jest-api,postman}/
evidencias/README.md
```

**Structure Decision**: la estructura de 001 a 004, sin carpetas nuevas.

## Complexity Tracking

Sin violaciones que justificar.
