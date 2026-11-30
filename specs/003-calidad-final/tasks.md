# Tasks: Calidad final para el despliegue (incremento 003)

**Input**: documentos de diseño en `specs/003-calidad-final/` (plan.md, spec.md, research.md,
data-model.md, contracts/, quickstart.md)

**Tests**: obligatorios por la constitución (principio VI): pytest en el backend, Jest en el
frontend y, desde este incremento, Playwright para el navegador. En cada historia, las pruebas se
escriben primero y deben fallar antes de implementar.

**Organización**: por historia de usuario; cada fase deja el sistema funcionando y en verde. Al
cerrar cada fase: Ruff, pytest, ESLint, `tsc`, Jest y Playwright; `docker compose up --build -d`;
una prueba rápida con curl; marcar [X]; commit convencional y `git push`.

Rutas: `B/` = `tecnologia/backend/`, `F/` = `tecnologia/frontend/`, `E/` = `tecnologia/pruebas/e2e/`.

**Orden de las fases**: US1, US2, US4 y US5 se implementan primero; **US3 (P1) va al final**
porque mide lo que construyen las demás (EQ-04 con Redis, EQ-05 sobre el frontend con las
cabeceras nuevas, resultado de la E2E).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede hacerse en paralelo (archivos distintos, sin dependencias pendientes)
- **[Story]**: historia de spec.md (US1…US5)

---

## Phase 1: Setup

- [X] T001 Agregar `redis>=5,<6` a las dependencias y `fakeredis>=2.23` a `dev` en `B/pyproject.toml`, e instalarlas en el entorno local
- [X] T002 [P] Crear el paquete `E/` con `package.json` (`@playwright/test`, `lighthouse`, `puppeteer-core`, `typescript`, `@types/node`; scripts `test` y `eq05`), `package-lock.json`, `tsconfig.json`, `playwright.config.ts` (solo Chromium, `workers: 1`, `baseURL` desde `E2E_URL` con `http://localhost:8080` por defecto, reporte HTML y `trace: 'retain-on-failure'`) y `.gitignore` de `playwright-report/` y `test-results/` (research §4)
- [X] T003 [P] Agregar a `tecnologia/.env.example` `CACHE_BACKEND`, `REDIS_URL`, `DB_POOL_SIZE` y `DB_MAX_OVERFLOW` sin secretos, con comentarios (contracts/configuracion.md)

---

## Phase 2: Foundational (bloquea a todas las historias)

- [X] T004 Agregar `cache_backend` (`memoria`|`redis`, por defecto `memoria`), `redis_url`, `db_pool_size` (10, > 0) y `db_max_overflow` (10, ≥ 0) a `B/app/core/config.py`, y usar los dos últimos más `pool_recycle=1800` en `obtener_motor()` de `B/app/core/base_datos.py`, con una prueba en `B/tests/unitarias/test_configuracion_003.py` de los valores por defecto (2 × (10 + 10) ≤ 90, FR-012) y de la validación de `cache_backend` (contracts/configuracion.md, research §6)
- [X] T005 Agregar el servicio `cache` (`redis:7-alpine`, `--save "" --appendonly no --maxmemory 64mb --maxmemory-policy allkeys-lru`, healthcheck `redis-cli ping`, sin puertos publicados) a `tecnologia/docker-compose.yml`; en `api` fijar `CACHE_BACKEND: ${CACHE_BACKEND:-redis}` y `REDIS_URL: redis://cache:6379/0`, `depends_on: cache: service_started`, y nombrar las imágenes `sga-api` y `sga-web` (research §9)

**Checkpoint**: `docker compose up --build -d` levanta db, cache, api y web; `/health` responde.

---

## Phase 3: User Story 1 - Probar el flujo completo en el navegador (Priority: P1) 🎯 MVP

**Goal**: una suite Playwright recorre el flujo de 001 y 002, el aislamiento entre Divisiones y el
bloqueo del COLOGE, y corre en el CI.

**Independent Test**: con Docker Compose levantado, `npx playwright test` en `E/` termina en verde.

