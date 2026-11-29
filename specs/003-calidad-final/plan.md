# Implementation Plan: Calidad final para el despliegue (incremento 003)

**Branch**: `003-calidad-final` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-calidad-final/spec.md`

## Summary

Incremento de calidad y despliegue, sin reglas de negocio nuevas. (1) Una suite **Playwright**
(solo Chromium) recorre en el navegador el flujo de 001 y 002, el aislamiento entre Divisiones y el
bloqueo del COLOGE, y corre en un job propio del CI contra Docker Compose. (2) La caché del
catálogo gana un adaptador **Redis** que implementa el mismo protocolo que `CacheTTL`
(`obtener_o_calcular`, `invalidar`); se elige por configuración (`CACHE_BACKEND=memoria|redis`), se
desactiva con `CATALOGO_CACHE_ACTIVA=false` y, si Redis falla, la API calcula desde PostgreSQL. (3)
La migración `0004` crea los índices de la bandeja `(organo, creado_en DESC, id)`; el pool se
vuelve configurable y un documento fija la estrategia de crecimiento. (4) Nginx sirve los archivos
con huella de Vite como inmutables, `index.html` con revalidación y la API sin caché compartida;
además sirve **HTTPS** (certificado montado o autofirmado) y redirige HTTP en el despliegue:
**cierra DT-02**. (5) Lighthouse mide EQ-05 en modo celular. (6) Un workflow de CD construye las
imágenes y las despliega por SSH solo si existen los secretos. Decisiones en
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 (backend) · TypeScript 5 / React 18 (frontend) · Node 20
(Playwright y Lighthouse)

**Primary Dependencies**: las de 002 más **redis-py ≥ 5** (backend), **fakeredis** (solo pruebas),
**@playwright/test** y **lighthouse** + **puppeteer-core** (solo en `tecnologia/pruebas/e2e/`).
Imagen `redis:7-alpine` como servicio de caché.

**Storage**: PostgreSQL 16 (migración `0004`, solo índices) · Redis 7 sin persistencia (caché
desechable, `maxmemory 64mb`, `allkeys-lru`) · volumen `documentos` sin cambios.

**Testing**: pytest (unitarias del adaptador con fakeredis; integración con Redis real si
`REDIS_URL_TEST` está definida, como en el CI) · pytest + PostgreSQL (`EXPLAIN` de la bandeja) ·
Jest sin cambios de alcance · **Playwright** E2E · k6 (EQ-04 con y sin Redis) · Lighthouse (EQ-05).

**Target Platform**: contenedores Linux con Docker Compose (local y servidor); GitHub Actions.

**Project Type**: aplicación web (API REST + SPA) con infraestructura de despliegue.

**Performance Goals**: EQ-04 p95 < 2 s con 20 VU y errores < 1 % (con y sin Redis); EQ-09 sin
regresión; la suite E2E en < 5 min; la lectura en Redis < 5 ms dentro de la red de Compose.

**Constraints**: `docs/` no se modifica; la API sigue sin estado de sesión; Redis solo guarda el
catálogo; secretos fuera del repositorio y de los registros; sin `window.confirm` ni `alert`; el
CD no falla si no hay secretos.

**Scale/Scope**: 1 adaptador y 1 protocolo de caché, 1 orden de invalidación, 1 migración, 1
middleware de cabeceras, Nginx con HTTPS, 2 archivos Compose (local y despliegue), 1 workflow
nuevo (CD) y 1 job nuevo (E2E), 1 paquete de pruebas Node (E2E y Lighthouse), 1 documento de
estrategia de la base de datos.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento en este plan | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | Mismo stack (FastAPI, React, PostgreSQL, Nginx, Docker Compose); `docs/` no se modifica | ⚠️ Redis es un contenedor nuevo del C4 nivel 2: **requiere la enmienda v1.4.0** (DV-11) antes de implementar |
| II. Especificaciones SDD | `spec.md` con 5 historias y 5 clarificaciones; trazado a AC01, AC04, AC05, AC09, EQ-04/05/09, ADR-012/013 | ✅ |
| III. Desarrollo incremental | Fases independientes (E2E, caché, BD, frontend/HTTPS, CD, evidencias); cada una deja el CI en verde | ✅ |
| IV. API REST documentada | No hay endpoints nuevos; el middleware solo agrega `Cache-Control: no-store` por defecto; `/docs` y `/health` siguen igual | ✅ |
| V. Diseño limpio | Protocolo `CacheCatalogo` en `catalog/aplicacion`; `CacheTTL` y `CacheRedis` lo implementan (Adapter); se elige en `dependencias.py` (inyección); `ConsultarCatalogo` no cambia de lógica ni importa `redis` | ✅ |
| VI. Pruebas (NO NEGOCIABLE) | pytest para el adaptador, la caída de Redis, la invalidación, el índice y el middleware; Jest sin regresión; CI con un job E2E nuevo | ✅ Playwright es una **ampliación** que se registra en la enmienda (como Postman) |
| VII. Atributos de calidad | EQ-04 con y sin Redis (k6), EQ-05 con Lighthouse en modo celular, evidencias en `evidencias/EQ-04` y `evidencias/EQ-05` | ✅ |
| VIII. Datos y caché | Qué se cachea (ítems por categoría, órganos, almacenes), invalidación (TTL 300 s, al cargar seeds y manual), efecto medido en EQ-04; migración `0004`; API sin sesión | ✅ con la desviación DV-11 registrada |
| IX. Reglas de dominio | Sin cambios; la E2E confirma el bloqueo del COLOGE sin omitir el nivel | ✅ |
| X. Actores y seguridad | HTTPS en Nginx y redirección en el despliegue: **cierra DT-02**; secretos solo en GitHub Secrets y `.env` del servidor; la clave SSH nunca se imprime | ✅ |
| XI. Español y Conventional Commits | Código, documentos y commits en español | ✅ |

**Conflictos reportados (principio I)**:

1. **Redis (DV-11)**: el C4 nivel 2 no tiene caché y la constitución v1.3.0 (VIII) trata un
   contenedor nuevo como desviación. En 001 la caché en memoria bastó para EQ-04 con una instancia,
   pero el propio análisis de 001 advirtió que con `--scale api=2` cada instancia tiene su copia
   (EQ-09). Se pide la enmienda **v1.4.0** que aprueba Redis como caché **opcional y desactivable**
   del catálogo, sin sesiones, y se mide su efecto en EQ-04. Si Redis no está, el sistema vuelve al
   comportamiento de `docs/` (sin contenedor de caché).
2. **Playwright**: `docs/` no define pruebas del navegador. Se registra como ampliación (igual que
   Postman en v1.1.0); EQ-08 sigue siendo la E2E por la API con pytest.
3. **Lighthouse "CLI"**: EQ-05 nombra Lighthouse en Chrome DevTools. La sesión del SGA vive en
   `sessionStorage` (por pestaña), así que la CLI no puede auditar pantallas con sesión: se usa el
   **mismo paquete `lighthouse`** por su API de Node sobre la pestaña ya autenticada (research §5).
   Mismas auditorías y la misma emulación de celular; no cambia la medida de `docs/`.
4. **DT-02**: la constitución exige cerrarla junto con el despliegue. Este plan incluye las tareas
   de HTTPS; la enmienda v1.4.0 la marca como cerrada por 003.

**Resultado del gate**: aprobado, **condicionado a la enmienda v1.4.0** (DV-11, ampliación
Playwright y cierre de DT-02), que se hace antes de implementar.
**Re-evaluación tras la Fase 1**: aprobado. El diseño mantiene la interfaz de la caché, no agrega
endpoints ni tablas, y Redis queda fuera del camino crítico (fallo → PostgreSQL).

## Arquitectura aplicada

| Parte | Qué cambia en 003 |
|---|---|
| `catalog` | `aplicacion/cache.py` (protocolo `CacheCatalogo`); `infraestructura/cache_redis.py` (adaptador con serialización JSON y "disyuntor" de 30 s); `infraestructura/dependencias.py` elige memoria, Redis o ninguna; `infraestructura/invalidar_cache.py` (orden manual) |
| `core` | `config.py`: `cache_backend`, `redis_url`, `db_pool_size`, `db_max_overflow`; `base_datos.py` usa esos valores; `main.py`: middleware `Cache-Control: no-store` por defecto |
| `seeds` | Al terminar de cargar el catálogo, invalida la caché del catálogo |
| Migraciones | `0004_indices_bandeja.py` (3 índices) y los mismos `Index` en `requests/infraestructura/modelos.py` |
| Nginx | `default.conf.template`: puerto 80 (redirección opcional) y 443 con TLS; cabeceras de caché, gzip y seguridad; script de arranque que genera el certificado autofirmado si falta |
| Compose | Servicio `cache` (Redis); `web` publica 8080 y 8443; `docker-compose.despliegue.yml` para el servidor (imágenes ya cargadas, 80/443, redirección) |
| CI/CD | `ci.yml`: servicio Redis en el job del backend y job `e2e` nuevo; `cd.yml` nuevo |
| Pruebas | `tecnologia/pruebas/e2e/` (Playwright + script de Lighthouse) |

**SOLID y patrones**: Adapter (`CacheRedis`, como `CacheTTL`), sustitución de Liskov (ambas cachés
cumplen el mismo contrato y comparten las mismas pruebas de contrato), inversión de dependencias
(`ConsultarCatalogo` depende del protocolo), inyección en `dependencias.py`. El "disyuntor" es un
Circuit Breaker mínimo: tras un fallo, se deja de consultar Redis 30 s para no sumar su tiempo de
espera a cada petición; se justifica por el caso borde "Redis caído".

## Project Structure

### Documentation (this feature)

```text
specs/003-calidad-final/
├── spec.md
├── plan.md              # este archivo
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cache-catalogo.md      # contrato del protocolo y de las claves de Redis
│   ├── configuracion.md       # variables de entorno nuevas
│   ├── cabeceras-http.md      # Cache-Control, HTTPS y redirección
│   └── despliegue-cd.md       # secretos, disparador y pasos del CD
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
.github/workflows/
├── ci.yml                         # + Redis en backend, + job e2e
└── cd.yml                         # nuevo
tecnologia/
├── docker-compose.yml             # + cache (Redis), web 8443, CACHE_BACKEND/REDIS_URL
├── docker-compose.despliegue.yml  # nuevo: servidor (imágenes, 80/443, REDIRIGIR_HTTPS=si)
├── .env.example                   # + CACHE_BACKEND, REDIS_URL, DB_POOL_SIZE, DB_MAX_OVERFLOW
├── nginx/
│   ├── default.conf.template      # reemplaza default.conf: 80 + 443, cabeceras
│   └── 40-certificado-sga.sh      # genera el certificado autofirmado si falta
├── frontend/Dockerfile            # usa la plantilla y el script; ENV REDIRIGIR_HTTPS=no
├── backend/
│   ├── pyproject.toml             # + redis; dev: + fakeredis
│   ├── estrategia-crecimiento-bd.md
│   ├── migrations/versions/0004_indices_bandeja.py
│   ├── app/core/{config.py, base_datos.py, cabeceras.py}, app/main.py
│   ├── app/modules/catalog/aplicacion/cache.py
│   ├── app/modules/catalog/infraestructura/{cache_redis.py, dependencias.py, invalidar_cache.py}
│   ├── app/modules/requests/infraestructura/modelos.py
│   ├── seeds/cargar.py
│   └── tests/{unitarias,integracion}/…  # caché, índices, cabeceras
└── pruebas/e2e/
    ├── package.json, playwright.config.ts, tsconfig.json
    ├── pruebas/flujo-completo.spec.ts, aislamiento-cologe.spec.ts, cabeceras.spec.ts
    ├── apoyo/sesion.ts
    └── lighthouse/medir-eq05.mjs
