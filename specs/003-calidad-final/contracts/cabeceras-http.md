# Contrato: cabeceras HTTP y HTTPS

| Ruta | `Cache-Control` | Notas |
|---|---|---|
| `/assets/*` (con huella) | `public, max-age=31536000, immutable` | 404 si no existe (no cae en `index.html`) |
| `/`, `/index.html` y rutas de la SPA | `no-cache` | Revalidación en cada visita |
| Otros archivos de la raíz | `public, max-age=3600` | Iconos y similares sin huella |
| `/api/v1/*` | `no-store` por defecto | Un endpoint puede fijar otra; el catálogo usa `private, max-age=300` |
| `/api/v1/requerimientos/{id}/documento.pdf` | `no-store` | Sin cambios desde 002 |

Todas las respuestas de Nginx: `X-Content-Type-Options: nosniff`,
`Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`. En 443 además
`Strict-Transport-Security: max-age=31536000`.

| Puerto (contenedor `web`) | `REDIRIGIR_HTTPS=no` (local) | `REDIRIGIR_HTTPS=si` (despliegue) |
|---|---|---|
| 80 | Sirve la aplicación (DT-02 lo permite solo en local) | `301` a `https://$host$request_uri` |
| 443 | Sirve la aplicación con TLS 1.2/1.3 | Igual |

Publicación: local `8080→80` y `8443→443`; despliegue `80→80` y `443→443`.