- [X] T006 [P] [US1] Crear `E/apoyo/sesion.ts` con `iniciarSesion(browser, usuario)` (contexto nuevo por usuario, formulario de inicio de sesión por etiqueta, espera de la bandeja) y la lectura de `CONTRASENA_DEMO` con error claro si falta (research §4)
- [X] T007 [US1] Escribir `E/pruebas/flujo-completo.spec.ts` en serie: oficial.bim11 registra INT-001 × 2 y envía; cmdte.bim11, jlog.1de y jalm.sinte firman marcando "He revisado el documento" (comprobar que confirmar está deshabilitado antes de marcarla) y el documento muestra 3 sellos; almacenero.sinte despacha 2; oficial.bim11 firma el acta con recibido 1 y observación y ve la diferencia; descarga el PDF (evento `download`), lo verifica → AUTÉNTICO; cambia un byte en Node y lo verifica → ALTERADO (spec US1 escenarios 1–4)
- [X] T008 [P] [US1] Escribir `E/pruebas/aislamiento-cologe.spec.ts`: jlog.2de no ve en su bandeja ni por la dirección directa (`/solicitudes/{id}` → "no encontrada") una solicitud de BIM-11 creada en la misma prueba; oficial.bim11 envía una solicitud de MG-001 y ve el aviso del COLOGE y el estado "Borrador" (spec US1 escenarios 5–6)
- [X] T009 [US1] Ejecutar la suite contra Docker Compose local; ajustar solo selectores o esperas de la prueba (no la aplicación, salvo un defecto real que se documente) hasta tener verde
- [X] T010 [US1] Agregar el job `e2e` a `.github/workflows/ci.yml`: `.env` con valores solo para CI y clave Ed25519 efímera (`python backend/scripts/generar_clave_firma.py`), `docker compose up --build -d`, espera de `/health` (máx. 120 s), `npm ci` y `npx playwright install --with-deps chromium` en `E/`, `npx playwright test`, artefacto `reporte-e2e` con `playwright-report/` y `docker compose logs` si falla (FR-004)

**Checkpoint**: suite en verde local; el job `e2e` del CI en verde.

---

## Phase 4: User Story 2 - Todas las instancias comparten el catálogo (Priority: P1)

**Goal**: caché Redis detrás del mismo protocolo, desactivable y tolerante a fallos.

**Independent Test**: las pruebas de contrato pasan para `CacheTTL` y `CacheRedis`; con Redis
detenido la bandeja responde.

