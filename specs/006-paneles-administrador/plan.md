# Implementation Plan: Paneles, administrador general, autoescalado y balanceo

**Branch**: `006-paneles-administrador` | **Date**: 2026-12-15 (rehecho tras la segunda pasada de
aclaraciones) | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/006-paneles-administrador/spec.md`

## Summary

Último incremento del Sprint 2, con un plazo de dos días. Se cubren seis historias:

- **US1–US3 (funcionales)**: el módulo **Reportes** (`app/modules/reports/`, ADR-001), sin tablas,
  arma el **panel del almacenero** (HU14, RF13, RF09) y el **resumen de solicitudes** (HU15, RF14)
  con casos de uso de Requerimientos, Inventario y Catálogo. Inventario gana el **umbral** por
  producto y almacén. Identidad gana el rol **ADMINISTRADOR**; el seed, el órgano **DITELE** y el
  usuario **admin**. Catálogo gana el **alta, edición y desactivación de ítems**, auditada.
- **US4 (DV-12)**: un servicio **autoescalador** (Python, imagen con el cliente de Docker y Compose)
  mide el CPU de las réplicas de la API cada 15 s a través de un **proxy del socket** de permisos
  mínimos y ejecuta `docker compose up --scale api=N` entre 2 y 4 réplicas, con log de decisiones.
- **US5 (ADR-012)**: cabecera **`X-Instancia`** en cada respuesta y Nginx con un **`upstream`**
  explícito (`least_conn`, `server api:8000 resolve`, `zone`, `proxy_next_upstream` solo para
  peticiones idempotentes), con la imagen de Nginx fijada en una versión que soporta `resolve`.
- **US6 (DV-11 v1.8.0)**: **contadores del resumen** en Redis (TTL 30 s, por usuario), invalidados
  con un contador de generación al enviar, firmar, rechazar, despachar o anular. El panel del
  almacenero **no** se cachea.

## Technical Context

**Language/Version**: Python 3.13 (backend y autoescalador), TypeScript 5.7 + React 18.3 (frontend)
**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, redis-py (ya instalado);
autoescalador: biblioteca estándar de Python + CLI `docker` y `docker compose` (imagen `docker:27-cli`);
proxy: `wollomatic/socket-proxy` (listas permitidas por método y ruta); Nginx fijado en `nginx:1.28-alpine` (≥ 1.27.3)
**Storage**: PostgreSQL 16 (migración 0006); Redis 7 (catálogo y, desde 006, contadores del resumen)
**Testing**: pytest + httpx + pytest-cov, Ruff (backend y autoescalador); Jest; Playwright;
Jest + Supertest; Postman/Newman; k6
**Target Platform**: servidor de producción con Docker Compose (`docker-compose.despliegue.yml`)
detrás de Cloudflare; entorno local con `docker-compose.yml` (sin autoescalador)
**Project Type**: aplicación web (backend + frontend) + servicio de operación (autoescalador)
**Performance Goals**: panel y resumen p95 < 2 s con 20 usuarios (EQ-04); EQ-09 de `docs/` sin
cambios; autoescalado que sube con el CPU sobre el umbral y vuelve al mínimo en ≤ 15 min, con < 1 % de errores (SC-008 redefinido el 2026-12-15, SC-009)
**Constraints**: dos días; Reportes no lee tablas ajenas (V); nada se borra (IX); mínimo privilegio
en Docker (X, DV-12); Redis solo con contadores agregados (DV-11 v1.8.0); sin pruebas contra
producción ni fusión a `main` sin confirmación de la autora
**Scale/Scope**: 2 almacenes, ~30 ítems; 5 endpoints nuevos; 3 pantallas; 2 contenedores nuevos

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | Reportes es el módulo de ADR-001. Contenedores nuevos (autoescalador, proxy del socket) cubiertos por **DV-12** (v1.7.0/v1.8.0). Nginx sigue siendo el balanceador de ADR-012. `docs/` no se toca | ✅ con DV-12 |
| II. SDD | Trazado a HU11, HU14, HU15, RF09, RF10, RF13, RF14, ADR-012, ADR-013, DA09, EQ-04, EQ-09 | ✅ |
| III. Incremental | Orden de recorte fijado (P8); lo recortado se declara no implementado | ✅ |
| IV. API REST documentada | 5 endpoints nuevos con `documentar(...)`; `X-Instancia` documentada en la portada de Swagger | ✅ |
| V. Diseño limpio | Reportes usa casos de uso. La política del autoescalador es una función pura separada de los adaptadores de Docker. `crear_cliente` de Redis pasa a `app/core/` para que Reportes no importe infraestructura de Catálogo | ✅ |
| VI. Pruebas | pytest (incluida la política del autoescalador, sin Docker), Jest, 1 Playwright, 1 Supertest, Postman | ✅ |
| VII. Calidad | EQ-01 ampliado; EQ-04 del panel y del resumen con y sin caché; EQ-09 de `docs/` igual + evidencia de autoescalado | ✅ |
| VIII. Datos y caché | Índices del historial; el panel lee stock siempre de PostgreSQL; contadores del resumen en Redis con TTL 30 s, generación e invalidación al escribir, caída a PostgreSQL (DV-11 v1.8.0) | ✅ |
| IX. Dominio | Sin transiciones nuevas; ítems sin borrado y auditados | ✅ |
| X. Seguridad | Proxy del socket con permisos mínimos, sin puertos ni red de la API; `X-Instancia` solo expone el hostname del contenedor (id corto aleatorio, sin datos del servidor) | ✅ |
| XI. Español | Documentos, código y commits en español | ✅ |

**Re-evaluación tras el diseño (Phase 1)**: sin violaciones nuevas. El único riesgo abierto es la
compatibilidad de `docker compose` con el proxy (research R11); su salida está prevista por la
constitución v1.8.0.

## Patrones (principio V)

- **Fachada de consulta (Reportes)**: puertos `LecturaRequerimientos`, `LecturaInventario`,
  `LecturaCatalogo`; adaptadores sobre los casos de uso de cada módulo.
- **Puerto de aviso (inversión de dependencias)**: Requerimientos define `AvisoCambios` y Reportes
  lo implementa para invalidar el resumen; evita el ciclo Requerimientos ↔ Reportes.
- **Decorador de caché**: `ResumenConCache` envuelve `ConsultarResumenSolicitudes` con el puerto
  `CacheContadores` (Redis o nulo); la consulta no sabe si hay caché.
- **Strategy (autoescalador)**: `decidir(historial, estado, politica) -> Decision` es pura; los
  adaptadores `MedidorDocker` y `EscaladorCompose` se inyectan. Permite probar la política sin Docker.
- **Repository / Unit of Work / Inyección de dependencias**: se reutilizan.

## Project Structure

### Documentation (this feature)

```text
specs/006-paneles-administrador/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md              # endpoints, X-Instancia
├── contracts/operacion.md        # autoescalador, proxy del socket, Nginx, caché del resumen
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
tecnologia/backend/
├── app/core/redis_cliente.py                       # crear_cliente movido desde catalog (re-exportado)
├── app/core/instancia.py                           # middleware X-Instancia
├── app/modules/reports/                            # NUEVO: dominio, aplicacion, infraestructura, presentacion
│   └── infraestructura/cache_resumen.py            # CacheContadores en Redis (generación + TTL 30 s)
├── app/modules/requests/...                        # resumen_por_usuario, despachos_recientes, por_despachar;
│                                                   # invalidación del resumen tras escribir
├── app/modules/inventory/...                       # stock.umbral, stock_con_umbral
├── app/modules/catalog/aplicacion/gestionar_items.py
├── app/modules/identity/dominio/rol.py             # ADMINISTRADOR
├── migrations/versions/0006_reportes_umbral_administrador.py
├── seeds/cargar.py
└── tests/{unitarias,integracion}/

