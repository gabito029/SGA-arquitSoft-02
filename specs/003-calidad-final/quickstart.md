# Quickstart: validar el incremento 003

Requisitos: Docker Desktop, Node 20, Python 3.12 y k6. Se trabaja desde `tecnologia/` con un
`.env` válido (ver `.env.example`).

## 1. Levantar el sistema con Redis y HTTPS

```bash
docker compose up --build -d
curl -fsS http://localhost:8080/health      # local por HTTP (DT-02 solo en local)
curl -kfsS https://localhost:8443/health    # HTTPS con el certificado autofirmado
docker compose exec cache redis-cli --scan --pattern "sga:catalogo:v1:*"
```

Esperado: ambos `/health` en 200; después de abrir una bandeja aparecen claves del catálogo.

## 2. Pruebas del backend y del frontend

```bash
cd backend && ruff check . && ruff format --check . && pytest --cov
cd ../frontend && npm run lint && npx tsc --noEmit && npm run test:cov
```

Esperado: todo en verde; las pruebas de contrato de la caché pasan para memoria y Redis.

## 3. Suite del navegador

```bash
cd pruebas/e2e && npm ci && npx playwright install chromium
CONTRASENA_DEMO=<contraseña de demo> npx playwright test
```

Esperado: flujo completo, aislamiento, COLOGE y cabeceras en verde (< 5 min); reporte en
`playwright-report/`.

## 4. Caché compartida y caída de Redis

```bash
docker compose up -d --scale api=2 api
docker compose exec api python -m app.modules.catalog.infraestructura.invalidar_cache
docker compose stop cache      # la bandeja sigue respondiendo (SC-003)
docker compose start cache
```

## 5. Índice de la bandeja

`pytest tests/integracion/test_indices_bandeja.py`: con 10 000 solicitudes el plan usa el índice
nuevo y no hace `Seq Scan` sobre `requerimiento` (SC-006).

## 6. EQ-05 y EQ-04

```bash
cd pruebas/e2e && CONTRASENA_DEMO=<…> node lighthouse/medir-eq05.mjs   # → evidencias/EQ-05/
cd .. && k6 run -e CONTRASENA=<…> --summary-export ../../evidencias/EQ-04/k6-resumen-003-redis.json k6/eq04_rendimiento.js
```

Esperado: ≥ 80 en accesibilidad y buenas prácticas en las tres pantallas; p95 < 2 s.

## 7. Despliegue continuo

Sin secretos del servidor, el workflow `CD` termina en verde con el aviso "Despliegue omitido:
faltan SSH_HOST, SSH_USUARIO, SSH_CLAVE_PRIVADA". Con ellos, `https://<servidor>/health` responde
200 y `http://<servidor>/` redirige a HTTPS.
