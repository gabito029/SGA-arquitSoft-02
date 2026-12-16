# Implementation Plan: Detector de pedidos inusuales

**Branch**: `007-detector-inusuales` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-detector-inusuales/spec.md`

## Summary

Al **enviar** una solicitud, el módulo Reglas evalúa cada línea (unidad, ítem, cantidad y monto)
con un **Isolation Forest** de scikit-learn (ADR-014) y la compara con el promedio de esa unidad
para ese ítem. Si el modelo la marca y el pedido es al menos 3 veces el promedio de referencia, se
guarda un aviso con su motivo en lenguaje claro. El detalle de la solicitud muestra los avisos a
todos los roles que pueden verla, salvo al oficial de logística.

El detector solo informa. Si no hay modelo, si hay pocos datos o si algo falla, el envío sigue
igual y no hay aviso.

El modelo se entrena con un historial ficticio y realista, agregado a los seeds en una tabla aparte
(no como solicitudes). Se reentrena con un comando y se guarda en un volumen que comparten las
réplicas. Una evaluación reproducible sobre un conjunto etiquetado deja la precisión en
`evidencias/IA/`.

## Technical Context

**Language/Version**: Python 3.12 (imagen `python:3.12-slim`) en el backend; TypeScript + React en
el frontend.

**Primary Dependencies**: las del backend (FastAPI, SQLAlchemy, Alembic) más **scikit-learn ≥ 1.5**,
que trae NumPy, SciPy y joblib. No se agregan servicios ni contenedores.

**Storage**:
- PostgreSQL: tablas nuevas `historial_pedido` y `aviso_inusual`, en la migración 0007.
- Volumen Docker `modelos_ia`, montado en `/datos/modelos` dentro de la api, para el modelo
  serializado.

**Testing**: pytest para la unidad del detector, la integración con PostgreSQL y la evaluación;
Jest para el aviso en el detalle; EQ-01 se amplía con la visibilidad del aviso.

**Target Platform**: Linux con Docker Compose, en local y en el despliegue. 007 **no se despliega**
sin la confirmación de la autora.

**Project Type**: aplicación web (backend FastAPI + frontend React).

**Performance Goals**:
- La inferencia de una solicitud (hasta unas 20 líneas) tarda menos de 50 ms.
- El entrenamiento con unas 500 líneas tarda menos de 10 s.
- SC-004: el detalle y el envío responden con p95 < 2 s.

**Constraints**:
- Ningún dato sale del servidor (ADR-014, DA07).
- Una falla del detector nunca hace fallar el envío.
- El modelo se lee entero o no se lee: se escribe a un archivo temporal y luego se reemplaza en un
  paso.

**Scale/Scope**:
- 4 unidades, 14 ítems y unas 450 líneas de historial ficticio.
- Una solicitud tiene de 1 a 10 líneas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | El detector está en el módulo **Reglas** con Isolation Forest y scikit-learn, como pide ADR-014. scikit-learn está en el stack desde v1.8.1. No hay contenedores nuevos. `docs/` no se toca | ✅ |
| II. SDD | Trazado a HU16, RF15, ADR-014, DA01, DA06 y DA07 | ✅ |
| III. Incremental | Es el último incremento del Sprint 2 (v1.8.1). Lo que no se haga se declara no implementado en tasks.md | ✅ |
| IV. API REST documentada | No hay endpoints nuevos. El detalle suma el campo `aviso_inusual`, documentado con `documentar(...)` y con un ejemplo | ✅ |
| V. Diseño limpio | Requerimientos depende de un **puerto** `DetectorInusuales` y no de scikit-learn. La lógica del motivo es pura y se prueba sin modelo | ✅ |
| VI. Pruebas | pytest con casos normales, inusuales, sin modelo, con falla y de evaluación; Jest para el aviso; EQ-01 ampliado | ✅ |
| VII. Calidad | Métrica de precisión en `evidencias/IA/`; EQ-04 del detalle sin regresión; EQ-01 con el aviso oculto al oficial | ✅ |
| VIII. Datos y caché | Dos tablas nuevas con índices diseñados (ver [data-model.md](data-model.md)). Redis no se usa. El modelo vive en un volumen, no en la base | ✅ |
| IX. Dominio | Ninguna transición cambia. El aviso no entra en el contenido firmado ni en el PDF (ADR-004) | ✅ |
| X. Seguridad | El aviso tiene el mismo control de acceso que el detalle, sin el oficial de logística. El modelo se carga solo desde el volumen propio (ver research R6). No hay red externa | ✅ |
| XI. Español | Documentos, código y commits en español | ✅ |

**Re-evaluación tras el diseño (Phase 1)**: sin violaciones. El riesgo abierto es que el modelo
serializado (joblib, que usa pickle) solo se puede leer de forma segura si es de confianza. Se
mitiga en research R6: solo se carga desde el volumen interno y se verifica su versión.

## Patrones (principio V)

- **Puerto y adaptador**: Requerimientos define el puerto `DetectorInusuales` con dos operaciones:
  `evaluar(unidad, lineas) -> EvaluacionInusual | None` y `aviso_de(requerimiento) -> ...`. Reglas
  lo implementa. `DetectorNulo` es el adaptador sin modelo.
- **Fachada a prueba de fallas**: `DetectorSeguro` envuelve el detector real, atrapa cualquier
  excepción, la registra en el log y devuelve "sin evaluación". FR-007 se cumple por construcción.
- **Strategy para el motivo**: `explicar(linea, referencia, umbral) -> Motivo | None` es una
  función pura que separa el texto en lenguaje claro de la decisión del modelo.
- **Repository / Unit of Work**: se reutilizan. El aviso se guarda dentro de un **SAVEPOINT**
  (`begin_nested`), para que un error al guardarlo no aborte el envío.

## Project Structure

### Documentation (this feature)

```text
specs/007-detector-inusuales/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── detalle-aviso.md     # campo aviso_inusual del detalle
│   └── comandos-ia.md       # entrenar y evaluar
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

