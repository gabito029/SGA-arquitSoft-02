# Evaluación del detector de pedidos inusuales (007; HU16, RF15, ADR-014)

Generado con `python -m app.modules.rules.evaluar`.
Criterio: SC-003, precisión ≥ 0.80.

## Resultado: **cumple**

| Métrica | Valor |
|---|---|
| Precisión | 1.0000 |
| Exhaustividad | 1.0000 |
| F1 | 1.0000 |
| Casos | 240 (40 inusuales, 200 habituales) |
| Entrenamiento | 448 líneas en 0.76 s |

## Matriz de confusión

| | Marcado | No marcado |
|---|---|---|
| Inusual | 40 | 0 |
| Habitual | 0 | 200 |

## Método

- **Modelo**: Isolation Forest de scikit-learn 1.10.0
  (`n_estimators=200`, `contamination=0.03`,
  `random_state=7`), entrenado en memoria con el historial ficticio de los
  seeds (448 líneas, semilla 2026).
- **Variables por línea**: `log(cantidad / promedio)`, `log(monto / monto medio)` y
  `log1p(cantidad)`, frente al promedio de la unidad para ese ítem (o el general si la unidad tiene
  menos de 5 pedidos).
- **Regla de aviso**: el modelo marca la línea **y** el pedido es al menos
  3 veces el promedio (todo aviso tiene un motivo numérico; pedir
  menos nunca avisa).
- **Conjunto de prueba**: generado con otra semilla (4242) y nunca usado para
  entrenar: pedidos habituales con la misma variación que el historial y pedidos inusuales de 5 a
  15 veces lo habitual.

## Ejemplos de motivo

| Unidad | Ítem | Motivo |
|---|---|---|
| BIM-11 | INT-009 | Pide 12 veces más que el promedio de su unidad para este ítem (promedio: 11; pedido: 135). |
| BIM-22 | MG-002 | Pide 6,4 veces más que el promedio de su unidad para este ítem (promedio: 2; pedido: 12). |
| BIM-21 | MG-004 | Pide 17 veces más que el promedio de su unidad para este ítem (promedio: 2; pedido: 34). |
| BIM-12 | INT-004 | Pide 10 veces más que el promedio de su unidad para este ítem (promedio: 13; pedido: 139). |
| BIM-11 | INT-001 | Pide 3,8 veces más que el promedio de su unidad para este ítem (promedio: 42; pedido: 159). |

## Límites

Los datos son ficticios y el conjunto de prueba sale del mismo generador que el historial, así que
la medida muestra que el detector hace lo que se diseñó, no cómo se comportará con pedidos reales.
Con datos reales habrá que volver a medir con un conjunto etiquetado por el área de logística.
