"""Endpoints del módulo Reportes (specs/006-paneles-administrador/contracts/api.md)."""

import uuid
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.documentacion import DESPACHO, E401, E403, documentar
from app.core.seguridad import UsuarioActual, requiere_rol
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.identity.dominio.rol import Rol
from app.modules.reports.dominio.puertos import Lector
from app.modules.reports.dominio.vistas import LineaStock, PanelAlmacen
from app.modules.reports.infraestructura.dependencias import construir_panel_almacen

router = APIRouter(prefix="/api/v1/reportes")


def lector_de(usuario: UsuarioActual) -> Lector:
    return Lector(
        id=usuario.id, rol=usuario.rol, organo_id=usuario.organo_id, almacen_id=usuario.almacen_id
    )


class AlmacenSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str


class ItemPanelSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    unidad_medida: str


class StockPanelSalida(BaseModel):
    item: ItemPanelSalida
    cantidad: int
    umbral: int
    bajo_umbral: bool


class AlertaSalida(BaseModel):
    item: ItemPanelSalida
    cantidad: int
    umbral: int


class PorDespacharSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    unidad: str
    monto_total: Decimal | None
    aprobada_en: datetime | None


class DespachoRecienteSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    unidad: str
    despachado_en: datetime
    despachado_por: str


class PanelAlmacenSalida(BaseModel):
    almacen: AlmacenSalida | None
    stock: list[StockPanelSalida]
    alertas: list[AlertaSalida]
    por_despachar: list[PorDespacharSalida]
    despachos_recientes: list[DespachoRecienteSalida]


def _item(li: LineaStock) -> ItemPanelSalida:
    i = li.item
    return ItemPanelSalida(id=i.id, codigo=i.codigo, nombre=i.nombre, unidad_medida=i.unidad_medida)


def _salida_panel(panel: PanelAlmacen) -> PanelAlmacenSalida:
    a = panel.almacen
    return PanelAlmacenSalida(
        almacen=AlmacenSalida(id=a.id, codigo=a.codigo, nombre=a.nombre) if a else None,
        stock=[
            StockPanelSalida(
                item=_item(li), cantidad=li.cantidad, umbral=li.umbral, bajo_umbral=li.bajo_umbral
            )
            for li in panel.stock
        ],
        alertas=[
            AlertaSalida(item=_item(li), cantidad=li.cantidad, umbral=li.umbral)
            for li in panel.alertas
        ],
        por_despachar=[PorDespacharSalida(**vars(p)) for p in panel.por_despachar],
        despachos_recientes=[DespachoRecienteSalida(**vars(d)) for d in panel.despachos_recientes],
    )


@router.get(
    "/panel-almacen",
    response_model=PanelAlmacenSalida,
    tags=[DESPACHO],
    **documentar(
        resumen="Ver el panel de mi almacén",
        descripcion="Muestra en una sola vista el stock del almacén con su umbral de alerta, los "
        "materiales que quedaron por debajo de ese umbral, las solicitudes aprobadas que esperan "
        "despacho (de la más antigua a la más nueva) y los últimos 10 despachos.",
        roles=(Rol.ALMACENERO,),
        alcance="Solo el almacén del usuario; un almacenero sin almacén recibe el panel vacío.",
        cuando="en cualquier momento.",
        errores={401: E401, 403: E403},
        trazabilidad="HU14, RF13, RF09 (incremento 006).",
    ),
)
def panel_almacen(
    usuario: UsuarioActual = Depends(requiere_rol(Rol.ALMACENERO)),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> PanelAlmacenSalida:
    with fabrica_uow() as uow:
        panel = construir_panel_almacen(uow.sesion).ejecutar(lector_de(usuario))
    return _salida_panel(panel)
