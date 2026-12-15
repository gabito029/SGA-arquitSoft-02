"""Medir el detector con un conjunto etiquetado (007; contracts/comandos-ia.md, Evaluar; SC-003).

    python -m app.modules.rules.evaluar [--salida CARPETA]

Entrena en memoria con el historial que generan los seeds (sin base de datos) y evalúa el
conjunto de prueba de research R3: 200 pedidos habituales y 40 inusuales (5 a 15 veces lo
habitual), generados con otra semilla y nunca usados para entrenar (aclaración Q4).
Escribe ``metricas.json`` e ``informe.md``. Sale con 0 si la precisión es ≥ 0,80 y con 1 si no.
"""

import argparse
import json
import platform
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import sklearn

from app.modules.rules.aplicacion.entrenar_modelo import (
    CONTAMINACION,
    ESTIMADORES,
    SEMILLA,
    Parametros,
    entrenar,
)
from app.modules.rules.aplicacion.evaluar_solicitud import evaluar
from app.modules.rules.dominio.deteccion import LineaPedido
from seeds.cargar import ITEMS, id_fijo
from seeds.historial_pedidos import (
    SEMILLA_HISTORIAL,
    SEMILLA_PRUEBA,
    PedidoGenerado,
    generar_conjunto_prueba,
    generar_historial,
)

PRECISION_MINIMA = 0.80


def _linea(p: PedidoGenerado, valores: dict[str, Decimal]) -> LineaPedido:
    return LineaPedido(
        id_fijo("organo", p.unidad),
        id_fijo("item", p.item),
        p.cantidad,
        valores[p.item] * p.cantidad,
    )


def medir(parametros: Parametros | None = None) -> dict:
    parametros = parametros or Parametros()
    valores = {codigo: Decimal(valor) for codigo, _, _, _, valor, _ in ITEMS}
    historial = generar_historial()
    inicio = time.monotonic()
    artefacto = entrenar(
        [_linea(p, valores) for p in historial], parametros, ahora=datetime(2026, 12, 1, tzinfo=UTC)
    )
    segundos_entrenamiento = time.monotonic() - inicio
    vp = fp = fn = vn = 0
    ejemplos: list[dict] = []
    for caso in generar_conjunto_prueba():
        linea = _linea(caso, valores)
        resultado = evaluar(artefacto, linea.unidad_id, [linea])
        marcado = resultado.hay_aviso
        if marcado and caso.inusual:
            vp += 1
        elif marcado:
            fp += 1
        elif caso.inusual:
            fn += 1
        else:
            vn += 1
        if marcado and len(ejemplos) < 5:
            ejemplos.append(
                {"unidad": caso.unidad, "item": caso.item, "motivo": resultado.motivos[0].texto}
            )
    precision = vp / (vp + fp) if vp + fp else 0.0
    exhaustividad = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precision * exhaustividad / (precision + exhaustividad) if vp else 0.0
    return {
        "precision": round(precision, 4),
        "exhaustividad": round(exhaustividad, 4),
        "f1": round(f1, 4),
        "matriz_confusion": {
            "verdaderos_positivos": vp,
            "falsos_positivos": fp,
            "falsos_negativos": fn,
            "verdaderos_negativos": vn,
        },
        "casos": {"total": vp + fp + fn + vn, "inusuales": vp + fn, "habituales": fp + vn},
        "historial_entrenamiento": len(historial),
        "segundos_entrenamiento": round(segundos_entrenamiento, 2),
        "semillas": {"historial": SEMILLA_HISTORIAL, "prueba": SEMILLA_PRUEBA, "modelo": SEMILLA},
        "modelo": {
            "algoritmo": "IsolationForest",
            "n_estimators": ESTIMADORES,
            "contamination": CONTAMINACION,
            "factor_minimo": parametros.factor_minimo,
            "minimo_pedidos_unidad": parametros.minimo_pedidos_unidad,
            "version": artefacto["version"],
        },
        "entorno": {"scikit_learn": sklearn.__version__, "python": platform.python_version()},
        "precision_minima": PRECISION_MINIMA,
        "cumple": precision >= PRECISION_MINIMA,
        "ejemplos_de_motivo": ejemplos,
    }


