"""T023 de 006 — Gestión de ítems del administrador (HU11, RF10) sobre PostgreSQL."""

from sqlalchemy import text

from tests.integracion.apoyo import URL, crear_enviada, cuerpo, item

ITEMS = "/api/v1/catalogo/items"
NUEVO = {
    "codigo": "INT-011",
    "nombre": "Linterna táctica",
    "categoria": "INTENDENCIA",
    "unidad_medida": "unidad",
    "valor_unitario": "95.00",
}


def codigos(cliente, cabeceras, **params):
    return [i["codigo"] for i in cliente.get(ITEMS, headers=cabeceras, params=params).json()]


def test_registrar_lista_el_item_al_instante_y_rechaza_duplicados(cliente, login, motor):
    admin, oficial = login("admin"), login("oficial.bim11")
    assert "INT-011" not in codigos(cliente, oficial)  # deja el catálogo en la caché

    creado = cliente.post(ITEMS, json=NUEVO, headers=admin)
    assert creado.status_code == 201, creado.text
    assert creado.json()["activo"] is True
    assert "INT-011" in codigos(cliente, oficial)  # la caché se invalidó

    repetido = cliente.post(ITEMS, json=NUEVO, headers=admin)
    assert repetido.status_code == 409
    assert repetido.json()["codigo"] == "CODIGO_DUPLICADO"

    with motor.connect() as conexion:
        eventos = conexion.scalars(
            text("SELECT tipo_evento FROM registro_auditoria WHERE entidad = 'item'")
        ).all()
    assert eventos == ["CATALOGO.ITEM_REGISTRAR"]


def test_valores_invalidos_responden_422(cliente, login):
    admin = login("admin")
    for cambio in ({"valor_unitario": "-1"}, {"categoria": "OTRA"}, {"codigo": "x"}):
        respuesta = cliente.post(ITEMS, json={**NUEVO, **cambio}, headers=admin)
        assert respuesta.status_code == 422, cambio


def test_editar_cambia_nombre_y_valor_pero_no_codigo_ni_categoria(cliente, login):
    admin = login("admin")
    iid = item("INT-001")
    editado = cliente.patch(
        f"{ITEMS}/{iid}", json={"nombre": "Ración de campaña tipo B"}, headers=admin
    )
    assert editado.status_code == 200, editado.text
    assert editado.json()["nombre"] == "Ración de campaña tipo B"

    for prohibido in ({"codigo": "INT-999"}, {"categoria": "MATERIAL_GUERRA"}):
        respuesta = cliente.patch(f"{ITEMS}/{iid}", json=prohibido, headers=admin)
        assert respuesta.status_code == 422
        assert respuesta.json()["codigo"] == "CAMPO_NO_EDITABLE"


def test_desactivar_lo_quita_del_catalogo_y_no_afecta_lo_pasado(cliente, login):
    admin, oficial = login("admin"), login("oficial.bim11")
    rid = crear_enviada(cliente, login)  # usa INT-001 e INT-002
    iid = item("INT-002")

    respuesta = cliente.post(f"{ITEMS}/{iid}/desactivar", headers=admin)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["activo"] is False
    assert "INT-002" not in codigos(cliente, oficial)
    assert "INT-002" in codigos(cliente, admin, incluir_inactivos="true")
    assert "INT-002" not in codigos(cliente, oficial, incluir_inactivos="true")

    pasada = cliente.get(f"{URL}/{rid}", headers=oficial).json()
    assert "INT-002" in [i["item"]["codigo"] for i in pasada["items"]]

    nueva = cliente.post(URL, json=cuerpo(("INT-002", 1)), headers=oficial)
    assert nueva.status_code == 422

    otra_vez = cliente.post(f"{ITEMS}/{iid}/desactivar", headers=admin)
    assert otra_vez.status_code == 409
    assert otra_vez.json()["codigo"] == "ITEM_INACTIVO"


def test_solo_el_administrador_gestiona_items(cliente, login):
    iid = item("INT-001")
    for usuario in ("oficial.bim11", "jalm.sinte", "almacenero.sinte", "auditor"):
        cabeceras = login(usuario)
        assert cliente.post(ITEMS, json=NUEVO, headers=cabeceras).status_code == 403
        editar = cliente.patch(f"{ITEMS}/{iid}", json={"nombre": "X"}, headers=cabeceras)
        assert editar.status_code == 403
        assert cliente.post(f"{ITEMS}/{iid}/desactivar", headers=cabeceras).status_code == 403
    assert cliente.post(ITEMS, json=NUEVO).status_code == 401
