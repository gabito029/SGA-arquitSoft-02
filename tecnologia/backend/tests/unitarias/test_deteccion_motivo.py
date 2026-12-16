"""Motivo en lenguaje claro del detector de pedidos inusuales (007; FR-004, FR-006)."""

import uuid
from decimal import Decimal

import pytest

from app.modules.rules.dominio.deteccion import (
    Ambito,
    LineaPedido,
    Referencia,
    Variable,
    explicar,
    formato_factor,
)

UNIDAD = uuid.uuid4()
ITEM = uuid.uuid4()


def linea(cantidad: int, valor: str = "35.50") -> LineaPedido:
    return LineaPedido(UNIDAD, ITEM, cantidad, Decimal(valor) * cantidad)


def ref(cantidad: float, valor: float = 35.5, ambito: Ambito = Ambito.UNIDAD) -> Referencia:
    return Referencia(cantidad, cantidad * valor, 8, ambito)


def test_diez_veces_el_promedio_de_su_unidad():
    motivo = explicar(linea(400), ref(40), 3)
    assert motivo is not None
    assert motivo.variable is Variable.CANTIDAD
    assert motivo.factor == Decimal("10.00")
    assert motivo.referencia is Ambito.UNIDAD
    assert motivo.texto == (
        "Pide 10 veces más que el promedio de su unidad para este ítem (promedio: 40; pedido: 400)."
    )


def test_con_la_referencia_general_lo_dice():
    motivo = explicar(linea(200), ref(40, ambito=Ambito.GENERAL), 3)
    assert motivo is not None
    assert "promedio de todas las unidades" in motivo.texto
    assert "Pide 5 veces más" in motivo.texto


def test_si_el_monto_crece_mas_que_la_cantidad_avisa_por_monto():
    # Mismo número de unidades que de costumbre, pero el precio se multiplicó (ítem caro).
    pedido = LineaPedido(UNIDAD, ITEM, 10, Decimal("12000.00"))
    motivo = explicar(pedido, Referencia(9, 2500, 8, Ambito.UNIDAD), 3)
    assert motivo is not None
    assert motivo.variable is Variable.MONTO
    assert motivo.texto.startswith("El monto es 4,8 veces el promedio de su unidad")
    assert "S/ 2 500,00" in motivo.texto and "S/ 12 000,00" in motivo.texto


def test_bajo_el_factor_minimo_no_hay_motivo():
    assert explicar(linea(110), ref(40), 3) is None  # 2,75 veces


def test_justo_en_el_factor_minimo_si_hay_motivo():
    motivo = explicar(linea(120), ref(40), 3)
    assert motivo is not None and motivo.texto.startswith("Pide 3 veces más")


def test_pedir_menos_de_lo_habitual_nunca_avisa():
    assert explicar(linea(2), ref(40), 3) is None


def test_sin_promedios_no_hay_motivo():
    assert explicar(linea(10), Referencia(0, 0, 0, Ambito.GENERAL), 3) is None


@pytest.mark.parametrize(
    ("factor", "texto"),
    [("3.00", "3"), ("3.46", "3,5"), ("9.94", "9,9"), ("10.00", "10"), ("12.6", "13")],
)
def test_formato_del_factor_es_pe(factor, texto):
    assert formato_factor(Decimal(factor)) == texto
