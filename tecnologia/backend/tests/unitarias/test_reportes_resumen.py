"""T016 de 006 — Mapa rol → estado de su nivel y armado del resumen (HU15)."""

import uuid

import pytest

from app.modules.reports.aplicacion.consultar_resumen import ConsultarResumen
from app.modules.reports.dominio.puertos import Conteos, Lector
from app.modules.reports.dominio.vistas import ResumenSolicitudes


class Requerimientos:
    def __init__(self, conteos):
        self._conteos = conteos

    def conteos(self, lector):
        return self._conteos


def _lector(rol):
    return Lector(id=uuid.uuid4(), rol=rol, organo_id=uuid.uuid4(), almacen_id=None)


@pytest.mark.parametrize(
    ("rol", "estado"),
    [
        ("OFICIAL_LOGISTICA", "EN_TRANSITO"),
        ("COMANDANTE_UNIDAD", "PENDIENTE_VB_UNIDAD"),
        ("JEFE_LOGISTICA_GU", "PENDIENTE_CONFORMIDAD"),
        ("JEFE_LOGISTICA_COLOGE", "PENDIENTE_AUTORIZACION_COLOGE"),
        ("JEFE_ALMACEN", "PENDIENTE_APROBACION"),
    ],
)
def test_cada_rol_firmante_tiene_su_estado(rol, estado):
    conteos = Conteos({estado: 3, "RECHAZADA": 1, "APROBADA": 2}, firmadas=2, rechazadas=1)
    r = ConsultarResumen(Requerimientos(conteos)).ejecutar(_lector(rol))
    assert r.estado_de_mi_nivel == estado
    assert r.esperan_mi_firma == 3
    assert (r.firmadas, r.rechazadas, r.respondidas) == (2, 1, 3)
    assert r.total == 6


def test_sin_solicitudes_en_su_estado_esperan_cero():
    r = ResumenSolicitudes("PENDIENTE_VB_UNIDAD", {"APROBADA": 4}, 0, 0)
    assert r.esperan_mi_firma == 0
    assert r.total == 4


def test_un_rol_sin_nivel_no_espera_firmas():
    r = ResumenSolicitudes(None, {"APROBADA": 4}, 0, 0)
    assert r.esperan_mi_firma == 0