- [X] T011 [P] [US2] Crear `B/app/modules/catalog/aplicacion/cache.py` con el protocolo `CacheCatalogo` y cambiar la anotación de `ConsultarCatalogo.__init__` a `CacheCatalogo | None` en `B/app/modules/catalog/aplicacion/consultar_catalogo.py`, sin cambiar su lógica (contracts/cache-catalogo.md)
- [X] T012 [P] [US2] Escribir `B/tests/unitarias/test_cache_contrato.py`: garantías 1–5 de contracts/cache-catalogo.md parametrizadas para `CacheTTL` y `CacheRedis` (fakeredis; el TTL con reloj inyectable en ambas), con valores `Item`, `Organo`, `Almacen`, `None` y lista vacía (data-model.md §2 Entrada de la caché.Valor)
- [X] T013 [P] [US2] Escribir `B/tests/unitarias/test_cache_redis.py`: garantías 6–8 (dos instancias comparten valores; error de Redis → `calcular()` + advertencia y 30 s sin intentar; `invalidar()` no borra claves ajenas al prefijo) y el formato de clave `sga:catalogo:v1:<tipo>:<argumento>` (data-model.md §2 Entrada de la caché.Clave)
- [X] T014 [US2] Implementar `CacheRedis` en `B/app/modules/catalog/infraestructura/cache_redis.py`: conversión de claves (data-model.md §2 Entrada de la caché.Clave), serialización JSON con etiqueta de tipo (data-model.md §2 Entrada de la caché.Valor), `SET … EX 300` (data-model.md §2 Entrada de la caché.Vida), `SCAN`+`DEL` por prefijo (data-model.md §2 Entrada de la caché.Invalidación), tiempos de espera de 0,2 s, disyuntor de 30 s y `logging.warning` (research §1–§3)
- [X] T015 [US2] Elegir la caché en `B/app/modules/catalog/infraestructura/dependencias.py`: `None` si `catalogo_cache_activa` es false; `CacheRedis` única por proceso si `cache_backend == "redis"` y hay `redis_url` (si no, advertencia y memoria); si no, `CacheTTL` (FR-008)
- [X] T016 [P] [US2] Crear la orden `B/app/modules/catalog/infraestructura/invalidar_cache.py` (`python -m …`) que invalida toda la caché configurada e imprime cuántas claves borró, y llamar a la misma invalidación al final de `B/seeds/cargar.py` sin fallar si Redis no responde (FR-007)
- [X] T017 [US2] Escribir `B/tests/integracion/test_cache_redis_real.py` (se omite si falta `REDIS_URL_TEST`): dos `CacheRedis` sobre el mismo Redis ven la misma invalidación, y `B/tests/integracion/test_catalogo_sin_redis.py`: con `REDIS_URL` a un puerto cerrado la bandeja y `/api/v1/catalogo/items` responden 200 (SC-002, SC-003)
- [X] T018 [US2] Agregar el servicio `redis:7-alpine` y `REDIS_URL_TEST` al job `backend` de `.github/workflows/ci.yml`
- [X] T019 [US2] Prueba rápida en Docker: `--scale api=2`, claves en `redis-cli --scan`, orden de invalidación, `docker compose stop cache` y la bandeja responde

**Checkpoint**: pytest en verde con y sin Redis real; Compose usa Redis.

---

## Phase 5: User Story 4 - La base de datos y el frontend preparados para crecer (Priority: P2)

**Goal**: índices de la bandeja, pool configurable, estrategia documentada, cabeceras para CDN y
HTTPS (cierre de DT-02).

**Independent Test**: `EXPLAIN` de la bandeja sin `Seq Scan` con 10 000 solicitudes; Playwright
verifica las cabeceras; `https://localhost:8443/health` responde.

