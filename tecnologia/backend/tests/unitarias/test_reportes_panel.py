"""T007 de 006 — Regla de alerta y orden de las secciones del panel del almacenero."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.modules.reports.aplicacion.consultar_panel_almacen import ConsultarPanelAlmacen
from app.modules.reports.dominio.puertos import Aprobada, Despacho, Lector, Saldo
from app.modules.reports.dominio.vistas import ItemPanel, Referencia, bajo_umbral

ALMACEN = uuid.uuid4()
ALMACENERO = uuid.uuid4()
AHORA = datetime(2026, 12, 15, 10, tzinfo=UTC)


@pytest.mark.parametrize(
    ("cantidad", "umbral", "alerta"),
    [(9, 10, True), (10, 10, False), (11, 10, False), (0, 0, False), (0, 1, True)],
)
def test_alerta_solo_por_debajo_del_umbral(cantidad, umbral, alerta):
    assert bajo_umbral(cantidad, umbral) is alerta


class Dobles:
    def __init__(self, saldos, aprobadas=(), despachos=()):
        self.items_ = {s.item_id: ItemPanel(s.item_id, c, f"Ítem {c}", "unidad") for c, s in saldos}
        self.saldos_ = [s for _, s in saldos]
        self.aprobadas = list(aprobadas)
        self.despachos = list(despachos)
        self.pedidos_limite = None

    def saldos(self, almacen_id):
        assert almacen_id == ALMACEN
        return self.saldos_

    def por_despachar(self, lector):
        return self.aprobadas

    def despachos_recientes(self, lector, limite):
        self.pedidos_limite = limite
        return self.despachos[:limite]

    def almacen(self, almacen_id):
        return Referencia(almacen_id, "SINTE", "Almacén de Intendencia")

    def items(self, ids):
        return {i: self.items_[i] for i in ids if i in self.items_}

    def nombres(self, ids):
        return {i: "Almacenero de Intendencia" for i in ids}


def _caso(dobles):
    return ConsultarPanelAlmacen(dobles, dobles, dobles, dobles)


def _lector(almacen_id=ALMACEN):
    return Lector(id=ALMACENERO, rol="ALMACENERO", organo_id=uuid.uuid4(), almacen_id=almacen_id)


def _saldo(cantidad, umbral):
    return Saldo(item_id=uuid.uuid4(), cantidad=cantidad, umbral=umbral)


def test_secciones_y_su_orden():
    saldos = [
        ("INT-003", _saldo(100, 10)),
        ("INT-001", _saldo(4, 10)),
        ("INT-002", _saldo(10, 10)),
        ("INT-004", _saldo(1, 20)),
    ]
    despachos = [
        Despacho(uuid.uuid4(), f"REQ-{n}", "BIM-11", ALMACENERO, AHORA - timedelta(hours=n))
        for n in range(12)
    ]
    aprobada = Aprobada(uuid.uuid4(), "REQ-9", "BIM-11", Decimal("10.00"), AHORA)
    panel = _caso(Dobles(saldos, [aprobada], despachos)).ejecutar(_lector())

    assert panel.almacen.codigo == "SINTE"
    assert [li.item.codigo for li in panel.stock] == ["INT-001", "INT-002", "INT-003", "INT-004"]
    # Más crítica primero: 1 − 20 = −19 antes que 4 − 10 = −6; el que iguala el umbral no alerta.
    assert [li.item.codigo for li in panel.alertas] == ["INT-004", "INT-001"]
    assert [p.codigo for p in panel.por_despachar] == ["REQ-9"]
    assert len(panel.despachos_recientes) == 10
    assert panel.despachos_recientes[0].despachado_por == "Almacenero de Intendencia"


def test_almacenero_sin_almacen_recibe_el_panel_vacio():
    panel = _caso(Dobles([])).ejecutar(_lector(almacen_id=None))
    assert panel.almacen is None
    assert panel.stock == panel.alertas == panel.por_despachar == panel.despachos_recientes == []