def informe(m: dict) -> str:
    c = m["matriz_confusion"]
    filas = "\n".join(
        f"| {e['unidad']} | {e['item']} | {e['motivo']} |" for e in m["ejemplos_de_motivo"]
    )
    k = m["casos"]
    casos = f"{k['total']} ({k['inusuales']} inusuales, {k['habituales']} habituales)"
    veredicto = "**cumple**" if m["cumple"] else "**no cumple**"
    return f"""# Evaluación del detector de pedidos inusuales (007; HU16, RF15, ADR-014)

Generado con `python -m app.modules.rules.evaluar`.
Criterio: SC-003, precisión ≥ {m["precision_minima"]:.2f}.

## Resultado: {veredicto}

| Métrica | Valor |
|---|---|
| Precisión | {m["precision"]:.4f} |
| Exhaustividad | {m["exhaustividad"]:.4f} |
| F1 | {m["f1"]:.4f} |
| Casos | {casos} |
| Entrenamiento | {m["historial_entrenamiento"]} líneas en {m["segundos_entrenamiento"]} s |

## Matriz de confusión

| | Marcado | No marcado |
|---|---|---|
| Inusual | {c["verdaderos_positivos"]} | {c["falsos_negativos"]} |
| Habitual | {c["falsos_positivos"]} | {c["verdaderos_negativos"]} |

## Método

- **Modelo**: Isolation Forest de scikit-learn {m["entorno"]["scikit_learn"]}
  (`n_estimators={m["modelo"]["n_estimators"]}`, `contamination={m["modelo"]["contamination"]}`,
  `random_state={m["semillas"]["modelo"]}`), entrenado en memoria con el historial ficticio de los
  seeds ({m["historial_entrenamiento"]} líneas, semilla {m["semillas"]["historial"]}).
- **Variables por línea**: `log(cantidad / promedio)`, `log(monto / monto medio)` y
  `log1p(cantidad)`, frente al promedio de la unidad para ese ítem (o el general si la unidad tiene
  menos de {m["modelo"]["minimo_pedidos_unidad"]} pedidos).
- **Regla de aviso**: el modelo marca la línea **y** el pedido es al menos
  {m["modelo"]["factor_minimo"]:g} veces el promedio (todo aviso tiene un motivo numérico; pedir
  menos nunca avisa).
- **Conjunto de prueba**: generado con otra semilla ({m["semillas"]["prueba"]}) y nunca usado para
  entrenar: pedidos habituales con la misma variación que el historial y pedidos inusuales de 5 a
  15 veces lo habitual.

## Ejemplos de motivo

| Unidad | Ítem | Motivo |
|---|---|---|
{filas}

## Límites

Los datos son ficticios y el conjunto de prueba sale del mismo generador que el historial, así que
la medida muestra que el detector hace lo que se diseñó, no cómo se comportará con pedidos reales.
Con datos reales habrá que volver a medir con un conjunto etiquetado por el área de logística.
"""


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("--salida", default=".", help="Carpeta de metricas.json e informe.md")
    salida = Path(analizador.parse_args(argv).salida)
    salida.mkdir(parents=True, exist_ok=True)
    metricas = medir()
    (salida / "metricas.json").write_text(
        json.dumps(metricas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (salida / "informe.md").write_text(informe(metricas), encoding="utf-8", newline="\n")
    print(
        f"Precisión {metricas['precision']:.4f}, exhaustividad {metricas['exhaustividad']:.4f} "
        f"({'cumple' if metricas['cumple'] else 'NO cumple'} SC-003). Salida en {salida}."
    )
    return 0 if metricas["cumple"] else 1


if __name__ == "__main__":
    sys.exit(main())