- [X] T020 [P] [US4] Escribir `B/tests/integracion/test_indices_bandeja.py`: inserta 10 000 solicitudes de una unidad (SQL masivo en la base de pruebas), `ANALYZE`, y comprueba que el plan JSON de la consulta de `listar_paginado` sin filtro de estado no contiene `Seq Scan` sobre `requerimiento` (SC-006); y que `alembic downgrade -1`/`upgrade head` dejan los índices como estaban
- [X] T021 [US4] Crear `B/migrations/versions/0004_indices_bandeja.py` con `ix_requerimiento_unidad_creado`, `ix_requerimiento_gran_unidad_creado` e `ix_requerimiento_almacen_creado` y su `downgrade`, y declarar los mismos `Index` en `B/app/modules/requests/infraestructura/modelos.py` (data-model.md §1 Índices de la bandeja)
- [X] T022 [P] [US4] Escribir `B/tests/integracion/test_cabeceras_api.py` (respuestas de `/api/v1/*` sin `Cache-Control` propio reciben `no-store`; el catálogo conserva `private, max-age=300`) e implementar el middleware en `B/app/core/cabeceras.py` registrado en `B/app/main.py` (contracts/cabeceras-http.md)
- [X] T023 [P] [US4] Escribir `B/estrategia-crecimiento-bd.md`: índices actuales y nuevos con su consulta, pool (`instancias × (pool + overflow) ≤ max_connections − 10`), particionado por rango de fecha del historial y de los movimientos (disparador, compatibilidad con la cadena de auditoría ADR-005, RF06 y RN07), réplicas de lectura (solo consultas y reportes; el stock y las firmas siempre en la primaria por ADR-003), `CREATE INDEX CONCURRENTLY` para producción y cuándo considerar PgBouncer (FR-013)
- [X] T024 [P] [US4] Escribir `E/pruebas/cabeceras.spec.ts`: `/` con `no-cache`; un archivo de `/assets/` (leído del HTML) con `public, max-age=31536000, immutable`; `/assets/no-existe.js` → 404; `/api/v1/catalogo/items` sin token no es `public`; `X-Content-Type-Options: nosniff` (SC-007)
- [X] T025 [US4] Reemplazar `tecnologia/nginx/default.conf` por `tecnologia/nginx/default.conf.template`: servidor 80 con `set $redirigir "${REDIRIGIR_HTTPS}"` y `return 301` si es `si`; servidor 443 `ssl` con `/etc/nginx/certs/sga.crt|key` y TLS 1.2/1.3; ambos con las rutas actuales, `gzip`, las cabeceras de caché y de seguridad de contracts/cabeceras-http.md y HSTS solo en 443
- [X] T026 [US4] Crear `tecnologia/nginx/40-certificado-sga.sh` (genera con `openssl` un certificado autofirmado de 365 días con CN `${SGA_DOMINIO:-localhost}` si falta) y actualizar `F/Dockerfile` (`apk add openssl`, copia de la plantilla a `/etc/nginx/templates/` y del script a `/docker-entrypoint.d/`, `ENV REDIRIGIR_HTTPS=no`, `EXPOSE 80 443`) y `tecnologia/docker-compose.yml` (`web` publica `8080:80` y `8443:443`)
- [X] T027 [US4] Prueba rápida: `docker compose up --build -d`; `curl -I` de `/` y de un archivo de `/assets/`; `curl -kfsS https://localhost:8443/health`; contenedor `web` con `REDIRIGIR_HTTPS=si` responde 301 en el puerto 80; Playwright completo en verde

**Checkpoint**: índices y cabeceras verificados; HTTPS disponible.

---

## Phase 6: User Story 5 - Desplegar automáticamente en un servidor (Priority: P2)

**Goal**: CD por SSH que se omite sin secretos.

**Independent Test**: sin secretos, el workflow `CD` termina en verde con el aviso de omisión.

- [X] T028 [P] [US5] Crear `tecnologia/docker-compose.despliegue.yml` autónomo: los mismos servicios con `image: sga-api:latest`/`sga-web:latest` y `pull_policy: never`, sin `build`, `web` en `80:80` y `443:443` con `REDIRIGIR_HTTPS: si`, `SGA_DOMINIO` desde `.env` y `./certs` montado en `/etc/nginx/certs`, `db` sin puertos publicados (contracts/despliegue-cd.md)
- [X] T029 [US5] Crear `.github/workflows/cd.yml` según contracts/despliegue-cd.md y research §9: `workflow_run` de `CI` en `main` con éxito y `workflow_dispatch`; paso que detecta los secretos obligatorios sin imprimirlos y lista los que faltan por nombre; `docker compose build`; despliegue por `ssh`/`scp` con clave en archivo `600`, etiquetado previo de las imágenes vigentes como `sga-api:anterior`/`sga-web:anterior`, `docker save | gzip | ssh docker load`, `up -d --no-build --remove-orphans` y verificación de `https://localhost/health` con reintentos (60 s); si falla, reetiquetar `anterior` como `latest`, volver a levantar y terminar en rojo (spec, Edge Cases); `permissions: contents: read`
- [X] T030 [US5] Validar los dos workflows con `actionlint` (o `docker run rhysd/actionlint`) y `docker compose -f tecnologia/docker-compose.despliegue.yml config` con un `.env` de ejemplo; tras el push, confirmar que el CI queda en verde (el CD solo corre en `main`)

**Checkpoint**: workflows válidos; ningún secreto en archivos ni registros (FR-020).

---

## Phase 7: User Story 3 - Medir EQ-04, EQ-05 y EQ-09 con evidencia (Priority: P1)

**Goal**: reportes de Lighthouse, k6 con y sin Redis y de la E2E en `evidencias/`.

