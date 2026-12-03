"""T007 de 005 — HU04: autorización del COLOGE (FR-001 a FR-007; RN03, RC09) por la API."""

from decimal import Decimal

import pytest

from app.core.config import obtener_configuracion
from tests.integracion.apoyo import (
    FIRMANTES_MG,
    MATERIAL_GUERRA,
    URL,
    crear_enviada,
    cuerpo,
    despachar,
    firmar,
    firmar_hasta,
)


@pytest.fixture
def en_cologe(cliente, login) -> str:
    """Material de guerra con la conformidad de la Gran Unidad."""
    rid = crear_enviada(cliente, login, MATERIAL_GUERRA)
    firmar_hasta(cliente, login, rid, FIRMANTES_MG[:2])
    return rid


def estado(cliente, login, rid: str) -> str:
    return cliente.get(f"{URL}/{rid}", headers=login("oficial.bim11")).json()["estado"]


def test_flujo_de_material_de_guerra_con_cuatro_firmas(cliente, login, en_cologe):
    assert estado(cliente, login, en_cologe) == "PENDIENTE_AUTORIZACION_COLOGE"
    detalle = cliente.get(f"{URL}/{en_cologe}", headers=login("jlog.cologe")).json()
    assert detalle["acciones_disponibles"] == ["FIRMAR", "RECHAZAR"]

    autorizada = firmar(cliente, login, en_cologe, "jlog.cologe")
    assert autorizada.status_code == 201, autorizada.text
    assert autorizada.json()["estado"] == "PENDIENTE_APROBACION"
    assert autorizada.json()["acciones_disponibles"] == []

    firmar_hasta(cliente, login, en_cologe, FIRMANTES_MG[3:])
    assert estado(cliente, login, en_cologe) == "APROBADA"
    despacho = despachar(cliente, login, en_cologe, {"MG-001": 2}, "almacenero.smge")
    assert despacho.json()["estado"] == "EN_TRANSITO"

    verificacion = cliente.get(f"{URL}/{en_cologe}/verificacion", headers=login("auditor")).json()
    assert verificacion["resultado"] == "INTEGRA"
    assert [f["nivel"] for f in verificacion["firmas"]] == [
        "VB_UNIDAD",
        "CONFORMIDAD_GU",
        "AUTORIZACION_COLOGE",
        "APROBACION_ALMACEN",
    ]


def test_el_documento_y_el_pdf_llevan_el_sello_del_cologe(cliente, login, en_cologe):
    firmar_hasta(cliente, login, en_cologe, FIRMANTES_MG[2:])
    auth = login("jlog.cologe")
    sellos = cliente.get(f"{URL}/{en_cologe}/documento", headers=auth).json()["sellos"]
    assert len(sellos) == 4
    sello = sellos[2]
    assert (sello["nivel"], sello["rol"]) == ("AUTORIZACION_COLOGE", "JEFE_LOGISTICA_COLOGE")
    assert sello["organo"]["codigo"] == "COLOGE"
    assert sello["metodo"] == sellos[0]["metodo"]  # el mismo mecanismo Ed25519

    pdf = cliente.get(f"{URL}/{en_cologe}/documento.pdf", headers=auth).content
    alterado = bytearray(pdf)
    alterado[len(alterado) // 2] ^= 1
    for contenido, esperado in ((pdf, "AUTENTICO"), (bytes(alterado), "ALTERADO")):
        respuesta = cliente.post(
            "/api/v1/documentos/verificacion",
            content=contenido,
            headers={**auth, "Content-Type": "application/pdf"},
        )
        assert respuesta.json()["resultado"] == esperado


def test_intendencia_en_el_umbral_alto_va_al_cologe(cliente, login, monkeypatch):
    monkeypatch.setattr(obtener_configuracion(), "umbral_monto_alto", Decimal("1800.00"))
    en_umbral = crear_enviada(cliente, login, cuerpo(("INT-002", 10)))  # 1 800.00, justo el umbral
    debajo = crear_enviada(cliente, login, cuerpo(("INT-002", 9)))  # 1 620.00
    for rid in (en_umbral, debajo):
        firmar_hasta(cliente, login, rid, FIRMANTES_MG[:2])
    assert estado(cliente, login, en_umbral) == "PENDIENTE_AUTORIZACION_COLOGE"
    assert estado(cliente, login, debajo) == "PENDIENTE_APROBACION"


def test_el_cologe_rechaza_solo_con_motivo(cliente, login, en_cologe):
    assert firmar(cliente, login, en_cologe, "jlog.cologe", "RECHAZAR").status_code == 422
    assert estado(cliente, login, en_cologe) == "PENDIENTE_AUTORIZACION_COLOGE"
    motivo = "Fuera de la dotación asignada"
    rechazo = firmar(cliente, login, en_cologe, "jlog.cologe", "RECHAZAR", motivo)
    assert rechazo.status_code == 201, rechazo.text
    assert rechazo.json()["estado"] == "RECHAZADA"
    auth = login("jlog.cologe")
    linea = cliente.get(f"{URL}/{en_cologe}/historial", headers=auth).json()
    assert (linea[-1]["accion"], linea[-1]["motivo"]) == ("RECHAZAR", motivo)
    assert linea[-1]["organo"]["codigo"] == "COLOGE"


def test_ningun_otro_nivel_firma_por_el_cologe(cliente, login, en_cologe):
    assert firmar(cliente, login, en_cologe, "jalm.smge").status_code == 404  # no llegó al almacén
    assert firmar(cliente, login, en_cologe, "jlog.1de").json()["codigo"] == "NIVEL_YA_FIRMADO"
    assert firmar(cliente, login, en_cologe, "auditor").status_code == 403
    assert estado(cliente, login, en_cologe) == "PENDIENTE_AUTORIZACION_COLOGE"
    assert firmar(cliente, login, en_cologe, "jlog.cologe").status_code == 201
    repetida = firmar(cliente, login, en_cologe, "jlog.cologe")
    assert (repetida.status_code, repetida.json()["codigo"]) == (409, "NIVEL_YA_FIRMADO")


def test_el_cologe_solo_ve_lo_que_llego_a_su_nivel(cliente, login, en_cologe):
    auth = login("jlog.cologe")
    otra = crear_enviada(cliente, login, MATERIAL_GUERRA)  # aún en el visto bueno
    normal = crear_enviada(cliente, login)  # nunca pasa por el COLOGE
    firmar_hasta(cliente, login, normal, ("cmdte.bim11", "jlog.1de"))
    for rid in (otra, normal):
        assert cliente.get(f"{URL}/{rid}", headers=auth).status_code == 404
        assert firmar(cliente, login, rid, "jlog.cologe").status_code == 404
    bandeja = cliente.get(URL, headers=auth).json()
    assert [r["id"] for r in bandeja["items"]] == [en_cologe]
    assert bandeja["totales_por_estado"] == {"PENDIENTE_AUTORIZACION_COLOGE": 1}

    firmar_hasta(cliente, login, en_cologe, FIRMANTES_MG[2:])
    assert cliente.get(URL, headers=auth).json()["totales_por_estado"] == {"APROBADA": 1}
