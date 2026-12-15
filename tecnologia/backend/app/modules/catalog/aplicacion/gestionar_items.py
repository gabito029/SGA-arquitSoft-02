"""Gestión de ítems por el administrador (HU11, RF10; incremento 006; data-model.md §4).

Registrar, editar (nombre, unidad de medida y valor) y desactivar. Cada cambio deja un evento de
auditoría en la misma transacción. La caché del catálogo la invalida quien llama, tras el commit.
"""

import re
import uuid
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Protocol

from app.core.errores import DetalleError, Validacion
from app.modules.audit.dominio.cadena import EventoAuditoria
from app.modules.audit.dominio.puertos import RegistroAuditoria
from app.modules.catalog.dominio.entidades import Item
from app.modules.catalog.dominio.errores import (
    CampoNoEditable,
    CodigoDuplicado,
    ItemInactivo,
    ItemNoEncontrado,
)
from app.modules.catalog.dominio.tipos import Categoria

PATRON_CODIGO = re.compile(r"^[A-Z0-9-]{3,20}$")
EDITABLES = {"nombre", "unidad_medida", "valor_unitario"}
NO_EDITABLES = {"codigo", "categoria"}


class EscrituraItems(Protocol):
    def obtener_para_actualizar(self, item_id: uuid.UUID) -> Item | None: ...

    def existe_codigo(self, codigo: str) -> bool: ...

    def guardar(self, item: Item) -> None: ...


@dataclass(frozen=True)
class Administrador:
    id: uuid.UUID
    rol: str
    organo_id: uuid.UUID


@dataclass(frozen=True)
class DatosItem:
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: Decimal


def _validar(campo: str, valor: object) -> str | None:
    """Mensaje de error del campo o None si es válido."""
    if campo == "codigo" and not PATRON_CODIGO.match(str(valor)):
        return "Use de 3 a 20 caracteres: mayúsculas, números y guiones (por ejemplo, INT-011)."
    if campo == "nombre" and not 3 <= len(str(valor).strip()) <= 120:
        return "El nombre debe tener entre 3 y 120 caracteres."
    if campo == "unidad_medida" and not 1 <= len(str(valor).strip()) <= 20:
        return "La unidad de medida debe tener entre 1 y 20 caracteres."
    if campo == "valor_unitario":
        v = Decimal(valor)
        if v < 0 or v != v.quantize(Decimal("0.01")):
            return "El valor debe ser mayor o igual que 0, con 2 decimales como máximo."
    return None


def validar(cambios: dict[str, object]) -> None:
    detalles = [
        DetalleError(campo, mensaje)
        for campo, valor in cambios.items()
        if (mensaje := _validar(campo, valor)) is not None
    ]
    if detalles:
        raise Validacion(detalles=detalles)


class GestionarItems:
    def __init__(self, items: EscrituraItems, auditoria: RegistroAuditoria) -> None:
        self._items = items
        self._auditoria = auditoria

    def _auditar(self, actor: Administrador, tipo: str, item: Item, **datos: object) -> None:
        self._auditoria.registrar(
            EventoAuditoria(
                tipo_evento=tipo,
                entidad="item",
                entidad_id=item.id,
                usuario_id=actor.id,
                rol=actor.rol,
                organo_id=actor.organo_id,
                datos={"codigo": item.codigo, **datos},
            )
        )

    def registrar(self, actor: Administrador, datos: DatosItem) -> Item:
        codigo = datos.codigo.strip().upper()
        validar(
            {
                "codigo": codigo,
                "nombre": datos.nombre,
                "unidad_medida": datos.unidad_medida,
                "valor_unitario": datos.valor_unitario,
            }
        )
        if self._items.existe_codigo(codigo):
            raise CodigoDuplicado(detalles=[DetalleError("codigo", f"{codigo} ya existe.")])
        item = Item(
            id=uuid.uuid4(),
            codigo=codigo,
            nombre=datos.nombre.strip(),
            categoria=datos.categoria,
            unidad_medida=datos.unidad_medida.strip(),
            valor_unitario=Decimal(datos.valor_unitario),
            activo=True,
        )
        self._items.guardar(item)
        self._auditar(
            actor,
            "CATALOGO.ITEM_REGISTRAR",
            item,
            nombre=item.nombre,
            categoria=item.categoria.value,
            unidad_medida=item.unidad_medida,
            valor_unitario=f"{item.valor_unitario:.2f}",
        )
        return item

    def editar(self, actor: Administrador, item_id: uuid.UUID, cambios: dict[str, object]) -> Item:
        prohibidos = sorted(NO_EDITABLES & cambios.keys())
        if prohibidos:
            raise CampoNoEditable(
                detalles=[DetalleError(c, "Este campo no se puede cambiar.") for c in prohibidos]
            )
        cambios = {k: v for k, v in cambios.items() if k in EDITABLES and v is not None}
        validar(cambios)
        item = self._items.obtener_para_actualizar(item_id)
        if item is None:
            raise ItemNoEncontrado()
        if not item.activo:
            raise ItemInactivo("No se puede editar un ítem desactivado.")
        limpios: dict[str, object] = {
            k: (Decimal(v) if k == "valor_unitario" else str(v).strip()) for k, v in cambios.items()
        }
        nuevo = replace(item, **limpios)
        self._items.guardar(nuevo)
        self._auditar(
            actor,
            "CATALOGO.ITEM_EDITAR",
            nuevo,
            **{k: (f"{v:.2f}" if k == "valor_unitario" else v) for k, v in limpios.items()},
        )
        return nuevo

    def desactivar(self, actor: Administrador, item_id: uuid.UUID) -> Item:
        item = self._items.obtener_para_actualizar(item_id)
        if item is None:
            raise ItemNoEncontrado()
        if not item.activo:
            raise ItemInactivo()
        nuevo = replace(item, activo=False)
        self._items.guardar(nuevo)
        self._auditar(actor, "CATALOGO.ITEM_DESACTIVAR", nuevo, activo=False)
        return nuevo
