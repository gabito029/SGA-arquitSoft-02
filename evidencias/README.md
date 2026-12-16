# Evidencias de los atributos de calidad — incrementos 001 a 007

Resultados de los escenarios de calidad de
[docs/01-analisis-de-sistema/08-escenarios-atributos-calidad.md](../docs/01-analisis-de-sistema/08-escenarios-atributos-calidad.md)
(EQ-01 a EQ-09), medidos el 2026-11-24 en la rama `001-flujo-solicitud`. El entorno fue Docker
Compose en un solo equipo (Windows 11, 16 núcleos lógicos, 15,4 GB de RAM), con PostgreSQL 16, una
instancia de la API (un proceso uvicorn) y Nginx. k6 v2.4.0 corrió en el mismo equipo. Por
desviación aprobada en la constitución v1.2.0, las pruebas de carga usan **k6 en lugar de Locust**
y conservan el estímulo y las medidas de `docs/`.

> **Incremento 003 (2026-11-29):** EQ-04 y EQ-09 se midieron de nuevo con la caché compartida en
> Redis, EQ-05 se midió con Lighthouse y se agregaron la suite E2E en el navegador y la suite Jest
> de reglas de negocio por la API. Ver [Incremento 003](#incremento-003-calidad-final-para-el-despliegue).
> La tabla de abajo conserva los resultados de 001 y 002.
>
> **Incremento 004 (2026-12-01), en producción** (https://sga.bluescreen404.me): EQ-06 con Uptime
> Kuma, EQ-04, EQ-09 y el estrés completo de 2 000 VU contra el sistema desplegado. Ver
> [Incremento 004](#incremento-004-producción).
>
> **Incremento 005 (2026-12-02), en local:** autorización del COLOGE y aprobación automática. EQ-08
> se mide con el flujo de material de guerra que pide `docs/` y EQ-07 con el cambio de umbrales. Ver
> [Incremento 005](#incremento-005-cologe-y-aprobación-automática).
>
> **Incremento 006 (2026-12-15), en local:** paneles, administrador, balanceo, autoescalado y caché
> del resumen. Cierre del Sprint 2 con la lista de lo no implementado. Ver
> [Incremento 006](#incremento-006-paneles-administrador-y-autoescalado).

## Resumen por escenario

| Escenario | Cómo se probó | Herramienta | Métrica objetivo | Resultado obtenido | ¿Cumple? | Evidencia |
|---|---|---|---|---|---|---|
| **EQ-01** Seguridad | Matriz de cada usuario (12, de la jurisdicción y de fuera de ella) × cada acción (enviar, firmar, rechazar, despachar, acta) × cada estado. También sin token, consultas ajenas, borradores y usuarios sin jurisdicción. Además, la colección de Postman | pytest + httpx; Newman | 100 % de los intentos no autorizados rechazados | 536 de 536 casos (100 %): 351 acciones denegadas (403/404/409), 9 permitidas, 108 consultas ajenas con 404, 9 sin token con 401. Newman: 67 de 67 aserciones | ✅ Sí | [resumen-eq01.json](EQ-01/resumen-eq01.json) · [newman-001.html](EQ-01/newman-001.html) |
| **EQ-02** Integridad | Con el disparador de inmutabilidad desactivado dentro de la prueba, se alteran 11 datos firmados (recibido, solicitado, despachado, observación, firmante, fecha, decisión, bytes de la firma, huella) y se llama a `/verificacion`. También se descartan falsos positivos después del despacho y del acta | pytest + cryptography (Ed25519) | 100 % de las alteraciones detectadas | 14 de 14 casos: 11 alteraciones dan ALTERADA en el nivel exacto y 3 etapas sin alteración dan INTEGRA. En 002, el PDF firmado: auténtico → AUTENTICO; un byte o una cantidad cambiada → ALTERADO ([ver abajo](#incremento-002-eq-02-con-el-pdf-verificable)) | ✅ Sí | [resumen-eq02.json](EQ-02/resumen-eq02.json) |
| **EQ-03** Consistencia del inventario | Dos hilos con conexiones propias despachan 7 + 7 de un ítem con stock 10, mientras se retiene el bloqueo para forzar el choque. Se repite 3 veces y una consulta SQL compara el stock con Σ movimientos | pytest + PostgreSQL | 0 diferencias entre stock y movimientos; stock nunca negativo | 3 de 3 corridas: un 201 y un 409 `STOCK_INSUFICIENTE`, stock final 3, 0 diferencias | ✅ Sí | [resumen-eq03.json](EQ-03/resumen-eq03.json) |
| **EQ-04** Rendimiento | 20 VU durante 5 min con 1 s de pausa: 60 % bandeja, 30 % detalle y 10 % registro. Una corrida con la caché del catálogo activa y otra con `CATALOGO_CACHE_ACTIVA=false` | k6 | p95 < 2 s con 20 usuarios; errores < 1 % | Con caché: p95 **40,8 ms**, 19,5 req/s, 0 % de errores. Sin caché: p95 **1 010 ms**, 14,8 req/s, 0 % de errores. La mezcla aún no incluye "firmar" (el estímulo de `docs/` sí): queda para la corrida formal de 002 | ✅ Sí (en ambas corridas) | [k6-resumen-001.json](EQ-04/k6-resumen-001.json) · [sin caché](EQ-04/k6-resumen-001-sin-cache.json) · [análisis](EQ-04/analisis-bd-cache-001.json) |
| **EQ-05** Usabilidad | 001: pruebas Jest del formulario (máximo 5 campos), etiquetas, foco visible, contraste y vista a 360 px. **003: Lighthouse en modo celular** sobre inicio de sesión, registro y bandeja | Jest; Lighthouse 13 | Máximo 5 campos; Lighthouse ≥ 80 en accesibilidad y buenas prácticas (modo celular) | 003, por HTTPS: **100 y 100** en las tres pantallas; formulario de registro con **3 campos**. Por HTTP local: 100 y 81 (la única auditoría fallida es "No usa HTTPS") | ✅ Sí | [resumen-eq05.json](EQ-05/resumen-eq05.json) · [reportes](EQ-05/) |
| **EQ-06** Disponibilidad | No se ejecutó en 001 (la API tiene `restart: always` y un healthcheck en Compose) | Uptime Kuma + `docker kill` (previsto) | Vuelve a responder en menos de 1 min | Pendiente para 002. Dato relacionado: tras la saturación de la prueba de estrés, `/health` respondió en cuanto se cortó la carga | ⏳ Pendiente | — |
| **EQ-07** Mantenibilidad | Cobertura de los módulos críticos y análisis estático. El umbral del COLOGE se lee de la configuración (`UMBRAL_MONTO_ALTO`) y una prueba lo cambia sin tocar el código. La prueba formal del cambio de regla es de 002 | pytest-cov, Jest, Ruff, ESLint | Cobertura ≥ 60 % en los módulos críticos; 0 errores de análisis | pytest 98,4 % (requests 99 %, rules 100 %, signing 97 %, inventory 99 %). Jest 100 % de líneas en `src/logica`, `src/auth` y `src/api`. Ruff y ESLint con 0 errores | ✅ Sí (cobertura y análisis) · ⏳ cambio de regla formal en 002 | [cobertura por módulo](EQ-07/cobertura-por-modulo-001.txt) · [HTML backend](EQ-07/backend-cobertura-html/index.html) · [HTML frontend](EQ-07/frontend-cobertura-html/index.html) · [ruff](EQ-07/ruff-001.txt) · [eslint](EQ-07/eslint-001.txt) |
| **EQ-08** Trazabilidad | Se recorre el flujo completo (envío, visto bueno, conformidad, aprobación, despacho, acta). `/historial` y una consulta SQL confirman usuario, rol, órgano y fecha. Se recalcula la cadena de auditoría y se comprueba que no hay endpoints de escritura sobre el historial. Adaptado a 001: sin el nivel del COLOGE | pytest + PostgreSQL; Newman | 100 % de las firmas y rechazos con usuario, órgano y fecha | 6 de 6 pasos (100 %), cadena de auditoría íntegra, 0 endpoints de escritura (DELETE/PUT/PATCH/POST responden 405) | ✅ Sí (adaptado a 001) | [resumen-eq08.json](EQ-08/resumen-eq08.json) · [newman-001.html](EQ-08/newman-001.html) |
| **EQ-09** Escalabilidad | 40 VU durante 5 min con la mezcla de EQ-04: primero con 1 instancia y luego con `docker compose up --scale api=2`, con Nginx repartiendo (5 882 / 5 743 peticiones por instancia) | k6 + Nginx | Con 2 instancias y 40 usuarios, p95 < 2 s | 1 instancia: p95 **58,8 ms**, 38,7 req/s. 2 instancias: p95 **48,2 ms**, 38,6 req/s, 0 % de errores (un máximo aislado de 7 s) | ✅ Sí | [1 instancia](EQ-09/k6-eq09-1-instancia.json) · [2 instancias](EQ-09/k6-eq09-2-instancias.json) |
| **Estrés** (constitución, principio VII) | Carga progresiva 50 → 200 → 500 → 1 000 → 2 000 VU (1 min de subida y 2 min de meseta por escalón) | k6 | Registrar p95, errores y punto de quiebre | Llegó a **2 000 VU** activos (848 de 960 s; 52 197 iteraciones). **Punto de quiebre: ~80–100 VU**, donde el throughput se estanca en ~70 req/s. Latencia media estimada: 0,03 s (50 VU), 1,8 s (200), 5,9 s (500), 13,9 s (1 000), 34 s (2 000). 0 errores registrados. Ver la nota abajo | ⚠️ Registrado (interrumpido al 88 %) | [análisis](ESTRES/estres-2000-analisis.json) · [progreso de k6](ESTRES/k6-estres-progreso.log) |

**Nota sobre la prueba de estrés.** A los 848 s, con los 2 000 VU activos, Claude Code detuvo la
corrida porque el equipo se quedó con poca memoria (k6 ocupaba ~770 MB junto a Docker). k6 se cerró
a la fuerza y no alcanzó a escribir su `--summary-export`. Por eso no hay p95 por escalón: el
throughput sale del registro de progreso de k6 (una línea por segundo) y la latencia media se
estima con la ley de Little (VU / throughput − 1 s de pausa). La degradación se debe a la CPU de la
API, no a la base de datos. Hay un solo proceso uvicorn, que se estabiliza en 125–150 % de CPU,
mientras PostgreSQL se mantiene entre 11 % y 37 %. Para la corrida formal de 002 conviene: correr
k6 en otra máquina, usar varios workers o instancias de la API y exportar un resumen por escalón.

## Análisis de la base de datos y de la caché

Fuentes: diferencias de `pg_stat_database` antes y después de cada corrida, `pg_stat_user_tables`
y `EXPLAIN (ANALYZE, BUFFERS)` de la bandeja. Están en
[analisis-bd-cache-001.json](EQ-04/analisis-bd-cache-001.json).

**Caché del catálogo (EQ-04, 20 VU).** La caché en memoria con un TTL de 300 s guarda los órganos,
los almacenes y los ítems activos. La bandeja y el detalle la consultan por cada solicitud que
muestran: unidad, Gran Unidad y almacén.

| Medida | Con caché | Sin caché | Efecto de la caché |
|---|---|---|---|
| p95 global | 40,8 ms | 1 010 ms | 25 veces menor |
| p95 bandeja (20 solicitudes por página) | 34,2 ms | 1 088,7 ms | 32 veces menor |
| p95 detalle | 28,0 ms | 172,4 ms | 6 veces menor |
| p95 registro | 61,2 ms | 363,3 ms | 6 veces menor |
| Throughput | 19,5 req/s | 14,8 req/s | +31 % |
| Filas obtenidas en PostgreSQL por petición | 8,6 | 158,4 | 18 veces menos |
| Bloques leídos (caché de PostgreSQL) por petición | 122 | 347 | 2,8 veces menos |
| Errores | 0 % | 0 % | — |

Con 20 VU y 1 s de pausa, el máximo teórico es ~20 req/s. Con caché el sistema queda en ese techo
(19,5); sin caché baja a 14,8 porque cada iteración dura más (p95 de 1 s). La caché es lo que
mantiene la bandeja muy por debajo de la meta de 2 s, y conviene conservarla en 002. Advertencia:
es por proceso, así que con `--scale api=2` cada instancia tiene la suya. Sirve porque el catálogo
es casi estático; si cambiara a menudo, habría que invalidarla o usar una caché compartida.

**PostgreSQL.**

- **Lecturas de disco: 0 a 5** en todas las corridas, con un acierto de caché de PostgreSQL del
  **99,99 %**: todo el trabajo se resuelve en memoria y la base no es el cuello de botella, ni
  siquiera con 2 000 VU (CPU de la base entre 11 % y 37 %).
- **~2 transacciones por petición** en todas las corridas: las Unidades de Trabajo no se fragmentan
  al aumentar la carga.
- **La bandeja hace Seq Scan.** Las pruebas de carga dejaron 9 469 solicitudes, todas de BIM-11. La
  consulta `WHERE unidad_id = … ORDER BY creado_en DESC, id LIMIT 20` recorre toda la tabla
  (230 bloques, 3,6 ms) porque el índice `(unidad_id, estado, creado_en DESC)` no sirve para ese
  orden cuando no se filtra por estado. El efecto ya se nota: las filas recorridas por petición
  pasaron de 1 644 (con 640 solicitudes) a 10 540 (con 8 319). Esa cifra crece de forma lineal con
  la tabla. Recomendación para 002: un índice `(unidad_id, creado_en DESC, id)` (y los
  equivalentes por `gran_unidad_id` y `almacen_id`), y medir de nuevo.
- `requerimiento` acumula 111 627 Seq Scans y `item_requerimiento` 19 691, frente a 95 812 y
  781 508 usos de índice. Los catálogos (`organo`, `almacen`, `item`) se leen casi siempre por
  índice, aunque con la caché activa esas lecturas bajan mucho.

**Observaciones.** Las corridas se hicieron sobre la base de datos de la demo. Por eso cada corrida
empezó con más solicitudes que la anterior (de 640 a 8 319). Eso favorece un poco a la corrida con
caché, que se hizo antes que la sin caché, pero no explica una diferencia de 25 veces. Las
solicitudes creadas por k6 quedan en esa base.

## Incremento 002: EQ-02 con el PDF verificable

Medido el 2026-11-25 en la rama `002-documento-firmado`, en el mismo entorno (Docker Compose, una
instancia de la API). Con esto se cierra la parte de EQ-02 que en 001 quedaba pendiente por DT-01.

| Caso | Cómo se probó | Resultado | Evidencia |
|---|---|---|---|
| PDF descargado tal cual | `GET /requerimientos/{id}/documento.pdf` y luego `POST /documentos/verificacion` con los mismos bytes | **AUTENTICO**, con el código, el requerimiento, la fecha de emisión y los sellos | [requerimiento-autentico.pdf](EQ-02/pdf-002/requerimiento-autentico.pdf) · [verificacion-autentico.json](EQ-02/pdf-002/verificacion-autentico.json) |
| El mismo PDF con un byte cambiado | Se invierte un bit del byte central (posición 1729; `cmp -l` muestra una sola diferencia) | **ALTERADO**: "fue modificado después de su emisión" | [requerimiento-un-byte-cambiado.pdf](EQ-02/pdf-002/requerimiento-un-byte-cambiado.pdf) · [verificacion-alterado.json](EQ-02/pdf-002/verificacion-alterado.json) |
| Cantidad firmada cambiada en la BD | Se cambia `cantidad_solicitada` de un ítem firmado (con el disparador desactivado en la prueba) y se sube el PDF original | **ALTERADO**: "los datos firmados fueron alterados" | `tests/integracion/test_eq02_pdf.py` (8 de 8) |
| Sin código, no-PDF, vacío, > 5 MB, ajeno, sin sesión | Pruebas de integración y unitarias (`test_verificar_pdf.py`, 9 de 9, con Ed25519 real) | ALTERADO sin código; 422; 404; 401 | `tests/integracion/test_eq02_pdf.py` |

**Tiempos (SC-006, < 3 s):** la descarga del PDF tardó 0,07 s (primera emisión) y la verificación
0,03 s, medidos por la API a través de Nginx. Dos descargas sin firmas nuevas devolvieron los mismos
bytes (SHA-256 `fb7b7abf…7d57`) y el mismo código de verificación.

Los datos del PDF son ficticios (seeds de demostración). El PDF está firmado con la clave del entorno
local; la clave privada no se versiona.

## Otras evidencias

- [SC-009](SC-009/LEEME.md): ensayo de los pasos 1 a 10 del quickstart por la API. Falta
  cronometrar el ensayo desde la web.
- Comandos para reproducir: `k6 run -e CONTRASENA=… --summary-export ../../evidencias/EQ-04/k6-resumen-001.json k6/eq04_rendimiento.js`
  desde `tecnologia/pruebas/` (para EQ-09 y el estrés, el mismo comando con `k6/eq09_escalabilidad.js`
  y `k6/estres_2000.js`). La caché se desactiva con `CATALOGO_CACHE_ACTIVA=false` en el entorno de la
  API, y la segunda instancia se levanta con `docker compose up -d --scale api=2 api`.

## Incremento 003: calidad final para el despliegue

Medido el 2026-11-29 en la rama `003-calidad-final`, en el mismo equipo, con Docker Compose:
PostgreSQL 16, **Redis 7** (caché compartida del catálogo, DV-11), la API y Nginx con **HTTPS**
(DT-02 cerrada). El análisis completo de la base de datos y de la caché está en
[`docs-sprint2/BD-y-cache.md`](../docs-sprint2/BD-y-cache.md).

### EQ-04 y EQ-09 con la caché compartida

La base se reinició antes de cada corrida ([`medir-eq04-003.sh`](../tecnologia/pruebas/k6/medir-eq04-003.sh)).
EQ-04 usa 20 usuarios durante 5 min con una instancia; EQ-09, 40 usuarios con 2 instancias.

| Corrida | p95 | p95 bandeja | Throughput | Errores | Filas obtenidas por petición | Aciertos de Redis | ¿Cumple p95 < 2 s? | Evidencia |
|---|---|---|---|---|---|---|---|---|
| EQ-04 sin caché | 687,3 ms | 863,2 ms | 16,9 req/s | 0 % | 101,1 | — | ✅ | [k6](EQ-04/k6-resumen-003-sin-cache.json) |
| EQ-04 caché en memoria | 33,0 ms | 27,2 ms | 19,6 req/s | 0 % | 42,0 | — | ✅ | [k6](EQ-04/k6-resumen-003-memoria.json) |
| EQ-04 caché en Redis | **40,4 ms** | 35,7 ms | 19,5 req/s | 0 % | 40,4 | 99,97 % | ✅ | [k6](EQ-04/k6-resumen-003-redis.json) |
| EQ-09 2 instancias con Redis | **55,9 ms** | — | 38,9 req/s | 0 % | 55,2 | 99,99 % | ✅ | [k6](EQ-09/k6-eq09-003-2-instancias-redis.json) |

Detalle de PostgreSQL y de Redis en [`analisis-bd-cache-003.json`](EQ-04/analisis-bd-cache-003.json).

**Hallazgo y corrección.** La primera corrida con Redis dio p95 de **3 447 ms** (no cumplía):
la bandeja hacía ~80 lecturas a Redis por página, una por fila
([evidencia](EQ-04/analisis-bd-cache-003-antes-memoria-peticion.json)). Se agregó una memoria de
la petición delante de la caché compartida y la página pasó a 4 lecturas. Las cifras de la tabla
son posteriores a esa corrección.

**Redis caído.** Con `docker compose stop cache` y 2 instancias, la bandeja siguió respondiendo 200.
La primera petición de cada instancia tardó 4 a 8 s (la resolución DNS del host caído) y las
siguientes ~50 ms, porque la API deja de consultar Redis y lo sondea en segundo plano. Al volver
Redis, la caché se reanudó sola.

### Índices de la bandeja (migración 0004)

`EXPLAIN (ANALYZE, BUFFERS)` con 11 168 solicitudes, en una transacción que termina en `ROLLBACK`
([salida completa](EQ-04/explain-003/explain-consultas-criticas.txt)):

| Consulta | Sin los índices de 0004 | Con los índices de 0004 |
|---|---|---|
| Bandeja de la unidad, página 1 | Seq Scan + sort: 5,75 ms | Index Scan: 0,51 ms |
| Bandeja de la División, página 1 | Seq Scan + sort: 5,37 ms | Index Scan: 0,67 ms |
| Bandeja del almacén, página 50 | Seq Scan + sort: 8,45 ms | Index Scan: 0,75 ms |

La prueba `test_indices_bandeja.py` lo comprueba en el CI con 10 000 solicitudes (SC-006).

### EQ-05 con Lighthouse

Script [`medir-eq05.mjs`](../tecnologia/pruebas/e2e/lighthouse/medir-eq05.mjs): el paquete
`lighthouse` (las mismas auditorías que DevTools) por su API de Node, en modo celular, con la
sesión iniciada en la misma pestaña (la sesión vive en `sessionStorage`; constitución v1.4.0).

| Pantalla | Accesibilidad | Buenas prácticas | Rendimiento | SEO | Reporte |
|---|---|---|---|---|---|
| Inicio de sesión | 100 | 100 | 100 | 100 | [HTML](EQ-05/inicio-sesion.report.html) |
| Registro de solicitud | 100 | 100 | 91 | 100 | [HTML](EQ-05/nueva-solicitud.report.html) |
| Bandeja | 100 | 100 | 91 | 100 | [HTML](EQ-05/bandeja.report.html) |

Medido por `https://localhost:8443`. Por `http://localhost:8080`, buenas prácticas dio 81 en las
tres pantallas, por la auditoría "No usa HTTPS": cumple igual, y con HTTPS sube a 100. El
formulario de registro tiene 3 campos (máximo 5).

### Pruebas E2E en el navegador (Playwright)

9 de 9 por HTTP (31 s) y 9 de 9 por HTTPS (27 s), solo Chromium: flujo completo (registro, tres
firmas con la revisión del documento, despacho, acta con diferencia, PDF AUTÉNTICO y ALTERADO),
aislamiento entre Divisiones, bloqueo del COLOGE y cabeceras de caché. También corre en el CI
(job `e2e`). [Salida](E2E/resultado-e2e.txt) · [reporte HTML](E2E/reporte/index.html).

### Reglas de negocio por la API (Jest + Supertest)

27 de 27 pruebas contra el sistema levantado (constitución v1.5.0): sesión, validaciones, RN03,
conducto regular, stock, integridad y anulación. También corre en el CI (job `jest-api`).
[Resultados JUnit](EQ-07/jest-api/resultados-junit.xml) · [cobertura de la biblioteca de
apoyo](EQ-07/jest-api/cobertura/index.html). La cobertura de la lógica de la API la mide
pytest-cov.

### Colección de Postman (Newman)

82 de 82 aserciones en 43 peticiones (8,1 s) contra el sistema levantado con la base limpia.
[Reporte HTML](NEWMAN/newman-003.html).

En el paso del PDF, Newman comprueba solo la descarga (200, `application/pdf`, el cuerpo empieza
con `%PDF-`) y el código de verificación (`SGA-…`, el mismo en la segunda descarga y distinto en
el del acta). La verificación **AUTENTICO** del PDF descargado la cubren pytest
(`test_eq02_pdf.py`, `test_verificar_pdf.py`), Jest de la API (`integridad.test.ts`) y Playwright
(`flujo-completo.spec.ts`), porque Newman no puede reenviar los bytes binarios de un archivo
descargado.

### HTTPS (cierre de DT-02)

`https://localhost:8443/health` responde 200 con TLS 1.2/1.3 y `Strict-Transport-Security`. Con
`REDIRIGIR_HTTPS=si` (el modo del despliegue) el puerto 80 responde
`301 Location: https://…`. Las cabeceras de caché para una CDN (archivos con huella inmutables
por un año, `index.html` con `no-cache` y la API con `no-store`) las verifica la suite E2E.

## Incremento 004: producción

Servidor EC2 c7i-flex.large (2 vCPU y 4 GB, us-east-2) con Docker Compose, detrás de Cloudflare
(modo Full strict). Hay 2 instancias de la API detrás de Nginx. Las pruebas de carga se lanzaron
desde el equipo de la autora contra https://sga.bluescreen404.me. Fecha: 2026-12-01.

| Escenario | Resultado | ¿Cumple? | Evidencia |
|---|---|---|---|
| **EQ-06** Disponibilidad | Se mató 3 veces el proceso de `sga-api-1`. Volvió a responder sola en 3,4, 4,6 y 4,5 s (objetivo < 60 s). Por Nginx, 0 fallos. Uptime Kuma: `SGA público` siempre UP. `docker kill` no sirve como estímulo: Docker lo trata como una detención manual y no reinicia el contenedor | ✅ Sí | [EQ-06/produccion](EQ-06/produccion/README.md) |
| **EQ-04** Rendimiento | 20 VU durante 5 min: p95 de 369 ms y 0,02 % de errores (1 de 4 753, corte de red del lado del generador) | ✅ Sí | [EQ-04/produccion](EQ-04/produccion/README.md) |
| **EQ-09** Escalabilidad | 40 VU: p95 de 213 ms con 1 instancia y 194 ms con 2. Máximo de 1,77 s con 1 instancia y 0,77 s con 2. 0 % de errores | ✅ Sí | [EQ-09/produccion](EQ-09/produccion/README.md) |
| **Estrés** hasta 2 000 VU | Corrida completa. p95 de 204 ms (50 VU), 962 ms (200), 4,03 s (500), 10,7 s (1 000) y 15,4 s (2 000). Punto de quiebre entre 200 y 500 VU (~150 peticiones/s, CPU del servidor). Errores solo con 2 000 VU (10,95 %, límite de 1 024 descriptores en Nginx y la API) | ✅ Registrado | [ESTRES/produccion](ESTRES/produccion/README.md) |
| Despliegue | HTTPS con el certificado de origen (TLS 1.2 y 1.3), redirección 301 y el origen cerrado a quien no es Cloudflare. Prueba de `desplegar.sh` con vuelta atrás | ✅ | [DESPLIEGUE](DESPLIEGUE/) |

## Incremento 005: COLOGE y aprobación automática

Medido en local (Docker Compose, Windows 11), el 2026-12-02, en la rama `005-cologe-aprobacion`.
Los JSON de EQ-01, EQ-02, EQ-03 y EQ-08 y el JUnit de Jest (API) se regeneraron en esta corrida.

| Prueba | Resultado | Evidencia |
|---|---|---|
| **EQ-08** Trazabilidad, ya sin adaptar: material de guerra con visto bueno, conformidad, autorización del COLOGE, aprobación, despacho y acta | Envío y 6 pasos más, 7 de 7 con usuario, rol, órgano y fecha (100 %); cadena de auditoría íntegra | [resumen-eq08.json](EQ-08/resumen-eq08.json) |
| **EQ-01** Seguridad, con `jlog.cologe` y los dos caminos nuevos en la matriz: espera del COLOGE y aprobación automática (ampliada el 2026-12-03) | 851 de 851 casos (100 %): 508 acciones denegadas y 12 permitidas, 202 consultas ajenas con 404 | [resumen-eq01.json](EQ-01/resumen-eq01.json) |
| **EQ-07** Cambio de regla: los dos umbrales se cambian en la configuración y cambia el camino, sin tocar el código | `test_aprobacion_automatica.py`, `test_cologe.py` y `test_regla_aprobacion.py` en verde | Pruebas de `tecnologia/backend/tests/` |
| pytest (backend), 2026-12-03 | 1 273 pruebas pasan y 1 se omite en local (necesita un Redis real); cobertura del 98 % | CI, job `backend` |
| Jest (frontend) | 254 de 254 pruebas, 100 % de líneas | CI, job `frontend` |
| Jest + Supertest (API) | 30 de 30 pruebas, con `reglas-aprobacion.test.ts` | [resultados JUnit](EQ-07/jest-api/resultados-junit.xml) |
| E2E (Playwright, HTTP) | 10 de 10, con `reglas-aprobacion.spec.ts` | [salida](E2E/resultado-e2e-005.txt) |
| Postman (Newman) | 110 de 110 aserciones en 57 peticiones | [salida](NEWMAN/newman-005.txt) |

La aprobación automática no crea una firma del almacén: el historial y la auditoría guardan la
regla, el monto y el umbral, e indican que no hay firma de persona. El usuario de esa entrada es
quien dio la conformidad que activó la regla.

## Incremento 006: paneles, administrador y autoescalado

Medido en local (Docker Compose, Windows 11), el 2026-12-15, en la rama `006-paneles-administrador`,
con 2 réplicas de la API detrás de Nginx 1.28 (`upstream` con `least_conn` y `resolve`). Nada se
ejecutó contra producción.

| Prueba | Resultado | Evidencia |
|---|---|---|
| **EQ-01** Seguridad, con la matriz de los 5 endpoints nuevos (sin sesión y con cada rol) | 896 de 896 casos (100 %), 45 de ellos de 006 | [resumen-eq01.json](EQ-01/resumen-eq01.json) |
| **EQ-04** del panel: 20 VU durante 5 min, 50 % panel del almacenero y 50 % resumen | Con la caché del resumen: p95 **53,8 ms** (panel 61,6 ms, resumen 22,1 ms). Sin ella: p95 **49,3 ms** (panel 54,7 ms, resumen 30,8 ms). 0 % de errores en ambas | [con caché](EQ-04/006-panel/k6-con-cache.json) · [sin caché](EQ-04/006-panel/k6-sin-cache.json) |
| **EQ-09** de `docs/` y SC-009: 40 VU durante 5 min con la mezcla de EQ-04, autoescalador apagado | 2 réplicas: p95 **54,7 ms**, 38,6 req/s. 4 réplicas: p95 **40,5 ms**, 38,9 req/s. 0 % de errores. Con 4 réplicas, Nginx repartió entre las 4 sin reiniciarse | [2 réplicas](EQ-09/autoescalado/k6-constante-2-replicas.json) · [4 réplicas](EQ-09/autoescalado/k6-constante-4-replicas.json) |
| Balanceo (T032) | `X-Instancia` en toda respuesta; una réplica nueva recibe tráfico a los 16 s sin reiniciar Nginx; con una réplica detenida, 40 de 40 lecturas con 200 | [tasks.md, notas de T029–T032](../specs/006-paneles-administrador/tasks.md) |
| Autoescalado (SC-008) | Verificado en local con un proyecto de prueba (T041): 2 → 4 con CPU alta y 4 → 2 en reposo; el proxy del socket rechaza `exec` y otras rutas. En producción, con carga solo de lectura: con 60 VU no escala (CPU de 14 %); con 400 VU sube de 2 a 3 en 3,4 min y vuelve a 2 en 5,2 min, sin pasar a 4 porque el servidor de 2 vCPU no da para más (SC-008, redefinido el 2026-12-15, **cumple**). 1 error en 69 107 peticiones y 0 filas nuevas | [tasks.md, notas de T037–T041](../specs/006-paneles-administrador/tasks.md) · [producción](EQ-09/autoescalado/README.md) |
| pytest (backend), con Redis real | 1 418 pruebas pasan, 0 se omiten; cobertura del 97 % | CI, job `backend` |
| Jest (frontend) | 289 de 289 pruebas; la lógica nueva al 100 % | CI, job `frontend` |
| Jest + Supertest (API) | 35 de 35 pruebas, con `reportes.test.ts` | [resultados JUnit](EQ-07/jest-api/resultados-junit.xml) |
| E2E (Playwright, HTTP) | 11 de 11, con `panel-almacenero.spec.ts` | [salida](E2E/resultado-e2e-006.txt) |
| Postman (Newman) | 138 de 138 aserciones en 69 peticiones, con la carpeta "6. Reportes y administración (006)" | [salida](NEWMAN/newman-006.txt) |

En EQ-04 la caché del resumen baja el p95 del resumen de 30,8 a 22,1 ms; con esta carga y una base
pequeña ambos quedan muy por debajo de 2 s, así que la caché es un margen para más datos y más
usuarios, no una necesidad de hoy. El p95 global sin caché salió algo menor porque el panel (sin
caché en ambas corridas) varió entre corridas.

### Lo no implementado del Sprint 2

Ver [specs/006-paneles-administrador/cierre.md](../specs/006-paneles-administrador/cierre.md): panel
de control del jefe de logística y del jefe de almacén (HU13, RF12), edición de umbrales (HU10),
notificaciones de alertas (RF09), gestión de usuarios, órganos, unidades, almacenes y reglas, y
reactivación de ítems (RF10). La detección de pedidos inusuales con IA (HU16, RF15, ADR-014) es el
incremento 007. Ninguna parte planificada de 006 se recortó.

## Incremento 007: IA — detector de pedidos inusuales

Isolation Forest de scikit-learn dentro del módulo Reglas (HU16, RF15, ADR-014), entrenado con el
historial ficticio de los seeds. Solo informa: nunca aprueba, rechaza ni bloquea. Medido **en local**
con `python -m app.modules.rules.evaluar --salida ../../evidencias/IA` (007 no está desplegado).

| Criterio | Cómo se probó | Resultado | ¿Cumple? | Evidencia |
|---|---|---|---|---|
| SC-003: precisión ≥ 0,80 sobre un conjunto etiquetado | 240 pedidos generados con otra semilla y nunca usados para entrenar: 200 habituales y 40 inusuales (5 a 15 veces lo habitual) | Precisión **1.00**, exhaustividad **1.00** (VP 40, FP 0, FN 0, VN 200) | ✅ Sí | [metricas.json](IA/metricas.json) · [informe.md](IA/informe.md) |
| SC-002 / FR-007: sin modelo, con falla o apagado, todo sigue igual | Sin archivo, archivo dañado, otro formato, excepción, error SQL dentro del SAVEPOINT, `DETECTOR_ACTIVO=false` y poco historial | Envío 200, aviso `null` y el mismo recorrido de estados | ✅ Sí | `tests/integracion/test_detector_a_prueba_de_fallas.py` |
| Visibilidad (aclaración Q2, EQ-01) | El oficial que pide nunca ve el aviso; el comandante y el auditor sí | Aviso `null` para `OFICIAL_LOGISTICA` | ✅ Sí | `tests/integracion/test_aviso_inusual.py` |

La medida es sobre datos ficticios del mismo generador que el historial: muestra que el detector hace
lo que se diseñó, no cómo se comportará con pedidos reales (ver *Límites* en el informe).

