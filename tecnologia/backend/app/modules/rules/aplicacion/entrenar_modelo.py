"""Caso de uso: entrenar el detector de pedidos inusuales (007; research R1, R2 y R7; ADR-014).

Isolation Forest no supervisado sobre tres variables por línea, todas relativas al promedio de la
unidad para ese ítem (o al general si la unidad tiene pocos pedidos, FR-006):
``log(cantidad / promedio)``, ``log(monto / monto medio)`` y ``log1p(cantidad)``. Así un pedido de
400 bidones y uno de 2 radios son comparables, y el motivo se explica con los mismos números.
"""

import math
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np
import sklearn
from sklearn.ensemble import IsolationForest

from app.modules.rules.dominio.deteccion import Ambito, LineaPedido, Referencia

FORMATO = 1
ESTIMADORES = 200
CONTAMINACION = 0.03
SEMILLA = 7

Promedio = tuple[float, float, int]  # (cantidad media, monto medio, n)


@dataclass(frozen=True)
class Parametros:
    factor_minimo: float = 3.0
    minimo_pedidos_unidad: int = 5
    minimo_lineas: int = 200


class HistorialInsuficiente(Exception):
    def __init__(self, lineas: int, minimo: int) -> None:
        super().__init__(f"Historial insuficiente: {lineas} líneas (mínimo {minimo}).")
        self.lineas = lineas
        self.minimo = minimo


def calcular_promedios(
    lineas: list[LineaPedido],
) -> tuple[dict[tuple[uuid.UUID, uuid.UUID], Promedio], dict[uuid.UUID, Promedio]]:
    suma_u: dict[tuple[uuid.UUID, uuid.UUID], list[float]] = defaultdict(lambda: [0.0, 0.0, 0])
    suma_g: dict[uuid.UUID, list[float]] = defaultdict(lambda: [0.0, 0.0, 0])
    for linea in lineas:
        for acumulado in (suma_u[(linea.unidad_id, linea.item_id)], suma_g[linea.item_id]):
            acumulado[0] += linea.cantidad
            acumulado[1] += float(linea.monto)
            acumulado[2] += 1

    def media(a: list[float]) -> Promedio:
        return (a[0] / a[2], a[1] / a[2], int(a[2]))

    return {k: media(v) for k, v in suma_u.items()}, {k: media(v) for k, v in suma_g.items()}


def referencia_para(artefacto: dict, unidad_id: uuid.UUID, item_id: uuid.UUID) -> Referencia | None:
    """Promedio de la unidad si tiene suficientes pedidos; si no, el general; si no, ninguno."""
    minimo = artefacto["parametros"]["minimo_pedidos_unidad"]
    propio = artefacto["promedios"].get((unidad_id, item_id))
    if propio and propio[2] >= minimo:
        return Referencia(propio[0], propio[1], propio[2], Ambito.UNIDAD)
    general = artefacto["generales"].get(item_id)
    if general and general[2] >= minimo:
        return Referencia(general[0], general[1], general[2], Ambito.GENERAL)
    return None


def variables(linea: LineaPedido, ref: Referencia) -> list[float]:
    monto = max(float(linea.monto), 0.01)
    return [
        math.log(linea.cantidad / ref.promedio_cantidad),
        math.log(monto / max(ref.promedio_monto, 0.01)),
        math.log1p(linea.cantidad),
    ]


def entrenar(
    lineas: list[LineaPedido], parametros: Parametros, ahora: datetime | None = None
) -> dict:
    """Entrena y devuelve el artefacto de data-model.md §3 (sin guardarlo)."""
    if len(lineas) < parametros.minimo_lineas:
        raise HistorialInsuficiente(len(lineas), parametros.minimo_lineas)
    promedios, generales = calcular_promedios(lineas)
    artefacto = {
        "formato": FORMATO,
        "sklearn": sklearn.__version__,
        "promedios": promedios,
        "generales": generales,
        "parametros": {
            "factor_minimo": parametros.factor_minimo,
            "minimo_pedidos_unidad": parametros.minimo_pedidos_unidad,
            "minimo_lineas": parametros.minimo_lineas,
        },
    }
    filas = []
    for linea in lineas:
        ref = referencia_para(artefacto, linea.unidad_id, linea.item_id)
        if ref is not None:
            filas.append(variables(linea, ref))
    modelo = IsolationForest(
        n_estimators=ESTIMADORES, contamination=CONTAMINACION, random_state=SEMILLA
    )
    modelo.fit(np.array(filas))
    momento = (ahora or datetime.now(UTC)).replace(microsecond=0)
    artefacto.update(
        modelo=modelo,
        entrenado_en=momento,
        lineas=len(lineas),
        version=f"{momento.strftime('%Y-%m-%dT%H:%M:%SZ')}-n{len(lineas)}",
    )
    return artefacto
