# Quickstart: validar el incremento 006

## Prerrequisitos

- Docker Compose levantado (`tecnologia/docker-compose.yml`), con `CONTRASENA_DEMO` definida.
- Migraciones hasta `0006_reportes_umbral_administrador` y datos de prueba cargados (dos veces, para
  comprobar que no se duplican).

## 1. Administrador general (US3)

1. Iniciar sesión como `admin` → la interfaz abre "Ítems"; `GET /api/v1/auth/me` devuelve
   `rol: ADMINISTRADOR` y el órgano DITELE.
2. Registrar `INT-010` → 201; repetirlo → 409 `CODIGO_DUPLICADO`.
3. Editar su valor unitario → 200; enviar `codigo` en la edición → 422.
4. Desactivarlo → 200; como `oficial.bim11`, el formulario de solicitud nueva ya no lo ofrece.
5. `GET /api/v1/requerimientos` como `admin` → lista vacía; `GET /api/v1/reportes/panel-almacen`
   → 403.

## 2. Panel del almacenero (US1)

1. Iniciar sesión como `almacenero.sinte` → abre el panel de Intendencia.
2. Comprobar las alertas: los productos sembrados bajo su umbral aparecen; el que está justo en el
   umbral, no.
3. Con una solicitud de Intendencia en APROBADA (flujo de 005), aparece en "Por despachar".
   Despacharla desde el detalle y volver: pasa a "Despachos recientes" y el stock baja.
4. Ninguna sección muestra datos de SMGE. `jalm.sinte` y `oficial.bim11` → 403.

## 3. Resumen de mis solicitudes (US2)

1. Iniciar sesión como `cmdte.bim11` → tarjetas arriba de la bandeja: "Esperan mi firma",
   "Respondidas" y los totales por estado.
2. Comparar con `GET /api/v1/requerimientos?size=1`: `totales_por_estado` coincide aunque haya más de
   una página.
3. Tocar "Esperan mi firma" → la bandeja queda filtrada por PENDIENTE_VB_UNIDAD.
4. `jlog.1de` no cuenta solicitudes de la 2.ª DE; `almacenero.sinte` y `auditor` reciben 403 en
   `/reportes/resumen`.

## 4. Pruebas automáticas

| Suite | Comando (desde `tecnologia/`) | Esperado |
|---|---|---|
| Backend | `cd backend && ruff check . && pytest --cov` | verde; Ruff 0 errores; cobertura de módulos críticos ≥ 60 % |
| EQ-01 | `pytest backend/tests/integracion/test_eq01_control_acceso.py` | la matriz de `contracts/api.md` completa |
| Frontend | `cd frontend && npm run lint && npm test -- --coverage` | verde; ≥ 60 % en la lógica |
| E2E | `cd pruebas/e2e && npx playwright test panel-almacenero` | 1 recorrido verde |
| Supertest | `cd pruebas/jest-api && npm test -- reportes` | verde |
| Postman | `newman run pruebas/postman/sga-001.postman_collection.json -e pruebas/postman/local.postman_environment.json --folder "006 Reportes"` | verde |
| EQ-04 | `k6 run pruebas/k6/eq04_panel.js` | p95 < 2 s, errores < 1 %; evidencia en `evidencias/EQ-04/006-panel/` |
