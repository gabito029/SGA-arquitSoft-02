# Research: Calidad final para el despliegue (003)

Cada decisión indica qué se eligió, por qué y qué alternativas se descartaron. No quedan puntos
"NEEDS CLARIFICATION" en el contexto técnico del plan.

## §1. Caché compartida: Redis detrás del mismo protocolo

- **Decisión**: protocolo `CacheCatalogo` (`obtener_o_calcular(clave, calcular)`,
  `invalidar(clave=None)`) que ya cumple `CacheTTL`; adaptador `CacheRedis` con `redis-py`
  (`socket_timeout=0.2 s`, `socket_connect_timeout=0.2 s`). Valores en **JSON** con una etiqueta de
  tipo (`Item`, `Organo`, `Almacen`, lista o `null`); UUID y `Decimal` como texto y enumeraciones
  por su valor. TTL 300 s con `SET … EX 300`. Elección: `CACHE_BACKEND=memoria` (por defecto, como
  002) o `redis`; `CATALOGO_CACHE_ACTIVA=false` gana sobre ambos.
- **Por qué**: los casos de uso no cambian (FR-006) y Liskov se prueba con la misma batería de
  pruebas de contrato para ambas cachés. JSON en lugar de `pickle`: leer `pickle` de un servicio
  de red permitiría ejecutar código si Redis se compromete.
- **Ajuste medido**: la primera corrida de EQ-04 con Redis dio p95 de 3 447 ms porque la bandeja
  hacía ~80 lecturas a Redis por página (la misma clave en cada fila). Se agregó `MemoriaDePeticion`
  (memoria de la petición delante de la caché compartida): la página pasa a 4 lecturas. Evidencia:
  `evidencias/EQ-04/analisis-bd-cache-003-antes-memoria-peticion.json`.
- **Alternativas**: `pickle` (riesgo de seguridad); `aiocache`/`dogpile.cache` (otra dependencia
  para dos métodos); caché HTTP en Nginx (cachearía respuestas con datos por usuario).

## §2. Claves, invalidación y concurrencia

- **Decisión**: clave `sga:catalogo:v1:<tipo>:<argumento>` (por ejemplo
  `sga:catalogo:v1:items:INTENDENCIA`, `…:items:*` para "todas las categorías",
  `…:organo:<uuid>`). `invalidar(None)` borra con `SCAN MATCH sga:catalogo:v1:*` + `DEL` (sin
  `KEYS`, que bloquea); `invalidar(clave)` borra una. Se invalida todo al terminar `seeds.cargar`
  y con `python -m app.modules.catalog.infraestructura.invalidar_cache`. Subir `v1` → `v2` cuando
  cambie el formato de las entidades.
- **Por qué**: el catálogo solo cambia por seeds o migraciones; una carrera (una instancia escribe
  un valor viejo justo después de invalidar) queda acotada por el TTL de 300 s, igual que hoy.
- **Alternativas**: pub/sub para invalidar cachés locales (más piezas); contador de versión
  global (una lectura extra por petición).

## §3. Fallos de Redis

- **Decisión**: cualquier `redis.RedisError` (o error de decodificación) se registra con
  `logging.warning` y se calcula desde PostgreSQL. Tras un fallo, `CacheRedis` no consulta Redis
  durante 30 s (disyuntor) y luego reintenta. No hay caída a la caché en memoria.
- **Por qué**: FR-009 y SC-003; evita sumar 200 ms por lectura mientras Redis está caído; caer a
  memoria reintroduciría la inconsistencia entre instancias.
- **Alternativas**: fallar la petición (viola FR-009); reintentar en cada lectura (lento).

## §4. Pruebas del navegador con Playwright

