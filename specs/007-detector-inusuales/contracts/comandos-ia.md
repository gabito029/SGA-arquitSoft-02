# Contrato: comandos del detector

Se ejecutan dentro del contenedor `api`, sin red externa.

## Reentrenar

```
docker compose exec api python -m app.modules.rules.entrenar [--si-no-existe]
```

- Lee el historial `SEMILLA` y agrega las líneas de las solicitudes aprobadas o despachadas que
  todavía no están (origen `SOLICITUD`).
- Entrena y guarda de forma atómica en `$MODELOS_DIR/detector.joblib`.
- Si todo sale bien, sale con código 0 e imprime
  `Modelo <version> entrenado con <n> líneas en <s> s.`
- Con menos de `DETECTOR_MINIMO_LINEAS` líneas, sale con código 2, imprime
  `Historial insuficiente: <n> líneas (mínimo <m>).` y no toca el modelo anterior.
- Con `--si-no-existe`, si ya hay un modelo válido, sale con código 0 sin entrenar.

## Evaluar

```
docker compose exec api python -m app.modules.rules.evaluar [--salida /ruta]
python -m app.modules.rules.evaluar --salida ../../evidencias/IA        # en local, sin Docker
```

- Entrena en memoria con el historial generado por los seeds, sin usar la base, y evalúa el
  conjunto etiquetado de research R3.
- Escribe `metricas.json` (precisión, exhaustividad, F1, matriz de confusión, número de casos,
  semillas, versión de scikit-learn y parámetros) e `informe.md` en la carpeta de salida.
- Sale con código 0 si la precisión es ≥ 0,80 (SC-003) y con código 1 si no.
