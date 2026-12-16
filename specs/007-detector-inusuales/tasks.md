# Tasks: Detector de pedidos inusuales

**Input**: Design documents from `/specs/007-detector-inusuales/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: la spec y la autora las piden (pytest con casos normales e inusuales, la métrica, Jest y
EQ-01).

**Reglas de la autora**:
- Todas las pruebas se ejecutan en **local**.
- 007 no se fusiona a `main` ni se despliega sin su confirmación.
- Hay un commit por fase, y la rama se sube con push.
- Si una tarea se traba más de 30 min, se marca como **no implementada**, con su motivo, y se
  sigue con la siguiente.

**Rutas**: `BE` = `tecnologia/backend`, `FE` = `tecnologia/frontend`.

## Phase 1: Setup

- [X] T001 Agregar `scikit-learn>=1.5,<2` a las dependencias de `BE/pyproject.toml` (plan,
  Technical Context) e instalarlo en el `.venv` local
- [X] T002 [P] Agregar la configuración del detector (`detector_activo`, `modelos_dir`,
  `detector_factor_minimo`, `detector_minimo_pedidos_unidad` y `detector_minimo_lineas`) en
  `BE/app/core/config.py`, con los valores por defecto de data-model.md §5
- [X] T003 [P] Crear el volumen `modelos_ia` montado en `/datos/modelos` del servicio `api`, en
  `tecnologia/docker-compose.yml` y en `tecnologia/docker-compose.despliegue.yml`. Crear y dar
  permisos a `/datos/modelos` en `BE/Dockerfile` (usuario `sga`). Documentar `MODELOS_DIR` y
  `DETECTOR_ACTIVO` en `tecnologia/.env.example`

## Phase 2: Foundational

- [X] T004 Escribir la migración `BE/migrations/versions/0007_detector_inusuales.py` con las tablas
  `historial_pedido` y `aviso_inusual`, sus CHECK y sus índices, según data-model.md §1
  (HistorialPedido.cantidad, .monto, .origen e índices) y §2 (AvisoInusual.item_id, .referencia,
  .variable y el índice por requerimiento)
- [X] T005 [P] Escribir los modelos ORM `HistorialPedidoModelo` y `AvisoInusualModelo` en
  `BE/app/modules/rules/infraestructura/modelos.py` (data-model.md §1 y §2), registrarlos en el
  metadata que usa Alembic y agregar `historial_pedido` y `aviso_inusual` a `TABLAS_DE_NEGOCIO` en
  `BE/tests/integracion/conftest.py`
- [X] T006 [P] Escribir las entidades puras `LineaPedido`, `Referencia`, `Motivo` y
  `EvaluacionInusual`, y la función `explicar(linea, referencia, factor_minimo) -> Motivo | None`
  con las plantillas de contracts/detalle-aviso.md, en
  `BE/app/modules/rules/dominio/deteccion.py` (data-model.md §4)
- [X] T007 [P] Agregar los puertos `DetectorInusuales` (`evaluar`, `aviso_de`) y
  `LecturaPedidosAprobados`, y el `DetectorNulo`, en `BE/app/modules/requests/dominio/puertos.py`
  (plan, Patrones)
- [X] T008 Escribir las pruebas unitarias de `explicar` en
  `BE/tests/unitarias/test_deteccion_motivo.py`: ×10 por unidad, referencia general, monto,
  factor < 3 (sin motivo), pedido menor (sin motivo) y formato es-PE del factor

## Phase 3: User Story 1 - Aviso de pedido inusual (Priority: P1) 🎯 MVP

**Goal**: al enviar una solicitud con un ítem pedido muy por encima de lo habitual, el detalle
muestra un aviso con el motivo a todos los roles salvo al oficial de logística.

**Independent Test**: quickstart §2 y §3.

- [X] T009 [P] [US1] Escribir el generador determinista del historial y del conjunto de prueba en
  `BE/seeds/historial_pedidos.py` (research R3): tamaños por unidad, base por ítem, lognormal con
  σ = 0,25, 8 pedidos por unidad e ítem, `Random(2026)` para el historial y `Random(4242)` para
  las 200 líneas normales y 40 inusuales etiquetadas
- [X] T010 [US1] Cargar el historial en `BE/seeds/cargar.py` en la tabla `historial_pedido`, con
  ids fijos, `origen = 'SEMILLA'` (data-model.md HistorialPedido.origen) y `on_conflict_do_nothing`
- [X] T011 [US1] Escribir el almacén del modelo en
  `BE/app/modules/rules/infraestructura/almacen_modelo.py` (research R5 y R6): guarda con joblib
  en un `.tmp` y luego hace `os.replace`; la carga es perezosa y vuelve a cargar si cambia el
  `mtime`; valida `formato` y la versión de scikit-learn; ante cualquier error devuelve
  `None` con una advertencia en el log
- [X] T012 [US1] Escribir el caso de uso `EntrenarModelo` en
  `BE/app/modules/rules/aplicacion/entrenar_modelo.py` (research R1, R2 y R7): calcula los
  promedios por unidad e ítem y los generales, arma las 3 variables, entrena
  `IsolationForest(n_estimators=200, contamination=0.03, random_state=7)` y devuelve el diccionario
  de data-model.md §3. Si hay menos de `detector_minimo_lineas` líneas, lanza `HistorialInsuficiente`
- [X] T013 [US1] Escribir el caso de uso `EvaluarSolicitud` en
  `BE/app/modules/rules/aplicacion/evaluar_solicitud.py`: elige la referencia de la unidad o la
  general (FR-006), consulta el modelo y aplica `explicar`. Devuelve una `EvaluacionInusual`
- [X] T014 [US1] Escribir `DetectorIsolationForest` y `DetectorSeguro` en
  `BE/app/modules/rules/infraestructura/detector.py`. `DetectorIsolationForest` evalúa y guarda en
  `aviso_inusual` dentro de un SAVEPOINT, con una fila de cabecera si no hay avisos (data-model.md
  AvisoInusual.item_id), y lee `aviso_de`. `DetectorSeguro` atrapa cualquier error y lo registra.
  El ensamblado va en `BE/app/modules/rules/infraestructura/dependencias.py`
- [X] T015 [US1] Inyectar el detector en `EnviarRequerimiento` en
  `BE/app/modules/requests/aplicacion/enviar_requerimiento.py`: evalúa después de `req.enviar`
  sin cambiar estado, historial ni auditoría (FR-005). Conectarlo en el `construir_enviar` de la
  infraestructura de requests
- [X] T016 [US1] Agregar `aviso_inusual` a la vista del detalle en
  `BE/app/modules/requests/aplicacion/consultar_requerimientos.py`, con la regla de visibilidad
  "nunca para `OFICIAL_LOGISTICA`" en `politica_acceso.py` (research R8). Agregar el esquema
  `AvisoInusualSalida` y el campo en `RequerimientoSalida`, en
  `BE/app/modules/requests/presentacion/esquemas.py` (contracts/detalle-aviso.md), y documentarlo
  en la descripción del detalle
- [X] T017 [US1] Llamar a `python -m app.modules.rules.entrenar --si-no-existe` en
  `BE/docker-entrypoint.sh` después de los seeds, solo si `CARGAR_SEEDS=true` y sin abortar si
  falla. Crear `BE/app/modules/rules/entrenar.py` (contracts/comandos-ia.md, Reentrenar)
- [X] T018 [P] [US1] Escribir las pruebas unitarias del detector en
  `BE/tests/unitarias/test_detector_inusuales.py`: entrena con el historial generado, marca
  ×5, ×10 y ×15, no marca pedidos habituales ni menores, y una unidad sin historial usa la
  referencia general
- [X] T019 [US1] Escribir las pruebas de integración en
  `BE/tests/integracion/test_aviso_inusual.py`: envío inusual con aviso visible para el comandante
  y `null` para el oficial; envío habitual sin aviso; dos ítems inusuales; el aviso sigue igual
  después de reentrenar; firmar y rechazar se comportan igual (FR-005)

## Phase 4: User Story 2 - El sistema sigue igual sin el detector (Priority: P2)

**Goal**: sin modelo, con poco historial o con una falla, el flujo no cambia y no hay aviso.

**Independent Test**: quickstart §4.

- [X] T020 [US2] Escribir las pruebas en `BE/tests/integracion/test_detector_a_prueba_de_fallas.py`:
  sin archivo de modelo, con el modelo corrupto, con una versión de formato distinta, con un
  detector que lanza excepción, con `DETECTOR_ACTIVO=false` y con un historial menor al mínimo.
  En todos los casos el envío responde 200 y el aviso es `null`, y las transiciones de un recorrido
  completo son idénticas (SC-002)
- [X] T021 [US2] Ajustar lo que haga falta para que las pruebas de T020 pasen en
  `BE/app/modules/rules/infraestructura/detector.py` y `almacen_modelo.py` (por ejemplo, que el
  SAVEPOINT no deje la sesión abortada)

## Phase 5: User Story 3 - Reentrenar y medir (Priority: P3)

**Goal**: un comando reentrena con el historial y las solicitudes aprobadas, el modelo persiste y
la precisión queda medida.

**Independent Test**: quickstart §5 y §6.

- [X] T022 [US3] Implementar `LecturaPedidosAprobados` en Requerimientos, en
  `BE/app/modules/requests/infraestructura/repositorio_postgres.py`: líneas de solicitudes
  `APROBADA` o posteriores, sin rechazadas ni anuladas (aclaración Q3). El comando `entrenar` las
  agrega a `historial_pedido` con `origen = 'SOLICITUD'` sin duplicarlas (data-model.md
  HistorialPedido.requerimiento_id, unicidad parcial)
- [X] T023 [US3] Escribir el comando de evaluación `BE/app/modules/rules/evaluar.py`
  (contracts/comandos-ia.md, Evaluar): entrena en memoria con el historial generado, evalúa el
  conjunto etiquetado y escribe `metricas.json` e `informe.md`
- [X] T024 [US3] Escribir las pruebas en `BE/tests/integracion/test_entrenar_detector.py` (el
  comando guarda el modelo, toma las aprobadas y no las rechazadas, no duplica al repetir y sale
  con código 2 con poco historial) y en `BE/tests/unitarias/test_evaluacion_detector.py`
  (precisión ≥ 0,80, SC-003)
- [X] T025 [US3] Generar la evidencia en `evidencias/IA/` (`metricas.json` e `informe.md`) y
  agregar la sección "IA" en `evidencias/README.md`

## Phase 6: Frontend

- [X] T026 [P] [US1] Agregar el tipo `AvisoInusual` y el campo `aviso_inusual` en
  `FE/src/api/tipos.ts`
- [X] T027 [US1] Escribir el componente `FE/src/componentes/AvisoInusual.tsx` (aviso general
  informativo, con `role="status"` y sin estilo de error) y la nota por ítem en
  `FE/src/paginas/DetalleSolicitud.tsx`. Agregar los estilos en `FE/src/estilos.css`
- [X] T028 [P] [US1] Escribir las pruebas de Jest en `FE/tests/componentes/AvisoInusual.test.tsx`
  y ampliar `FE/tests/paginas/DetalleSolicitud.test.tsx`: con aviso, sin aviso, y que las acciones
  de firma sigan disponibles

## Phase 7: Polish & Cross-Cutting

- [X] T029 Ampliar EQ-01 en `BE/tests/integracion/test_eq01_control_acceso.py`: el aviso no se
  expone al oficial de logística y sí a los demás roles que ven el detalle. Regenerar la evidencia
  de EQ-01
- [X] T030 [P] Revisar SC-005 (el detector no tiene salida a la red): `grep` de clientes HTTP en
  `BE/app/modules/rules/`. Registrarlo en `specs/007-detector-inusuales/cierre.md`
- [X] T033 [P] Ampliar las pruebas externas de la API: `tecnologia/pruebas/jest-api/pruebas/aviso-inusual.test.ts`
  (Supertest: el oficial no ve el aviso y el comandante sí) y una petición con su prueba en
  `tecnologia/pruebas/postman/sga-001.postman_collection.json` (análisis E2)
- [ ] T031 (parcial; la medición k6 de SC-004 no está implementada, ver cierre.md) Ejecutar en local Ruff, pytest completo con cobertura, Jest, ESLint y tsc, y recorrer
  el quickstart §1–§7 con Docker Compose en local. Medir SC-004 con k6 EQ-04 en local
  (20 VU: detalle y envío) y guardar el resultado en `evidencias/EQ-04/007-detalle/` (análisis E1).
  **k6 no ejecutado**: el script `tecnologia/pruebas/k6/eq04_007_detalle.js` está listo, pero
  necesita la contraseña de demostración y auto mode bloqueó leerla del `.env`. Lo ejecuta la autora
- [X] T032 Escribir el cierre en `specs/007-detector-inusuales/cierre.md`: lo implementado, los
  resultados, lo no implementado y lo que espera la confirmación de la autora (fusionar y
  desplegar)

## Dependencies & Execution Order

- Setup (T001–T003) → Foundational (T004–T008) → US1 (T009–T019) → US2 (T020–T021) y US3
  (T022–T025) → Frontend (T026–T028) → Polish (T029–T032).
- US2 y US3 dependen de que exista el detector de US1, pero son independientes entre sí.
- El frontend solo depende del contrato (T016) y puede ir en paralelo con US2 y US3.

## Parallel Example: User Story 1

```text
T009 historial_pedidos.py   ‖   T018 pruebas unitarias del detector (después de T012–T013)
T026 tipos.ts               ‖   T028 pruebas de Jest (después de T027)
```

## Implementation Strategy

- **MVP**: Phase 1 + Phase 2 + US1. Con eso, el aviso ya funciona de punta a punta en el backend.
- Después vienen US2 (robustez), US3 (reentrenamiento y métrica), el frontend y el pulido.
- Commits: uno al final de cada fase, según plan.md, "Fases de implementación y commits".

## Notas de implementación

- **T007**: `LecturaPedidosAprobados` se definió en `rules/dominio/puertos.py` y no en Requerimientos,
  porque el puerto lo **consume** Reglas (inversión de dependencias); Requerimientos lo implementa
  en T022. En `requests/dominio/puertos.py` quedan `DetectorInusuales`, `DetectorNulo` y los datos
  que cruzan el puerto (`LineaParaEvaluar`, `AvisoItemInusual`, `AvisoRequerimientoInusual`).
- **T005**: `TRUNCATE item … CASCADE` ya vaciaba las tablas nuevas por sus FK; igual se listan en
  `TABLAS_DE_NEGOCIO` para que quede explícito.
- **T014**: `aviso_inusual` tiene además la columna `pedido` (numeric(14,2)), para mostrar sin
  pérdida lo pedido en soles cuando el motivo es por monto; data-model.md §2 lo registra.
- **T017**: el comando `entrenar` ya suma las solicitudes aprobadas (T022), así que el
  `LecturaPedidosAprobadosPostgres` se escribió junto con él.
- **T021**: no hizo falta cambiar el código de T014: las pruebas de T020 pasaron a la primera,
  incluido un error SQL real dentro del SAVEPOINT (el envío se confirma igual).
- **T027**: colores nuevos `--color-info` y `--color-info-fondo` (azul informativo, no el ámbar de
  advertencia ni el rojo de error); `contraste.test.ts` verifica que cumplen WCAG AA.