- **Decisión**: paquete `tecnologia/pruebas/e2e` con `@playwright/test`, solo Chromium,
  `workers: 1` y pruebas en serie dentro de cada archivo (el flujo depende del paso anterior).
  `baseURL` por `E2E_URL` (por defecto `http://localhost:8080`); la contraseña de los usuarios de
  demo por `CONTRASENA_DEMO`. Cada usuario inicia sesión en un **contexto nuevo** del navegador
  (la sesión vive en `sessionStorage`). Selectores por rol y etiqueta accesible (`getByRole`,
  `getByLabel`), que además confirma la accesibilidad. El PDF se descarga con el evento
  `download`, se cambia un byte en Node y se sube por el campo de archivo de "Verificar
  documento". Reporte HTML y trazas en fallos; en el CI se publica como artefacto.
- **Datos**: intendencia `INT-001` (stock 500) con 2 unidades, despacho 2 y recepción 1 con
  observación: repetible muchas veces. El COLOGE se prueba con cualquier ítem de material de guerra
  (`MG-001`): RN03 exige al COLOGE siempre para esa categoría.
- **CI**: job `e2e` que crea un `.env` con valores solo para CI (no secretos reales) y una clave
  Ed25519 efímera (`generar_clave_firma.py`), `docker compose up --build -d`, espera `/health`,
  instala Chromium con `npx playwright install --with-deps chromium` y ejecuta la suite.
- **Alternativas**: Cypress (no está en el pedido); E2E dentro de `frontend/` (mezcla
  dependencias); varios navegadores (triplica el tiempo sin valor para la evaluación).

## §5. Lighthouse (EQ-05)

- **Decisión**: script `lighthouse/medir-eq05.mjs` con el paquete `lighthouse` (el mismo de la
  CLI) y `puppeteer-core` sobre el Chromium que instala Playwright. Para cada pantalla (inicio de
  sesión, nueva solicitud, bandeja) inicia sesión en la misma pestaña cuando hace falta y llama a
  `lighthouse(url, {formFactor: 'mobile', screenEmulation móvil, disableStorageReset: true,
  onlyCategories: [accessibility, best-practices, performance, seo]}, undefined, page)`. Guarda
  `<pantalla>.report.html` y `.report.json` en `evidencias/EQ-05/` y un `resumen-eq05.json` con
  los puntajes y el número de campos del formulario.
- **Por qué**: la CLI abre otra pestaña y perdería la sesión de `sessionStorage`; la API de Node
  ejecuta exactamente las mismas auditorías y la misma emulación de celular (modo por defecto de
  Lighthouse). El inicio de sesión además puede auditarse con la CLI pura como control.
- **Alternativas**: CLI con `--extra-headers` (el SGA no usa cookies); cambiar la sesión a
  `localStorage` (cambia la seguridad de 001).

## §6. Índices de la bandeja y pool de conexiones

- **Decisión**: migración `0004_indices_bandeja` con
  `ix_requerimiento_unidad_creado (unidad_id, creado_en DESC, id)`, y los equivalentes por
  `gran_unidad_id` y `almacen_id`. Se conservan los de 001 (`…, estado, creado_en DESC`), que sirven
  al filtro por estado. `downgrade` los elimina. Prueba de integración: con 10 000 solicitudes de
  una unidad y `ANALYZE`, `EXPLAIN (FORMAT JSON)` de la consulta de la bandeja no contiene
  `Seq Scan` sobre `requerimiento`.
- **Pool**: `DB_POOL_SIZE` (10) y `DB_MAX_OVERFLOW` (10) configurables; un proceso uvicorn por
  contenedor. Regla: `instancias × (pool + overflow) ≤ max_connections (100) − 10 reservadas`;
  con los valores por defecto caben 4 instancias (80 conexiones). `pool_pre_ping` y
  `pool_recycle=1800` se mantienen/añaden.
- **Alternativas**: `CREATE INDEX CONCURRENTLY` (no puede ir dentro de la transacción de Alembic;
  innecesario con el volumen del proyecto, se documenta para producción); PgBouncer (otro
  contenedor sin necesidad medida).

