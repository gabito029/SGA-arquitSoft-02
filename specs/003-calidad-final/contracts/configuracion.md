# Contrato: variables de entorno nuevas (003)

| Variable | Valores | Por defecto | Efecto |
|---|---|---|---|
| `CACHE_BACKEND` | `memoria`, `redis` | `memoria` | Qué caché usa el catálogo. En Docker Compose se fija `redis` |
| `REDIS_URL` | URL `redis://host:puerto/db` | vacío | Obligatoria si `CACHE_BACKEND=redis`; sin ella se usa memoria y se registra una advertencia |
| `CATALOGO_CACHE_ACTIVA` | `true`, `false` | `true` | Sin cambios: `false` desactiva cualquier caché |
| `DB_POOL_SIZE` | entero > 0 | `10` | Conexiones permanentes por instancia |
| `DB_MAX_OVERFLOW` | entero ≥ 0 | `10` | Conexiones extra por instancia |
| `REDIRIGIR_HTTPS` (web) | `si`, `no` | `no` | `si`: el puerto 80 responde 301 a HTTPS (despliegue) |
| `SGA_DOMINIO` (web) | nombre de host | `localhost` | CN del certificado autofirmado |
| `REDIS_URL_TEST` (pruebas) | URL | vacío | Si existe, las pruebas de integración usan un Redis real |
| `E2E_URL`, `CONTRASENA_DEMO` (E2E) | URL, texto | `http://localhost:8080`, — | Destino y contraseña de demo de la suite del navegador |
