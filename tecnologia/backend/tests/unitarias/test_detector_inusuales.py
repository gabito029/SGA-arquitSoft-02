"""Detector de pedidos inusuales sin base de datos (007; T018; FR-001 a FR-006)."""

import uuid
from decimal import Decimal

import pytest

from app.modules.rules.aplicacion.entrenar_modelo import (
    HistorialInsuficiente,
    Parametros,
    entrenar,
)
from app.modules.rules.aplicacion.evaluar_solicitud import evaluar
from app.modules.rules.dominio.deteccion import Ambito, LineaPedido, Variable
from seeds.cargar import ITEMS, id_fijo
from seeds.historial_pedidos import BASES, UNIDADES, generar_historial

VALORES = {codigo: Decimal(valor) for codigo, _, _, _, valor, _ in ITEMS}


def linea(unidad: str, item: str, cantidad: int) -> LineaPedido:
    return LineaPedido(
        id_fijo("organo", unidad), id_fijo("item", item), cantidad, VALORES[item] * cantidad
    )


@pytest.fixture(scope="module")
def artefacto() -> dict:
    return entrenar(
        [linea(p.unidad, p.item, p.cantidad) for p in generar_historial()], Parametros()
    )


def habitual(unidad: str, item: str) -> int:
    return round(BASES[item] * UNIDADES[unidad])


def motivos(artefacto: dict, unidad: str, *lineas: tuple[str, int]):
    return evaluar(
        artefacto, id_fijo("organo", unidad), [linea(unidad, i, n) for i, n in lineas]
    ).motivos


@pytest.mark.parametrize("veces", [5, 10, 15])
def test_marca_pedidos_muy_por_encima_de_lo_habitual(artefacto, veces):
    (motivo,) = motivos(artefacto, "BIM-11", ("INT-001", habitual("BIM-11", "INT-001") * veces))
    assert motivo.variable is Variable.CANTIDAD
    assert motivo.referencia is Ambito.UNIDAD
    assert motivo.factor >= 3
    assert "promedio de su unidad" in motivo.texto


@pytest.mark.parametrize("unidad", list(UNIDADES))
@pytest.mark.parametrize("item", list(BASES))
def test_no_marca_pedidos_habituales(artefacto, unidad, item):
    assert motivos(artefacto, unidad, (item, habitual(unidad, item))) == []


def test_no_marca_pedidos_menores_a_lo_habitual(artefacto):
    assert motivos(artefacto, "BIM-21", ("INT-001", 1), ("INT-007", 2)) == []


def test_solo_marca_la_linea_inusual_de_una_solicitud_mixta(artefacto):
    resultado = motivos(
        artefacto,
        "BIM-12",
        ("INT-001", habitual("BIM-12", "INT-001")),
        ("INT-004", habitual("BIM-12", "INT-004") * 10),
        ("INT-009", habitual("BIM-12", "INT-009") * 8),
    )
    assert {m.item_id for m in resultado} == {
        id_fijo("item", "INT-004"),
        id_fijo("item", "INT-009"),
    }


def test_una_unidad_sin_historial_usa_la_referencia_general(artefacto):
    nueva = uuid.uuid4()
    item = id_fijo("item", "INT-001")
    pedido = LineaPedido(nueva, item, 500, VALORES["INT-001"] * 500)
    (motivo,) = evaluar(artefacto, nueva, [pedido]).motivos
    assert motivo.referencia is Ambito.GENERAL
    assert "todas las unidades" in motivo.texto


def test_un_item_sin_historial_no_se_evalua(artefacto):
    sin_historial = LineaPedido(id_fijo("organo", "BIM-11"), uuid.uuid4(), 9999, Decimal("9999"))
    assert evaluar(artefacto, sin_historial.unidad_id, [sin_historial]).motivos == []


def test_con_poco_historial_no_entrena():
    pocas = [linea(p.unidad, p.item, p.cantidad) for p in generar_historial()[:50]]
    with pytest.raises(HistorialInsuficiente) as error:
        entrenar(pocas, Parametros(minimo_lineas=200))
    assert error.value.lineas == 50


def test_el_entrenamiento_es_determinista():
    lineas = [linea(p.unidad, p.item, p.cantidad) for p in generar_historial()]
    a, b = entrenar(lineas, Parametros()), entrenar(lineas, Parametros())
    prueba = [linea("BIM-22", "MG-001", 9), linea("BIM-11", "INT-003", 80)]
    x = [evaluar(a, p.unidad_id, [p]).motivos for p in prueba]
    y = [evaluar(b, p.unidad_id, [p]).motivos for p in prueba]
    assert x == y
