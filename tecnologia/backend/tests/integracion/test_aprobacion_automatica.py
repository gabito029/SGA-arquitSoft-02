"""T013 y T017 de 005 — HU06: aprobación automática de bajo riesgo (FR-008 a FR-010; RN04)."""

from decimal import Decimal

import pytest
from sqlalchemy import text

from app.core.config import obtener_configuracion
from tests.integracion.apoyo import (
    URL,
    crear_enviada,
    cuerpo,
    despachar,
    firmar,
    firmar_hasta,
    historial,
)

BAJO_RIESGO = cuerpo(("INT-001", 1))  # S/ 35.50


@pytest.fixture(autouse=True)
def umbral_500(monkeypatch):
    """No depende del .env de quien ejecuta las pruebas."""
    monkeypatch.setattr(obtener_configuracion(), "umbral_aprobacion_automatica", Decimal("500"))


def con_conformidad(cliente, login, datos: dict) -> tuple[str, str]:
    rid = crear_enviada(cliente, login, datos)
    firmar_hasta(cliente, login, rid, ("cmdte.bim11",))
    respuesta = firmar(cliente, login, rid, "jlog.1de")
    assert respuesta.status_code == 201, respuesta.text
    return rid, respuesta.json()["estado"]


def test_bajo_riesgo_queda_aprobada_sin_firma_del_almacen(cliente, login, motor):
    rid, estado = con_conformidad(cliente, login, BAJO_RIESGO)
    assert estado == "APROBADA"

    firmas = cliente.get(f"{URL}/{rid}/firmas", headers=login("auditor")).json()
    assert [f["nivel"] for f in firmas] == ["VB_UNIDAD", "CONFORMIDAD_GU"]

    conformidad, automatica = historial(motor, rid)[-2:]
    assert (conformidad["accion"], conformidad["estado_nuevo"]) == ("FIRMAR", "APROBADA")
    assert automatica["accion"] == "APROBACION_AUTOMATICA"
    assert automatica["estado_nuevo"] == "APROBADA"
    for parte in ("RN04", "S/ 35.50", "S/ 500.00", "Sin firma de persona"):
        assert parte in automatica["motivo"]

    with motor.connect() as conexion:
        datos = conexion.scalar(
            text(
                "SELECT datos FROM registro_auditoria WHERE entidad_id = :id "
                "AND tipo_evento = 'REQUERIMIENTO.APROBACION_AUTOMATICA'"
            ),
            {"id": rid},
        )
    assert datos["regla"] == "RN04"
    assert datos["firma_de_persona"] is False

    despacho = despachar(cliente, login, rid, {"INT-001": 1})
    assert despacho.json()["estado"] == "EN_TRANSITO"


def test_el_jefe_de_almacen_ya_no_tiene_que_firmar(cliente, login):
    rid, _ = con_conformidad(cliente, login, BAJO_RIESGO)
    detalle = cliente.get(f"{URL}/{rid}", headers=login("jalm.sinte")).json()
    assert detalle["acciones_disponibles"] == []
    assert firmar(cliente, login, rid, "jalm.sinte").status_code == 409


def test_sobre_el_umbral_espera_al_jefe_de_almacen(cliente, login, motor):
    rid, estado = con_conformidad(cliente, login, cuerpo(("INT-002", 3)))  # S/ 540.00
    assert estado == "PENDIENTE_APROBACION"
    assert "APROBACION_AUTOMATICA" not in [h["accion"] for h in historial(motor, rid)]


def test_el_material_de_guerra_nunca_se_aprueba_automaticamente(cliente, login, monkeypatch):
    monkeypatch.setattr(obtener_configuracion(), "umbral_aprobacion_automatica", Decimal("99999"))
    _, estado = con_conformidad(cliente, login, cuerpo(("MG-003", 1)))
    assert estado == "PENDIENTE_AUTORIZACION_COLOGE"


def test_el_umbral_se_cambia_en_la_configuracion(cliente, login, monkeypatch):
    configuracion = obtener_configuracion()
    monkeypatch.setattr(configuracion, "umbral_aprobacion_automatica", Decimal("35.49"))
    assert con_conformidad(cliente, login, BAJO_RIESGO)[1] == "PENDIENTE_APROBACION"
    monkeypatch.setattr(configuracion, "umbral_aprobacion_automatica", Decimal("35.50"))
    assert con_conformidad(cliente, login, BAJO_RIESGO)[1] == "APROBADA"


def test_el_rechazo_en_la_conformidad_no_evalua_las_reglas(cliente, login, motor):
    rid = crear_enviada(cliente, login, BAJO_RIESGO)
    firmar_hasta(cliente, login, rid, ("cmdte.bim11",))
    firmar(cliente, login, rid, "jlog.1de", "RECHAZAR", "No corresponde")
    assert historial(motor, rid)[-1]["estado_nuevo"] == "RECHAZADA"
