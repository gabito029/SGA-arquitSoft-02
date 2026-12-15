"""Aviso de pedido inusual en el detalle de la solicitud (007; T019; US1; FR-001 a FR-008)."""

from sqlalchemy import text

from app.modules.rules import entrenar
from tests.integracion.apoyo import URL, crear_enviada, cuerpo, firmar, historial, item

# BIM-11 pide unas 40 raciones (INT-001) y unos 15 de INT-004 por pedido en el historial.
INUSUAL = cuerpo(("INT-001", 400))
HABITUAL = cuerpo(("INT-001", 40), ("INT-002", 10))
DOS_INUSUALES = cuerpo(("INT-001", 400), ("INT-004", 150), ("INT-002", 10))


def detalle(cliente, login, rid: str, usuario: str) -> dict:
    respuesta = cliente.get(f"{URL}/{rid}", headers=login(usuario))
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_el_comandante_ve_el_aviso_con_el_motivo(cliente, login, modelo_detector):
    rid = crear_enviada(cliente, login, INUSUAL)
    aviso = detalle(cliente, login, rid, "cmdte.bim11")["aviso_inusual"]
    assert aviso is not None
    assert aviso["mensaje"].startswith("Esta solicitud pide cantidades inusuales en 1 ítem.")
    (linea,) = aviso["items"]
    assert linea["item_id"] == item("INT-001")
    assert linea["codigo"] == "INT-001"
    assert linea["variable"] == "CANTIDAD"
    assert linea["referencia"] == "UNIDAD"
    assert linea["pedido"] == "400"
    assert float(linea["factor"]) >= 5
    assert linea["motivo"].startswith("Pide ")
    assert "veces más que el promedio de su unidad para este ítem" in linea["motivo"]


def test_el_oficial_que_pide_nunca_ve_el_aviso(cliente, login, modelo_detector):
    rid = crear_enviada(cliente, login, INUSUAL)
    assert detalle(cliente, login, rid, "oficial.bim11")["aviso_inusual"] is None
    # Pero quedó evaluada y marcada para los demás.
    assert detalle(cliente, login, rid, "auditor")["aviso_inusual"] is not None


def test_un_envio_habitual_no_tiene_aviso_pero_queda_evaluado(
    cliente, login, motor, modelo_detector
):
    rid = crear_enviada(cliente, login, HABITUAL)
    assert detalle(cliente, login, rid, "cmdte.bim11")["aviso_inusual"] is None
    with motor.connect() as conexion:
        filas = conexion.execute(
            text("SELECT item_id FROM aviso_inusual WHERE requerimiento_id = :id"), {"id": rid}
        ).all()
    assert [f.item_id for f in filas] == [None]  # fila de cabecera "evaluada, sin avisos"


def test_dos_items_inusuales(cliente, login, modelo_detector):
    rid = crear_enviada(cliente, login, DOS_INUSUALES)
    aviso = detalle(cliente, login, rid, "cmdte.bim11")["aviso_inusual"]
    assert {i["codigo"] for i in aviso["items"]} == {"INT-001", "INT-004"}
    assert "en 2 ítems" in aviso["mensaje"]


def test_el_aviso_no_cambia_al_reentrenar(cliente, login, modelo_detector):
    rid = crear_enviada(cliente, login, INUSUAL)
    antes = detalle(cliente, login, rid, "cmdte.bim11")["aviso_inusual"]
    assert entrenar.ejecutar() == 0
    assert detalle(cliente, login, rid, "cmdte.bim11")["aviso_inusual"] == antes


def test_un_borrador_no_se_evalua(cliente, login, motor, modelo_detector):
    creado = cliente.post(URL, json=INUSUAL, headers=login("oficial.bim11"))
    assert creado.status_code == 201
    with motor.connect() as conexion:
        filas = conexion.execute(
            text("SELECT count(*) FROM aviso_inusual WHERE requerimiento_id = :id"),
            {"id": creado.json()["id"]},
        ).scalar_one()
    assert filas == 0


def test_solo_informa_firmar_y_rechazar_funcionan_igual(cliente, login, motor, modelo_detector):
    """FR-005: el aviso no cambia acciones, estados, historial ni el resultado de firmar."""
    marcada = crear_enviada(cliente, login, INUSUAL)
    vista = detalle(cliente, login, marcada, "cmdte.bim11")
    assert vista["aviso_inusual"] is not None
    assert vista["estado"] == "PENDIENTE_VB_UNIDAD"
    assert "FIRMAR" in vista["acciones_disponibles"]

    assert firmar(cliente, login, marcada, "cmdte.bim11").status_code == 201
    assert detalle(cliente, login, marcada, "cmdte.bim11")["estado"] == "PENDIENTE_CONFORMIDAD"

    rechazada = crear_enviada(cliente, login, INUSUAL)
    respuesta = firmar(
        cliente, login, rechazada, "cmdte.bim11", "RECHAZAR", "Cantidad fuera de lo habitual"
    )
    assert respuesta.status_code == 201
    assert detalle(cliente, login, rechazada, "cmdte.bim11")["estado"] == "RECHAZADA"
    # El historial no menciona al detector: solo crear, enviar y firmar.
    acciones = [h["accion"] for h in historial(motor, marcada)]
    assert not any("AVISO" in a or "INUSUAL" in a for a in acciones), acciones
