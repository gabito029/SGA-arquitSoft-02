# Contrato de operación: incremento 006 (US4–US6)

## 1. Servicios nuevos en `docker-compose.despliegue.yml`

| Servicio | Imagen | Redes | Puertos | Volúmenes | Notas |
|---|---|---|---|---|---|
| `proxy-docker` | `wollomatic/socket-proxy` (versión fijada) | `red_docker` (`internal: true`) | ninguno | `/var/run/docker.sock:/var/run/docker.sock:ro` | listas permitidas de research R11; registra las peticiones rechazadas |
| `autoescalador` | `sga-autoescalador:latest` (build `./autoescalador`) | `red_docker` | ninguno | `${PROYECTO_DIR}:${PROYECTO_DIR}:ro`, `registro_autoescalador:/var/log/autoescalador` | `DOCKER_HOST=tcp://proxy-docker:2375`; variables de data-model §7; `restart: unless-stopped` |

**Cambios en `api`**: se quita `deploy.replicas: 2`; se agrega `deploy.resources.limits.cpus:
${API_CPUS:-1.0}`. `desplegar.sh` ejecuta `up -d --scale api=${REPLICAS_MIN:-2}`.

**Opción B (solo si el proxy no sirve, constitución v1.8.0)**: sin `proxy-docker`; el autoescalador
monta `/var/run/docker.sock` y usa `network_mode: none`, sin puertos. Se registra el motivo.

## 2. Comportamiento observable del autoescalador

- Cada `INTERVALO_SEGUNDOS`, una medición; las decisiones siguen data-model §6 y §7.
- `docker logs sga-autoescalador-1` muestra las mismas líneas JSON que el archivo de decisiones.
- Detener el autoescalador (`docker compose stop autoescalador`) no cambia las réplicas ni el
  servicio de la API.
- Cada despliegue (`desplegar.sh`) vuelve al mínimo de réplicas; si la carga sigue alta, el
  autoescalador sube otra vez tras la ventana de subida (U1 de tasks.md).
- El CPU de cada réplica es el porcentaje de **su límite** (`API_CPUS`): `docker stats` da el de un
  núcleo y el autoescalador lo divide por el límite (notas de tasks.md, T037).

## 3. Balanceo (Nginx)

| Elemento | Valor |
|---|---|
| Imagen | `nginx:1.28-alpine` (comprobado con `nginx -v` ≥ 1.27.3) |
| Upstream | `api_sga`: `zone api_sga 64k`, `least_conn`, `server api:8000 resolve` |
| Resolver | `127.0.0.11 valid=10s ipv6=off` (existente) |
| Reintentos | `proxy_next_upstream error timeout http_502 http_503`, 2 intentos, 5 s; nunca métodos no idempotentes |

## 4. Cabecera `X-Instancia`

- Presente en **toda** respuesta de la API (200, 4xx, 5xx, `/health`, `/docs`, `/openapi.json`).
- Valor: hostname del contenedor (id corto de 12 caracteres hexadecimales en Docker).
- Visible a través de Nginx y Cloudflare (no se elimina con `proxy_hide_header`).

## 5. Caché del resumen

- `GET /api/v1/reportes/resumen` responde igual con o sin caché (mismo contrato que api.md).
- Tras `POST /requerimientos/{id}/enviar`, `/firmas` (firmar o rechazar), `/despacho`, `/acta` y
  `/anular` con respuesta 2xx, el siguiente `GET /reportes/resumen` de cualquier usuario refleja el
  cambio.
- `GET /reportes/panel-almacen` nunca usa la caché.
- Variables: `RESUMEN_CACHE_ACTIVA` (`true`), `RESUMEN_CACHE_SEGUNDOS` (30); sin Redis
  (`CACHE_BACKEND=memoria`) el resumen no se cachea.