**Independent Test**: `evidencias/EQ-05/` tiene los tres reportes y el resumen; `evidencias/EQ-04/`
tiene las tres corridas; `evidencias/README.md` los resume.

- [X] T031 [US3] Crear `E/lighthouse/medir-eq05.mjs` (research §5): Chromium de Playwright con `puppeteer-core`, inicio de sesión de oficial.bim11 en la misma pestaña, auditoría en modo celular de inicio de sesión, nueva solicitud y bandeja; guarda `.report.html`/`.report.json` y `resumen-eq05.json` (puntajes y campos del formulario) en `evidencias/EQ-05/` (data-model.md §3 Reportes de evidencia)
- [X] T032 [US3] Ejecutar la medición EQ-05; si alguna pantalla queda < 80 en accesibilidad o buenas prácticas, corregir la causa en `F/src/` o en Nginx (con su prueba Jest si es lógica) y medir de nuevo; si no se puede corregir, registrarlo como no cumplido con su motivo
- [X] T033 [US3] Repetir EQ-04 con `tecnologia/pruebas/k6/eq04_rendimiento.js` reiniciando la base antes de cada corrida: Redis, memoria (`CACHE_BACKEND=memoria`) y sin caché (`CATALOGO_CACHE_ACTIVA=false`), y EQ-09 con `--scale api=2` y Redis; guardar los resúmenes en `evidencias/EQ-04/` y `evidencias/EQ-09/` (data-model.md §3 Reportes de evidencia)
- [X] T034 [US3] Guardar la salida de la suite Playwright (con su duración total, SC-001 < 5 min) en `evidencias/E2E/resultado-e2e.txt` y su reporte HTML en `evidencias/E2E/reporte/`
- [X] T035 [US3] Actualizar `evidencias/README.md`: EQ-05 con Lighthouse (puntajes por pantalla y campos), EQ-04/EQ-09 con Redis frente a memoria y sin caché, la suite E2E, y el cierre de DT-02 (FR-021)

**Checkpoint**: evidencias completas y enlazadas.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T036 [P] Actualizar `tecnologia/docker-compose.yml` (comentario de cabecera), `README.md` (Redis, HTTPS, E2E, Lighthouse, CD y comandos) y `specs/001-flujo-solicitud`/`002` solo si citan algo que cambió (no `docs/`)
- [X] T037 Ejecutar toda la validación de quickstart.md (Ruff, pytest, ESLint, `tsc`, Jest, Playwright, Compose con HTTPS) y la colección Newman sin regresiones. Newman: 82 de 82 aserciones ([newman-003.html](../../evidencias/NEWMAN/newman-003.html)). En la colección, el paso del PDF comprueba solo la descarga (200, `application/pdf`, firma `%PDF-`) y el código de verificación `SGA-…`; la verificación AUTENTICO del PDF descargado la cubren pytest (`test_eq02_pdf.py`, `test_verificar_pdf.py`), Jest de la API (`integridad.test.ts`) y Playwright (`flujo-completo.spec.ts`), porque Newman no puede reenviar los bytes binarios de un archivo descargado
- [X] T038 Revisar que ningún archivo versionado contiene secretos (`git grep` de claves, contraseñas y `PRIVATE KEY`) y que `.gitignore` cubre `certs/`, `playwright-report/` y `test-results/`

---

## Phase 9: Refuerzo del Sprint 2 (pedido de la autora del 2026-11-29)

**Goal**: Jest para las reglas de negocio por la API (actividad 7) y el análisis de la base de
datos y de la caché (actividad 5). Constitución v1.5.0 (Jest + Supertest como complemento externo).

**Independent Test**: `npm test` en `tecnologia/pruebas/jest-api/` en verde contra Docker Compose, con
reportes en `evidencias/EQ-07/jest-api/`; `docs-sprint2/BD-y-cache.md` con los EXPLAIN y las
mediciones de k6 enlazadas.

