"""Endpoints del inventario (contracts/openapi.yaml → /api/v1/inventario)."""

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.documentacion import DESPACHO, E401, E403, documentar
from app.core.seguridad import UsuarioActual, requiere_rol
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.catalog.dominio.tipos import Categoria
from app.modules.catalog.infraestructura.dependencias import construir_consulta_catalogo
from app.modules.identity.dominio.rol import Rol
from app.modules.inventory.infraestructura.dependencias import construir_servicio_despacho

router = APIRouter(prefix="/api/v1/inventario", tags=[DESPACHO])

TAMANO_MAXIMO_PAGINA = 50
roles_de_almacen = requiere_rol(Rol.JEFE_ALMACEN, Rol.ALMACENERO)


class ItemStockSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: str


class StockSalida(BaseModel):
    item: ItemStockSalida
    cantidad: int


class PaginaStockSalida(BaseModel):
    items: list[StockSalida]
    total: int
    page: int
    size: int


@router.get(
    "/stock",
    response_model=PaginaStockSalida,
    **documentar(
        resumen="Ver el stock de mi almacén",
        descripcion="Lista los materiales del almacén del usuario con la cantidad disponible.",
        roles=(Rol.JEFE_ALMACEN, Rol.ALMACENERO),
        alcance="Cada uno ve solo el stock de su almacén.",
        cuando="en cualquier momento.",
        errores={401: E401, 403: E403, 422: "la página o el tamaño no son válidos."},
        trazabilidad="HU05, HU07, RF06.",
    ),
)
def listar_stock(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=TAMANO_MAXIMO_PAGINA),
    usuario: UsuarioActual = Depends(roles_de_almacen),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> PaginaStockSalida:
    if usuario.almacen_id is None:
        return PaginaStockSalida(items=[], total=0, page=page, size=size)
    with fabrica_uow() as uow:
        saldos, total = construir_servicio_despacho(uow.sesion).stock(
            usuario.almacen_id, page, size
        )
        items = construir_consulta_catalogo(uow.sesion).items_por_id([s.item_id for s in saldos])
    return PaginaStockSalida(
        items=[
            StockSalida(
                item=ItemStockSalida(
                    id=i.id,
                    codigo=i.codigo,
                    nombre=i.nombre,
                    categoria=i.categoria,
                    unidad_medida=i.unidad_medida,
                    valor_unitario=f"{i.valor_unitario:.2f}",
                ),
                cantidad=s.cantidad,
            )
            for s in saldos
            if (i := items.get(s.item_id)) is not None
        ],
        total=total,
        page=page,
        size=size,
    )