```text
tecnologia/backend/
├── app/modules/rules/
│   ├── dominio/deteccion.py           # LineaPedido, Referencia, Motivo, explicar() (puro)
│   ├── aplicacion/
│   │   ├── evaluar_solicitud.py       # caso de uso: modelo + promedios → EvaluacionInusual
│   │   └── entrenar_modelo.py         # caso de uso: historial → modelo guardado
│   ├── infraestructura/
│   │   ├── modelos.py                 # HistorialPedidoModelo, AvisoInusualModelo
│   │   ├── almacen_modelo.py          # guardar/cargar el modelo (joblib, escritura atómica)
│   │   ├── detector.py                # DetectorIsolationForest, DetectorSeguro, DetectorNulo
│   │   └── dependencias.py
│   ├── entrenar.py                    # python -m app.modules.rules.entrenar
│   └── evaluar.py                     # python -m app.modules.rules.evaluar
├── app/modules/requests/              # puerto DetectorInusuales; envío y detalle lo usan
├── migrations/versions/0007_detector_inusuales.py
├── seeds/historial_pedidos.py         # generador determinista del historial y del conjunto de prueba
└── tests/{unitarias,integracion}/     # detector, motivo, envío, detalle, EQ-01, evaluación

tecnologia/frontend/src/
├── api/tipos.ts                       # AvisoInusual
├── componentes/AvisoInusual.tsx
└── paginas/DetalleSolicitud.tsx

evidencias/IA/                         # metricas.json, informe.md
```

**Structure Decision**: es la estructura web existente. Todo lo nuevo del backend vive en el módulo
`rules` (ADR-001, ADR-014). Requerimientos solo conoce el puerto.

## Fases de implementación y commits

1. **Fundación**: dependencia scikit-learn, migración 0007, modelos ORM, configuración y volumen.
   Commit `feat(reglas): base del detector de pedidos inusuales`.
2. **US1, núcleo**: generador del historial en los seeds, entrenamiento, evaluación de una
   solicitud, motivo, aviso guardado al enviar y campo del detalle. Commit `feat(reglas): aviso de
   pedido inusual al enviar`.
3. **US2, a prueba de fallas**: sin modelo, con pocos datos o con falla, el flujo sigue igual.
   Commit `test(reglas): el envío no depende del detector`.
4. **US3, reentrenamiento y evaluación**: comando, conjunto de prueba, métrica y evidencia.
   Commit `feat(reglas): reentrenamiento y evaluación del detector`.
5. **Frontend**: el aviso en el detalle. Commit `feat(frontend): aviso de pedido inusual en el
   detalle`.
6. **Calidad y cierre**: EQ-01, documentación y Swagger, quickstart y cierre. Commit `docs(007):
   cierre`.

## Complexity Tracking

Sin violaciones que justificar.
