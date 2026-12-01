# Contrato: Compose del servidor (`tecnologia/docker-compose.despliegue.yml`)

Proyecto `sga`. Uso en el servidor, desde `/opt/sga/tecnologia`:

```text
docker compose -f docker-compose.despliegue.yml up -d --build
```

| Servicio | Imagen / build | Réplicas | Puertos publicados | Volúmenes | restart | healthcheck |
|---|---|---|---|---|---|---|
| `db` | `postgres:16` | 1 | ninguno | `datos_db` | unless-stopped | `pg_isready` |
| `cache` | `redis:7-alpine` | 1 | ninguno | — | unless-stopped | `redis-cli ping` |
| `api` | build `./backend` → `sga-api:latest` | **2** (`deploy.replicas`) | ninguno | `documentos` | always | `/health` cada 20 s |
| `web` | build `frontend/Dockerfile` → `sga-web:latest` | 1 | `80`, `443` | `./certs` (solo lectura) | unless-stopped | HTTPS `/health` local |
| `monitoreo` | `louislam/uptime-kuma:1` | 1 | `127.0.0.1:3001` | `datos_monitoreo` | unless-stopped | el de la imagen |

Variables: las del `.env` (mismas claves que `.env.example`); `web` recibe `REDIRIGIR_HTTPS=si` y
`SGA_DOMINIO=sga.bluescreen404.me`. Los contenedores de la API se llaman `sga-api-1` y `sga-api-2`
(los usa Uptime Kuma y la prueba EQ-06).

Escalado temporal para EQ-09: `up -d --no-build --scale api=1` y de vuelta `--scale api=2`.
