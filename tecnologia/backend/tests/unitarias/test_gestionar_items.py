"""T022 de 006 — Validación de la gestión de ítems (data-model.md §4)."""

import uuid
from decimal import Decimal

import pytest

from app.core.errores import Validacion
from app.modules.catalog.aplicacion.gestionar_items import (
    Administrador,
    DatosItem,
    GestionarItems,
)
from app.modules.catalog.dominio.errores import (
    CampoNoEditable,
    CodigoDuplicado,
    ItemInactivo,
    ItemNoEncontrado,
)
from app.modules.catalog.dominio.tipos import Categoria

ADMIN = Administrador(id=uuid.uuid4(), rol="ADMINISTRADOR", organo_id=uuid.uuid4())


class Items:
    def __init__(self):
        self.guardados = {}

    def obtener_para_actualizar(self, item_id):
        return self.guardados.get(item_id)

    def existe_codigo(self, codigo):
        return any(i.codigo == codigo for i in self.guardados.values())

    def guardar(self, item):
        self.guardados[item.id] = item


class Auditoria:
    def __init__(self):
        self.eventos = []

    def registrar(self, evento):
        self.eventos.append(evento)
        return "huella"


def _caso():
    items, auditoria = Items(), Auditoria()
    return GestionarItems(items, auditoria), items, auditoria


def _datos(**cambios):
    base = {
        "codigo": "INT-011",
        "nombre": "Linterna táctica",
        "categoria": Categoria.INTENDENCIA,
        "unidad_medida": "unidad",
        "valor_unitario": Decimal("95.00"),
    }
    return DatosItem(**{**base, **cambios})


def test_registra_activo_y_audita():
    caso, items, auditoria = _caso()
    item = caso.registrar(ADMIN, _datos(codigo=" int-011 "))
    assert item.codigo == "INT-011"
    assert item.activo
    assert auditoria.eventos[0].tipo_evento == "CATALOGO.ITEM_REGISTRAR"
    assert auditoria.eventos[0].datos["valor_unitario"] == "95.00"


def test_codigo_duplicado():
    caso, _, _ = _caso()
    caso.registrar(ADMIN, _datos())
    with pytest.raises(CodigoDuplicado):
        caso.registrar(ADMIN, _datos(nombre="Otra linterna"))


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"codigo": "X"}, "codigo"),
        ({"codigo": "INT 011"}, "codigo"),
        ({"codigo": "A" * 21}, "codigo"),
        ({"nombre": "ab"}, "nombre"),
        ({"nombre": "x" * 121}, "nombre"),
        ({"unidad_medida": ""}, "unidad_medida"),
        ({"unidad_medida": "u" * 21}, "unidad_medida"),
        ({"valor_unitario": Decimal("-1")}, "valor_unitario"),
        ({"valor_unitario": Decimal("1.234")}, "valor_unitario"),
    ],
)
def test_valida_cada_campo(cambios, campo):
    caso, _, _ = _caso()
    with pytest.raises(Validacion) as error:
        caso.registrar(ADMIN, _datos(**cambios))
    assert [d.campo for d in error.value.detalles] == [campo]


def test_edita_solo_campos_permitidos():
    caso, _, auditoria = _caso()
    item = caso.registrar(ADMIN, _datos())
    nuevo = caso.editar(ADMIN, item.id, {"nombre": "Linterna LED", "valor_unitario": "99.5"})
    assert (nuevo.nombre, nuevo.valor_unitario, nuevo.codigo) == (
        "Linterna LED",
        Decimal("99.5"),
        "INT-011",
    )
    assert auditoria.eventos[-1].tipo_evento == "CATALOGO.ITEM_EDITAR"
    assert auditoria.eventos[-1].datos["valor_unitario"] == "99.50"
    for prohibido in ({"codigo": "INT-099"}, {"categoria": "MATERIAL_GUERRA"}):
        with pytest.raises(CampoNoEditable):
            caso.editar(ADMIN, item.id, prohibido)


def test_desactiva_una_vez_y_no_edita_inactivos():
    caso, _, auditoria = _caso()
    item = caso.registrar(ADMIN, _datos())
    assert caso.desactivar(ADMIN, item.id).activo is False
    assert auditoria.eventos[-1].tipo_evento == "CATALOGO.ITEM_DESACTIVAR"
    with pytest.raises(ItemInactivo):
        caso.desactivar(ADMIN, item.id)
    with pytest.raises(ItemInactivo):
        caso.editar(ADMIN, item.id, {"nombre": "Otra"})


def test_item_inexistente():
    caso, _, _ = _caso()
    with pytest.raises(ItemNoEncontrado):
        caso.desactivar(ADMIN, uuid.uuid4())
    with pytest.raises(ItemNoEncontrado):
        caso.editar(ADMIN, uuid.uuid4(), {"nombre": "Algo"})
