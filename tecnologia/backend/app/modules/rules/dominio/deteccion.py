"""Detector de pedidos inusuales: entidades y motivo en lenguaje claro (007; HU16, RF15, ADR-014).

Todo lo de este archivo es puro (sin modelo, sin base de datos): el modelo decide *si* una línea es
rara; ``explicar`` decide si hay un motivo numérico que mostrar y lo redacta (FR-004, FR-006).
Solo se avisa hacia arriba: pedir menos de lo habitual no es un riesgo para el almacén.
"""

import uuid
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum


class Ambito(StrEnum):
    """Contra qué promedio se compara (FR-006)."""

    UNIDAD = "UNIDAD"
    GENERAL = "GENERAL"


class Variable(StrEnum):
    CANTIDAD = "CANTIDAD"
    MONTO = "MONTO"


@dataclass(frozen=True)
class LineaPedido:
    unidad_id: uuid.UUID
    item_id: uuid.UUID
    cantidad: int
    monto: Decimal


@dataclass(frozen=True)
class Referencia:
    """Promedios de referencia de una unidad (o de todas) para un ítem."""

    promedio_cantidad: float
    promedio_monto: float
    n: int
    ambito: Ambito


@dataclass(frozen=True)
class Motivo:
    item_id: uuid.UUID
    variable: Variable
    factor: Decimal
    promedio: Decimal
    pedido: Decimal
    referencia: Ambito
    texto: str


@dataclass(frozen=True)
class EvaluacionInusual:
    """Resultado de evaluar una solicitud; sin motivos es "evaluada, sin avisos"."""

    modelo_version: str
    motivos: list[Motivo] = field(default_factory=list)

    @property
    def hay_aviso(self) -> bool:
        return bool(self.motivos)


def _numero(valor: Decimal, decimales: int = 0) -> str:
    """Número en formato es-PE: coma decimal y espacio fino como separador de miles."""
    cuantizado = valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    entero, _, fraccion = f"{cuantizado:,.{decimales}f}".partition(".")
    entero = entero.replace(",", " ")
    return f"{entero},{fraccion}" if fraccion else entero


def formato_factor(factor: Decimal) -> str:
    """ "10" si es ≥ 10; "3,5" si es menor (contracts/detalle-aviso.md)."""
    return _numero(factor, 0) if factor >= 10 else _numero(factor, 1).replace(",0", "")


def _texto(variable: Variable, ambito: Ambito, factor: Decimal, prom: Decimal, ped: Decimal) -> str:
    quien = "su unidad" if ambito is Ambito.UNIDAD else "todas las unidades"
    f = formato_factor(factor)
    if variable is Variable.CANTIDAD:
        return (
            f"Pide {f} veces más que el promedio de {quien} para este ítem "
            f"(promedio: {_numero(prom)}; pedido: {_numero(ped)})."
        )
    return (
        f"El monto es {f} veces el promedio de {quien} para este ítem "
        f"(promedio: S/ {_numero(prom, 2)}; pedido: S/ {_numero(ped, 2)})."
    )


def explicar(linea: LineaPedido, referencia: Referencia, factor_minimo: float) -> Motivo | None:
    """Motivo numérico de una línea marcada, o ``None`` si no supera ``factor_minimo`` hacia arriba.

    Se elige la variable con mayor proporción; a igual proporción (mismo precio), la cantidad, que
    es la que entiende cualquier firmante.
    """
    candidatos: list[tuple[float, Variable, float, float]] = []
    if referencia.promedio_cantidad > 0:
        candidatos.append(
            (
                linea.cantidad / referencia.promedio_cantidad,
                Variable.CANTIDAD,
                referencia.promedio_cantidad,
                float(linea.cantidad),
            )
        )
    if referencia.promedio_monto > 0:
        candidatos.append(
            (
                float(linea.monto) / referencia.promedio_monto,
                Variable.MONTO,
                referencia.promedio_monto,
                float(linea.monto),
            )
        )
    if not candidatos:
        return None
    # Mayor proporción primero; con proporciones casi iguales gana la cantidad (orden estable).
    proporcion, variable, promedio, pedido = max(
        candidatos, key=lambda c: (round(c[0], 2), c[1] is Variable.CANTIDAD)
    )
    if proporcion < factor_minimo:
        return None
    factor = Decimal(str(proporcion)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    prom = Decimal(str(promedio))
    ped = Decimal(str(pedido))
    return Motivo(
        item_id=linea.item_id,
        variable=variable,
        factor=factor,
        promedio=prom.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        pedido=ped,
        referencia=referencia.ambito,
        texto=_texto(variable, referencia.ambito, factor, prom, ped),
    )