evidencias/
├── EQ-04/ (k6 con y sin Redis), EQ-05/ (Lighthouse), E2E/ (reporte de Playwright)
└── README.md
```

**Structure Decision**: se mantiene la estructura de 001 y 002 (`tecnologia/backend`,
`tecnologia/frontend`, `tecnologia/pruebas`). Las pruebas del navegador y Lighthouse van en un
paquete Node propio bajo `tecnologia/pruebas/e2e/` para no mezclar sus dependencias (navegadores)
con las del frontend ni con Jest. El documento de estrategia va junto al backend, fuera de `docs/`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Contenedor Redis fuera del C4 nivel 2 (DV-11) | Con 2 o más instancias (EQ-09) cada proceso tenía su copia del catálogo; una invalidación debe verse en todas | Caché en memoria por instancia: inconsistente entre instancias hasta 300 s y sin invalidación global. Sin caché: p95 de la bandeja 25 veces mayor (evidencia de 001) |
| Paquete Node aparte para E2E | Playwright descarga navegadores y no debe entrar en `npm ci` del frontend ni en la imagen | Dentro de `frontend/`: el job de Jest y la imagen de Nginx instalarían Chromium sin usarlo |
| Lighthouse por su API de Node en vez de la CLI pura | La sesión está en `sessionStorage` por pestaña; la CLI abre una pestaña nueva sin sesión | Cambiar la sesión a cookies o `localStorage`: modifica la seguridad de 001 (principio X) solo para medir |
| Circuit breaker de 30 s en `CacheRedis` | Sin él, con Redis caído cada lectura espera el tiempo de espera del socket | Sin disyuntor: +200 ms por lectura del catálogo mientras Redis esté caído |