## §7. Frontend listo para una CDN

- **Decisión**: Vite ya emite `assets/<nombre>-<huella>.js|css`. Nginx: `/assets/` con
  `Cache-Control: public, max-age=31536000, immutable`; `index.html` y las rutas de la SPA con
  `no-cache`; otros archivos de la raíz (iconos) con `max-age=3600`; `gzip` para texto. La API
  devuelve `Cache-Control: no-store` salvo que el endpoint fije otra (el catálogo usa `private`,
  que una CDN no guarda). Una prueba Playwright verifica las cabeceras.
- **Alternativas**: subir los archivos a una CDN real (fuera del alcance); service worker (no se
  pidió).

## §8. HTTPS y cierre de DT-02

- **Decisión**: la imagen `web` usa el mecanismo de plantillas de `nginx:alpine`
  (`/etc/nginx/templates/default.conf.template` + `envsubst`, que solo reemplaza variables
  definidas). Servidor en 80: si `REDIRIGIR_HTTPS=si` responde `301` a HTTPS, si no sirve la
  aplicación (entorno local, permitido por DT-02). Servidor en 443 con `ssl_protocols TLSv1.2
  TLSv1.3` y el certificado `/etc/nginx/certs/sga.crt|sga.key`. El script
  `/docker-entrypoint.d/40-certificado-sga.sh` genera uno autofirmado con `openssl` (válido 365
  días, CN `SGA_DOMINIO` o `localhost`) si no existe. Cabeceras: `Strict-Transport-Security` solo
  en 443, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`.
- **Alternativas**: Let's Encrypt con certbot (requiere un dominio público, que no hay); otro
  contenedor proxy (Caddy/Traefik) fuera del C4.

## §9. Despliegue continuo

- **Decisión**: `.github/workflows/cd.yml` con `on: workflow_run` (workflow "CI", `completed`,
  rama `main`) y `workflow_dispatch`. Job único: (1) paso `secretos` que exporta
  `configurado=true|false` revisando `SSH_HOST`, `SSH_USUARIO` y `SSH_CLAVE_PRIVADA` (opcionales
  `SSH_PUERTO`, `SSH_HUELLA_HOST` y `DESPLIEGUE_DIR`), y lista por nombre los que faltan; (2)
  checkout del `head_sha` que pasó el CI; (3) `docker compose build` (siempre); (4) solo si
  `configurado`: escribe la clave en un archivo `600`, `docker save sga-api sga-web | gzip | ssh …
  docker load`, copia `docker-compose.despliegue.yml` (autónomo: solo usa imágenes) con `scp`, ejecuta
  `docker compose -f docker-compose.despliegue.yml up -d --no-build --remove-orphans` y comprueba
  `curl -kfsS https://localhost/health` en el servidor; (5) si no, `echo "::notice::"` y termina
  en verde. Se usan `ssh`/`scp` del runner (sin acciones de terceros) y `StrictHostKeyChecking`
  con la huella si se da, `accept-new` si no.
- **Por qué**: sin registro de imágenes ni credenciales extra en el servidor (clarificación);
  despliega solo lo que pasó el CI.
- **Alternativas**: GHCR + `docker pull` (credenciales en el servidor); construir en el servidor
  (no "construye las imágenes" en Actions y tarda más).

## §10. EQ-04 con y sin Redis

- **Decisión**: el mismo `k6/eq04_rendimiento.js` de 001, con la base reiniciada antes de cada
  corrida para no favorecer a ninguna, en tres configuraciones: Redis, memoria y sin caché
  (`CATALOGO_CACHE_ACTIVA=false`). Resúmenes `k6-resumen-003-redis.json`,
  `k6-resumen-003-memoria.json`, `k6-resumen-003-sin-cache.json` en `evidencias/EQ-04/`. Además
  EQ-09 con `--scale api=2` y Redis.
