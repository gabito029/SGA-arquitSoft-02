"""Historial ficticio de pedidos para el detector de pedidos inusuales (007; research R3).

Determinista (semillas fijas) y realista: cada unidad tiene un tamaño relativo (las grandes piden
más), cada ítem una cantidad base y la cantidad varía alrededor de ``base × tamaño`` con una
lognormal (σ = 0,25). Ocho pedidos por unidad e ítem en los 12 meses anteriores: 448 líneas.

El conjunto de prueba etiquetado sale del mismo generador con **otra semilla**: 200 líneas
normales y 40 inusuales (5 a 15 veces lo habitual). Nunca se guarda ni se usa para entrenar
(aclaración Q4). Solo usa códigos: el monto lo calcula quien conoce el valor de cada ítem.
"""

import math
import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

SEMILLA_HISTORIAL = 2026
SEMILLA_PRUEBA = 4242
PEDIDOS_POR_COMBINACION = 8
SIGMA = 0.25
FECHA_REFERENCIA = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

# Tamaño relativo de cada unidad (BIM-21 es la más grande; BIM-22, la más chica).
UNIDADES: dict[str, float] = {"BIM-11": 1.0, "BIM-12": 0.8, "BIM-21": 1.2, "BIM-22": 0.6}

# Cantidad habitual por pedido de una unidad de tamaño 1,0.
BASES: dict[str, int] = {
    "INT-001": 40,  # raciones
    "INT-002": 10,
    "INT-003": 8,
    "INT-004": 15,
    "INT-005": 4,
    "INT-006": 6,
    "INT-007": 30,
    "INT-008": 5,
    "INT-009": 12,
    "INT-010": 10,
    "MG-001": 4,
    "MG-002": 3,
    "MG-003": 2,
    "MG-004": 2,
}


@dataclass(frozen=True)
class PedidoGenerado:
    unidad: str
    item: str
    cantidad: int
    pedido_en: datetime
    inusual: bool = False


def _cantidad_habitual(rng: random.Random, unidad: str, item: str) -> int:
    media = BASES[item] * UNIDADES[unidad]
    return max(1, round(rng.lognormvariate(math.log(media), SIGMA)))


def generar_historial(semilla: int = SEMILLA_HISTORIAL) -> list[PedidoGenerado]:
    rng = random.Random(semilla)
    pedidos = []
    for unidad in UNIDADES:
        for item in BASES:
            for k in range(PEDIDOS_POR_COMBINACION):
                dias = 365 - k * 45 - rng.randint(0, 20)
                pedidos.append(
                    PedidoGenerado(
                        unidad,
                        item,
                        _cantidad_habitual(rng, unidad, item),
                        FECHA_REFERENCIA - timedelta(days=dias),
                    )
                )
    return pedidos


def generar_conjunto_prueba(
    semilla: int = SEMILLA_PRUEBA, normales: int = 200, inusuales: int = 40
) -> list[PedidoGenerado]:
    rng = random.Random(semilla)
    combinaciones = [(u, i) for u in UNIDADES for i in BASES]
    casos = []
    for n in range(normales + inusuales):
        unidad, item = rng.choice(combinaciones)
        cantidad = _cantidad_habitual(rng, unidad, item)
        es_inusual = n >= normales
        if es_inusual:
            cantidad = max(cantidad + 1, round(cantidad * rng.uniform(5, 15)))
        casos.append(PedidoGenerado(unidad, item, cantidad, FECHA_REFERENCIA, es_inusual))
    rng.shuffle(casos)
    return casos
