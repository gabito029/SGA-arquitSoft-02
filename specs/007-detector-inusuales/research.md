# Research: Detector de pedidos inusuales (007)

## R1. Variables del modelo

- **Decision**: cada línea se describe con tres variables:
  - `log(cantidad / promedio_ref)`, donde `promedio_ref` es la cantidad media de la unidad para ese
    ítem (o la general si la unidad tiene menos de 5 pedidos, FR-006);
  - `log(monto / monto_medio_ref)`;
  - `log1p(cantidad)`.

  Las proporciones con el promedio hacen comparables ítems de escalas muy distintas (400 bidones
  frente a 2 radios). La tercera variable deja al modelo distinguir pedidos chicos de grandes.
- **Rationale**: Isolation Forest aísla los puntos raros en el espacio de las variables. Sin
  normalizar por unidad e ítem, cualquier ítem barato y de mucho volumen parecería "inusual". Usar
  la proporción también deja el motivo explicable con los mismos números (FR-004).
- **Alternatives considered**:
  - Cantidad cruda con *one-hot* de unidad e ítem: con 4 × 14 combinaciones y pocos datos, el
    árbol aísla por la combinación y no por la cantidad.
  - Un modelo por unidad e ítem: harían falta muchos datos por combinación.

## R2. Hiperparámetros

- **Decision**: `IsolationForest(n_estimators=200, contamination=0.03, random_state=7)`. Una línea
  es inusual si el modelo predice −1 **y** la proporción de cantidad o de monto es ≥ 3 (FR-004).
  Solo se avisa hacia arriba (Assumptions de la spec).
- **Rationale**: `contamination` fija qué tan permisivo es el modelo. La segunda condición garantiza
  que cada aviso tenga un motivo numérico y que no se avise de pedidos menores. La semilla fija
  hace reproducible la evaluación.
- **Alternatives considered**: solo el umbral ×3, sin modelo. Es más simple, pero no cumple RF15 ni
  ADR-014, que piden un modelo de aprendizaje automático. El modelo filtra combinaciones donde ×3
  es normal porque esa unidad varía mucho.

## R3. Historial ficticio y conjunto de prueba

- **Decision**: `seeds/historial_pedidos.py` genera las líneas con `random.Random(2026)`:
  - Cada unidad tiene un tamaño relativo (BIM-11: 1,0; BIM-12: 0,8; BIM-21: 1,2; BIM-22: 0,6).
  - Cada ítem tiene una cantidad base (por ejemplo, 40 raciones o 2 radios).
  - La cantidad sigue una lognormal alrededor de `base × tamaño`, con σ = 0,25.
  - Son 8 pedidos por unidad e ítem en los 12 meses anteriores: unas 450 líneas.
  - Se cargan en `historial_pedido` con `origen = 'SEMILLA'` y ids fijos (idempotente).

  El conjunto de prueba sale del mismo generador con **otra semilla** (`Random(4242)`): 200 líneas
  normales y 40 inusuales, con la cantidad multiplicada por un factor entre 5 y 15. Cada línea
  trae su etiqueta. Nunca se guarda en la base ni se usa para entrenar.
- **Rationale**: es determinista, realista (las unidades grandes piden más y hay variación natural)
  y separa entrenamiento de evaluación.
- **Alternatives considered**: cargar solicitudes reales ficticias. La autora lo descartó en la
  aclaración Q1.

## R4. Cuándo y dónde se guarda la evaluación

- **Decision**: la evaluación corre en `EnviarRequerimiento.ejecutar`, después de `req.enviar(...)`
  y dentro de la misma transacción, a través del puerto. El resultado se guarda en `aviso_inusual`
  dentro de un SAVEPOINT. Si falla, se hace *rollback* solo del SAVEPOINT, se registra en el log y
  el envío continúa.
- **Rationale**: FR-008 pide un resultado fijo, aunque después se reentrene. El SAVEPOINT evita que
  un error del aviso deje la transacción de PostgreSQL abortada.
- **Alternatives considered**:
  - Evaluar al abrir el detalle: el resultado cambiaría con cada reentrenamiento y costaría en cada
    lectura.
  - Evaluar después del commit: si falla, la solicitud quedaría enviada sin rastro de por qué no
    se evaluó.

## R5. Carga del modelo en varias réplicas

- **Decision**: cada réplica carga el modelo de forma perezosa desde `/datos/modelos/detector.joblib`
  y lo guarda en memoria junto con el `mtime` del archivo. Antes de evaluar compara el `mtime`
  (un `stat`, unos µs) y vuelve a cargar si cambió. El reentrenamiento escribe
  `detector.joblib.tmp` y hace `os.replace`, que es atómico.
- **Rationale**: tras reentrenar, las réplicas toman el modelo nuevo sin reiniciarse y nunca leen
  un archivo a medias.
- **Alternatives considered**: guardar el modelo en PostgreSQL o en Redis. La spec pide un volumen,
  y el modelo pesa unos 2 MB.

## R6. Seguridad del archivo del modelo

- **Decision**: joblib (pickle) solo se carga desde el volumen interno `modelos_ia`, que no se
  expone por HTTP ni lo puede escribir un usuario. El archivo guarda `formato = 1` y la versión de
  scikit-learn. Si no coinciden, se trata como "sin modelo". Cualquier excepción al cargar, como un
  archivo corrupto, también es "sin modelo", con una advertencia en el log.
- **Rationale**: pickle ejecuta código al cargar. Solo es aceptable con archivos de confianza que
  genera el propio sistema.
- **Alternatives considered**: `skops.io`, una carga segura con tipos permitidos. Es otra
  dependencia más y el riesgo ya queda acotado al volumen interno. Queda anotado como mejora.

## R7. Reentrenamiento y primer arranque

- **Decision**:
  - `python -m app.modules.rules.entrenar` toma el historial `SEMILLA` más las líneas de
    solicitudes aprobadas o despachadas (aclaración Q3), entrena, guarda e informa la versión, la
    fecha y el número de líneas.
  - Con `--si-no-existe` solo entrena si no hay modelo. El entrypoint lo llama después de los seeds
    (solo con `CARGAR_SEEDS=true`), para que el entorno local quede listo.
  - Las líneas de solicitudes reales llegan por un puerto de lectura que implementa Requerimientos.
    Reglas no lee tablas de otro módulo.
- **Rationale**: la spec pide un comando. Con el entrypoint el sistema queda usable sin pasos
  manuales. Si dos réplicas arrancan a la vez, las dos entrenan con la misma semilla y escriben el
  mismo modelo; `os.replace` hace que no haya lecturas a medias.

## R8. Visibilidad del aviso (aclaración Q2)

- **Decision**: `ConsultarRequerimientos.detalle` llena `aviso_inusual` salvo si el actor es
  `OFICIAL_LOGISTICA`, en cuyo caso queda `null`. La regla vive en `politica_acceso.py`, junto con
  las demás reglas de visibilidad, y EQ-01 la prueba.

## R9. Métrica de evaluación

- **Decision**: `python -m app.modules.rules.evaluar` entrena con el historial de los seeds, evalúa
  el conjunto etiquetado (R3) y calcula precisión, exhaustividad, F1 y la matriz de confusión con
  `sklearn.metrics`. Escribe `evidencias/IA/metricas.json` e `informe.md`. Una prueba de pytest
  exige que la precisión sea ≥ 0,80 (SC-003).