- [X] T039 Enmendar la constitución a v1.5.0: Jest + Supertest por HTTP como ampliación; el backend no se prueba internamente con Jest (`.specify/memory/constitution.md`)
- [X] T040 [P] Crear `tecnologia/pruebas/jest-api/` (Jest + ts-jest + Supertest + jest-junit, `jest.config.cjs`, `tsconfig.json`) con la biblioteca `apoyo/api.ts` (contraseña por `CONTRASENA_DEMO`, URL por `API_URL`)
- [X] T041 [P] Escribir las suites de `tecnologia/pruebas/jest-api/pruebas/`: sesión (200/401), registro y envío (422 sin ítems, cantidad 0, ítem repetido), RN03 (409 `REQUIERE_COLOGE`), conducto regular (orden, 409 doble firma, 404 otra División, 422 sin `documento_revisado`), stock (409 `STOCK_INSUFICIENTE`, descuento), integridad (INTEGRA, PDF AUTENTICO/ALTERADO) y anulación (solo desde BORRADOR)
- [X] T042 Ejecutar la suite con cobertura y guardar `resultados-junit.xml` y `cobertura/` en `evidencias/EQ-07/jest-api/`
- [X] T043 Agregar el job `jest-api` a `.github/workflows/ci.yml` (Docker Compose, espera de `/health`, `npm ci`, `npm run test:cov`, artefacto con los reportes)
- [X] T044 Crear `tecnologia/pruebas/k6/medir-eq04-003.sh` y medir EQ-04 sin caché, con caché en memoria y con Redis, y EQ-09 con Redis, registrando `pg_stat_database` y los aciertos de Redis en `evidencias/EQ-04/analisis-bd-cache-003.json`
- [X] T045 Crear `tecnologia/pruebas/sql/explain-consultas-criticas.sh` y guardar el `EXPLAIN (ANALYZE, BUFFERS)` de la bandeja paginada, el detalle, el catálogo y el stock, antes y después de los índices de 0004, en `evidencias/EQ-04/explain-003/`
- [X] T046 Escribir `docs-sprint2/BD-y-cache.md` (consultas críticas y sus EXPLAIN, pool, transacciones y bloqueos de ADR-003, estrategia de caché y lo que nunca se cachea, comparación medida con k6 y tasa de aciertos, estrategia de crecimiento) y enlazarlo desde `docs-sprint2/SPRINT-2.md` y `README.md`
- [X] T047 Actualizar `docs-sprint2/SPRINT-2.md`: actividad 7 (Jest valida las reglas de negocio por la API y la interfaz en el frontend; pytest prueba el backend internamente) y actividad 5 (enlace a BD-y-cache.md)

---

## Dependencies & Execution Order

- **Setup (F1)** → **Foundational (F2)** → historias.
- **US1 (F3)** depende de F2 (Compose con Redis levantado). Es independiente de US2/US4/US5.
- **US2 (F4)** depende de F2. **US4 (F5)** depende de F2; T024 depende de T002.
- **US5 (F6)** depende de T005 (nombres de imagen) y T026 (HTTPS en `web`).
- **US3 (F7)** depende de US1, US2 y US4 (mide sus resultados).
- **Polish (F8)** al final.
- **Refuerzo (F9)**: T042 y T043 necesitan Docker Compose libre (después de T044, que reinicia la base); T046 usa los resultados de T044 y T045.

Dentro de cada historia: pruebas primero (deben fallar), luego implementación, luego prueba rápida.

## Parallel Example

```text
US2: T011, T012 y T013 en paralelo (archivos distintos); después T014 → T015 → T016/T017.
US4: T020, T022, T023 y T024 en paralelo; después T021, T025 → T026 → T027.
```

## Implementation Strategy

1. **MVP**: F1 + F2 + US1 → la suite del navegador en verde en el CI (la evidencia más visible).
2. US2 (Redis) → US4 (BD, CDN, HTTPS) → US5 (CD) → US3 (mediciones con todo integrado).
3. Cada fase termina con las pruebas, Compose, prueba rápida, [X], commit y push.