tecnologia/autoescalador/                           # NUEVO (DV-12)
├── Dockerfile                                      # FROM docker:27-cli + python3
├── autoescalador/politica.py                       # decidir(): pura
├── autoescalador/docker_cli.py                     # medir CPU (docker stats) y escalar (docker compose)
├── autoescalador/registro.py                       # log JSON Lines + salida estándar
├── autoescalador/principal.py                      # bucle, configuración por entorno
└── tests/test_politica.py, test_configuracion.py

tecnologia/nginx/rutas.conf, default.conf.template  # upstream api_sga
tecnologia/frontend/Dockerfile                      # FROM nginx:1.28-alpine
tecnologia/docker-compose.despliegue.yml            # api sin replicas fijas + límite de CPU, proxy, autoescalador
tecnologia/frontend/src/...                         # panel, tarjetas, ítems
tecnologia/pruebas/k6/eq04_panel.js, eq09_autoescalado.js
tecnologia/pruebas/autoescalado/linea-de-tiempo.sh  # arma la evidencia desde el log
.github/workflows/                                  # + Ruff y pytest del autoescalador
```

**Structure Decision**: el autoescalador va en su propia carpeta de `tecnologia/` porque no es un
módulo de la API (no comparte su código, su imagen ni su red).

## Fases de implementación y commits

| Fase | Contenido | Commit |
|---|---|---|
| 1 | Rol, migración 0006, seed | `feat(identidad): agregar rol administrador, umbral de stock y datos de prueba` |
| 2 | US1 panel del almacenero | `feat(reportes): panel del almacenero con stock, alertas y despachos` |
| 3 | US2 resumen | `feat(reportes): resumen de solicitudes por usuario` |
| 4 | US3 ítems | `feat(catalogo): alta, edición y desactivación de ítems por el administrador` |
| 5 | US5 `X-Instancia` + Nginx `upstream` | `feat(balanceo): cabecera X-Instancia y upstream con least_conn` |
| 6 | US4 autoescalador + proxy + compose | `feat(despliegue): autoescalador de la API con proxy del socket` |
| 7 | US6 caché del resumen | `feat(reportes): caché de los contadores del resumen en Redis` |
| 8 | EQ-01 + frontend + Jest | `test(eq01): ...`, `feat(frontend): ...` |
| 9 | Pruebas externas y evidencias **locales** (sin producción) | `test(006): ...` |
| 10 | Cierre | `docs(006): cierre del incremento y lista de lo no implementado` |

US6 va después de US4/US5 porque es lo primero que se recorta (P8).

## Complexity Tracking

| Desviación | Por qué se necesita | Alternativa más simple descartada porque |
|---|---|---|
| Contenedor autoescalador (DV-12) | Demostrar DA09 con escalado según la demanda (pedido de la autora) | `replicas: 2` fijo no muestra crecimiento según la demanda |
| Proxy del socket de Docker (DV-12) | Mínimo privilegio (X): el socket directo da control total del motor | Montar el socket con `:ro` no limita las llamadas a la API de Docker |
| Contadores del resumen en Redis (DV-11 v1.8.0) | Con 2–4 réplicas, una caché por proceso daría números distintos | Caché en memoria por réplica: inconsistente entre réplicas |
