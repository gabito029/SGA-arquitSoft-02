# US1: HTTPS en el origen con el certificado de Cloudflare (T019–T020)

Fecha: 2026-11-30 (UTC). Commit desplegado: `c38bc27` (rama `004-despliegue`, con `desplegar.sh`).

## Certificado (T019)

- `evidencias/DESPLIEGUE/origen.pem`: emitido por *CloudFlare Origin SSL Certificate Authority*,
  SAN `*.bluescreen404.me` y `bluescreen404.me`, válido del 2026-11-30 al 2041-11-26.
- Su clave pública coincide con la de `/opt/sga/tecnologia/certs/sga.key`, generada en el servidor
  (la clave privada no salió de él). Instalado como `certs/sga.crt` (644); `sga.key` sigue en 600.

## Servicios (T020)

```
NAME              STATUS                    PORTS
sga-api-1         Up 44 seconds (healthy)   8000/tcp
sga-api-2         Up 42 seconds (healthy)   8000/tcp
sga-cache-1       Up 50 seconds (healthy)   6379/tcp
sga-db-1          Up 50 seconds (healthy)   5432/tcp
sga-monitoreo-1   Up 50 seconds (healthy)   127.0.0.1:3001->3001/tcp
sga-web-1         Up 44 seconds (healthy)   0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp
```

## Verificaciones en el servidor

| Prueba | Resultado |
|---|---|
| `curl -k --resolve sga.bluescreen404.me:443:127.0.0.1 https://sga.bluescreen404.me/health` | `{"estado":"OK","base_datos":"OK"}` |
| `http://sga.bluescreen404.me/` | `301 -> https://sga.bluescreen404.me/` |
| Certificado presentado | Emisor CloudFlare Origin SSL CA, SAN `*.bluescreen404.me`, `bluescreen404.me` |
| TLS 1.2 / TLS 1.3 | Aceptados (`TLSv1.2`; `TLSv1.3, TLS_AES_256_GCM_SHA384`) |
| TLS 1.1 | Rechazado (`no protocols available`) |
| Balanceo (ADR-012) | 6 peticiones a `/health` repartidas entre `sga-api-1` y `sga-api-2` (ambas registran peticiones) |

## Origen cerrado a quien no es Cloudflare (FR-003, SC-002)

Desde el equipo de la autora (fuera de Cloudflare):

```
curl -k -m 8 --resolve sga.bluescreen404.me:443:18.225.158.32 https://sga.bluescreen404.me/health
curl: (28) Connection timed out after 8010 milliseconds
```

Por eso la prueba con `--resolve` se hizo desde el propio servidor: el grupo de seguridad solo
admite los rangos de Cloudflare en el 443.
