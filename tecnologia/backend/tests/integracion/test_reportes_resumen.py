"""T017 de 006 — Resumen de solicitudes por usuario (HU15, RF14) sobre PostgreSQL."""

from decimal import Decimal

from app.core.config import obtener_configuracion
from tests.integracion.apoyo import (
    FIRMANTES_MG,
    MATERIAL_GUERRA,
    URL,
    crear_aprobada,
    crear_en_transito,
    crear_enviada,
    cuerpo,
    firmar,
    firmar_hasta,
)

RESUMEN = "/api/v1/reportes/resumen"


def resumen(cliente, login, usuario):
    respuesta = cliente.get(RESUMEN, headers=login(usuario))
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_cuenta_todas_las_visibles_aunque_pasen_de_una_pagina(cliente, login):
    ids = [crear_enviada(cliente, login) for _ in range(25)]
    for rid in ids[:3]:
        assert firmar(cliente, login, rid, "cmdte.bim11").status_code == 201
    rechazo = firmar(cliente, login, ids[3], "cmdte.bim11", "RECHAZAR", "Falta sustento")
    assert rechazo.status_code == 201, rechazo.text

    r = resumen(cliente, login, "cmdte.bim11")
    # La bandeja muestra 20 por página; el resumen cuenta las 25.
    pagina = cliente.get(URL, headers=login("cmdte.bim11")).json()
    assert len(pagina["items"]) == 20
    assert r["estado_de_mi_nivel"] == "PENDIENTE_VB_UNIDAD"
    assert r["esperan_mi_firma"] == 21
    assert (r["firmadas"], r["rechazadas"], r["respondidas"]) == (3, 1, 4)
    assert r["totales_por_estado"] == {
        "PENDIENTE_VB_UNIDAD": 21,
        "PENDIENTE_CONFORMIDAD": 3,
        "RECHAZADA": 1,
    }
    assert r["total"] == 25
    assert r["totales_por_estado"] == pagina["totales_por_estado"]


def test_cada_division_ve_solo_lo_suyo(cliente, login):
    rid = crear_enviada(cliente, login)
    assert firmar(cliente, login, rid, "cmdte.bim11").status_code == 201
    assert resumen(cliente, login, "jlog.1de")["esperan_mi_firma"] == 1
    otra = resumen(cliente, login, "jlog.2de")
    assert otra["esperan_mi_firma"] == 0
    assert otra["total"] == 0


def test_la_aprobacion_automatica_no_cuenta_como_firma_del_jefe_de_almacen(
    cliente, login, monkeypatch
):
    monkeypatch.setattr(obtener_configuracion(), "umbral_aprobacion_automatica", Decimal("500"))
    rid = crear_aprobada(cliente, login, cuerpo(("INT-001", 1)))  # S/ 35.50: bajo riesgo (RN04)
    detalle = cliente.get(f"{URL}/{rid}", headers=login("auditor")).json()
    assert detalle["estado"] == "APROBADA"
    r = resumen(cliente, login, "jalm.sinte")
    assert r["estado_de_mi_nivel"] == "PENDIENTE_APROBACION"
    assert (r["firmadas"], r["rechazadas"]) == (0, 0)


def test_el_oficial_ve_las_actas_que_esperan_su_firma(cliente, login):
    crear_en_transito(cliente, login)
    crear_enviada(cliente, login)
    r = resumen(cliente, login, "oficial.bim11")
    assert r["estado_de_mi_nivel"] == "EN_TRANSITO"
    assert r["esperan_mi_firma"] == 1
    assert r["total"] == 2


def test_el_jefe_cologe_cuenta_sus_firmas_con_el_filtro_de_lo_que_paso_por_el(cliente, login):
    # El filtro del COLOGE usa EXISTS sobre el historial: no debe confundirse con sus propias filas.
    firmadas = []
    for _ in range(2):
        rid = crear_enviada(cliente, login, MATERIAL_GUERRA)
        firmar_hasta(cliente, login, rid, FIRMANTES_MG[:2])
        firmadas.append(rid)
    assert firmar(cliente, login, firmadas[0], "jlog.cologe").status_code == 201
    crear_enviada(cliente, login)  # intendencia: nunca pasa por el COLOGE
    r = resumen(cliente, login, "jlog.cologe")
    assert r["estado_de_mi_nivel"] == "PENDIENTE_AUTORIZACION_COLOGE"
    assert r["esperan_mi_firma"] == 1
    assert (r["firmadas"], r["rechazadas"]) == (1, 0)
    assert r["total"] == 2
    pagina = cliente.get(URL, headers=login("jlog.cologe")).json()
    assert r["totales_por_estado"] == pagina["totales_por_estado"]


def test_roles_sin_resumen_reciben_403_y_sin_sesion_401(cliente, login):
    for usuario in ("almacenero.sinte", "auditor", "admin"):
        assert cliente.get(RESUMEN, headers=login(usuario)).status_code == 403, usuario
    assert cliente.get(RESUMEN).status_code == 401
