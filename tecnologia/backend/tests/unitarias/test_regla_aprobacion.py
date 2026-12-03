"""T033: regla RN03; T013 y T017 de 005: regla RN04 y política que combina las dos (ADR-008)."""

from decimal import Decimal

import pytest

from app.modules.catalog.dominio.tipos import Categoria
from app.modules.rules.dominio.regla_aprobacion import (
    CaminoAprobacion,
    PoliticaAprobacion,
    ReglaAutomaticaBajoRiesgo,
    ReglaCologePorCategoriaOMonto,
)

UMBRAL = Decimal("50000.00")
regla = ReglaCologePorCategoriaOMonto(UMBRAL)


def test_intendencia_bajo_el_umbral_no_exige_cologe():
    assert regla.requiere_cologe(Categoria.INTENDENCIA, Decimal("49999.99")) is False


@pytest.mark.parametrize("monto", [Decimal("0"), Decimal("10.00"), Decimal("49999.99")])
def test_material_de_guerra_siempre_exige_cologe(monto):
    assert regla.requiere_cologe(Categoria.MATERIAL_GUERRA, monto) is True


@pytest.mark.parametrize("monto", [UMBRAL, Decimal("50000.01"), Decimal("120000")])
def test_intendencia_en_el_umbral_exacto_o_por_encima_exige_cologe(monto):
    assert regla.requiere_cologe(Categoria.INTENDENCIA, monto) is True


def test_el_umbral_no_puede_ser_negativo():
    with pytest.raises(ValueError):
        ReglaCologePorCategoriaOMonto(Decimal("-1"))
    with pytest.raises(ValueError):
        ReglaAutomaticaBajoRiesgo(Decimal("-1"))


def politica(automatico: str = "500", alto: Decimal = UMBRAL) -> PoliticaAprobacion:
    return PoliticaAprobacion(
        ReglaCologePorCategoriaOMonto(alto), ReglaAutomaticaBajoRiesgo(Decimal(automatico))
    )


@pytest.mark.parametrize(
    ("categoria", "monto", "camino"),
    [
        (Categoria.INTENDENCIA, "0.01", CaminoAprobacion.AUTOMATICA),
        (Categoria.INTENDENCIA, "500.00", CaminoAprobacion.AUTOMATICA),
        (Categoria.INTENDENCIA, "500.01", CaminoAprobacion.ALMACEN),
        (Categoria.INTENDENCIA, "49999.99", CaminoAprobacion.ALMACEN),
        (Categoria.INTENDENCIA, "50000.00", CaminoAprobacion.COLOGE),
        (Categoria.MATERIAL_GUERRA, "1.00", CaminoAprobacion.COLOGE),
    ],
)
def test_la_politica_decide_el_camino(categoria, monto, camino):
    assert politica().decidir(categoria, Decimal(monto)).camino is camino


def test_si_los_umbrales_se_cruzan_manda_el_cologe():
    decision = politica("900", alto=Decimal("800")).decidir(Categoria.INTENDENCIA, Decimal("850"))
    assert decision.camino is CaminoAprobacion.COLOGE


def test_cambiar_el_umbral_cambia_el_camino():
    monto = Decimal("355.00")
    assert politica().decidir(Categoria.INTENDENCIA, monto).camino is CaminoAprobacion.AUTOMATICA
    assert politica("100").decidir(Categoria.INTENDENCIA, monto).camino is CaminoAprobacion.ALMACEN


def test_el_motivo_automatico_explica_la_regla_el_monto_y_el_umbral():
    motivo = politica().decidir(Categoria.INTENDENCIA, Decimal("35.5")).motivo
    for parte in ("RN04", "S/ 35.50", "S/ 500.00", "Sin firma de persona"):
        assert parte in motivo


def test_los_umbrales_tienen_valor_por_defecto(monkeypatch):
    from app.core.config import Configuracion

    monkeypatch.delenv("UMBRAL_MONTO_ALTO", raising=False)
    monkeypatch.delenv("UMBRAL_APROBACION_AUTOMATICA", raising=False)
    configuracion = Configuracion(
        _env_file=None, database_url="postgresql://x", jwt_secreto="x" * 16
    )
    assert configuracion.umbral_monto_alto == Decimal("50000")
    assert configuracion.umbral_aprobacion_automatica == Decimal("500")
