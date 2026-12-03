# Quickstart: validar el incremento 005

Requisitos: `docker compose up --build -d` en `tecnologia/` y `CONTRASENA_DEMO` en el entorno.

1. **COLOGE**: `oficial.bim11` envía 1 MG-001; firman `cmdte.bim11`, `jlog.1de`, `jlog.cologe` y
   `jalm.smge`. Esperado: cuatro sellos y APROBADA.
2. **Automática**: `oficial.bim11` envía 1 INT-001 (S/ 35.50); firman `cmdte.bim11` y `jlog.1de`.
   Esperado: APROBADA, dos firmas y la entrada "Aprobación automática por regla".
3. **Reglas**: con otro `UMBRAL_APROBACION_AUTOMATICA`, el caso 2 espera a `jalm.sinte`.

Pruebas: `pytest --cov` (backend), `npm run test:cov` (frontend y `pruebas/jest-api`),
`npx playwright test` (`pruebas/e2e`) y Newman con `pruebas/postman/`.
