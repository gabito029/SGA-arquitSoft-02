"""Casos de uso de lectura: bandeja paginada y detalle con acciones disponibles (FR-002, FR-029).

Arma la *vista* del requerimiento que expone la API (esquema ``Requerimiento`` del contrato):
datos de la entidad más los nombres de la unidad, la Gran Unidad, el almacén y los ítems, que
salen del servicio público del catálogo.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.modules.catalog.dominio.tipos import Categoria
from app.modules.requests.aplicacion.firmar_requerimiento import cargar_visible
from app.modules.requests.aplicacion.politica_acceso import (
    Accion,
    Actor,
    acciones_disponibles,
    filtro_visibilidad,
)
from app.modules.requests.dominio.estado import EstadoRequerimiento
from app.modules.requests.dominio.puertos import (
    ConsultaCatalogo,
    ConteosUsuario,
    DespachoRegistrado,
    ItemCatalogo,
    RepositorioRequerimientos,
)
from app.modules.requests.dominio.requerimiento import Requerimiento

TAMANO_MAXIMO_PAGINA = 50


@dataclass(frozen=True)
class Resumen:
    id: uuid.UUID
    codigo: str
    nombre: str


@dataclass(frozen=True)
class VistaItem:
    item: ItemCatalogo
    cantidad_solicitada: int
    cantidad_despachada: int | None
    cantidad_recibida: int | None
    observacion: str | None


@dataclass(frozen=True)
class VistaRequerimiento:
    id: uuid.UUID
    codigo: str
    estado: EstadoRequerimiento
    categoria: Categoria
    unidad: Resumen
    gran_unidad: Resumen | None
    almacen: Resumen | None
    monto_total: Decimal | None
    items: list[VistaItem]
    creado_en: datetime | None
    actualizado_en: datetime | None
    acciones_disponibles: list[Accion]


@dataclass(frozen=True)
class VistaDespacho:
    """Un despacho reciente del almacén con la unidad ya resuelta (panel del almacenero, 006)."""

    id: uuid.UUID
    codigo: str
    unidad: Resumen
    usuario_id: uuid.UUID
    despachado_en: datetime


@dataclass(frozen=True)
class PaginaVistas:
    items: list[VistaRequerimiento]
    total: int
    page: int
    size: int
    totales_por_estado: dict[EstadoRequerimiento, int]


class ConstructorVistas:
    """Convierte entidades en vistas consultando el catálogo una vez por lote de ítems."""

    def __init__(self, catalogo: ConsultaCatalogo) -> None:
        self._catalogo = catalogo

    def organo(self, organo_id: uuid.UUID) -> Resumen | None:
        o = self._catalogo.organo(organo_id)
        return Resumen(o.id, o.codigo, o.nombre) if o else None

    _organo = organo

    def _almacen(self, almacen_id: uuid.UUID) -> Resumen | None:
        a = self._catalogo.almacen(almacen_id)
        return Resumen(a.id, a.codigo, a.nombre) if a else None

    def construir(self, actor: Actor, reqs: list[Requerimiento]) -> list[VistaRequerimiento]:
        items = self._catalogo.items([i.item_id for r in reqs for i in r.items])
        vistas = []
        for r in reqs:
            unidad = self._organo(r.unidad_id) or Resumen(r.unidad_id, "", "")
            vistas.append(
                VistaRequerimiento(
                    id=r.id,
                    codigo=r.codigo,
                    estado=r.estado,
                    categoria=r.categoria,
                    unidad=unidad,
                    gran_unidad=self._organo(r.gran_unidad_id),
                    almacen=self._almacen(r.almacen_id),
                    monto_total=r.monto_total,
                    items=[
                        VistaItem(
                            item=items[i.item_id],
                            cantidad_solicitada=i.cantidad_solicitada,
                            cantidad_despachada=i.cantidad_despachada,
                            cantidad_recibida=i.cantidad_recibida,
                            observacion=i.observacion,
                        )
                        for i in r.items
                        if i.item_id in items
                    ],
                    creado_en=r.creado_en,
                    actualizado_en=r.actualizado_en,
                    acciones_disponibles=acciones_disponibles(actor, r),
                )
            )
        return vistas

    def una(self, actor: Actor, req: Requerimiento) -> VistaRequerimiento:
        return self.construir(actor, [req])[0]


class ConsultarRequerimientos:
    def __init__(self, repositorio: RepositorioRequerimientos, catalogo: ConsultaCatalogo) -> None:
        self._repositorio = repositorio
        self._vistas = ConstructorVistas(catalogo)

    def bandeja(
        self,
        actor: Actor,
        *,
        estado: EstadoRequerimiento | None = None,
        page: int = 1,
        size: int = 20,
    ) -> PaginaVistas:
        page = max(page, 1)
        size = min(max(size, 1), TAMANO_MAXIMO_PAGINA)
        pagina = self._repositorio.listar_paginado(filtro_visibilidad(actor), estado, page, size)
        return PaginaVistas(
            items=self._vistas.construir(actor, pagina.elementos),
            total=pagina.total,
            page=pagina.page,
            size=pagina.size,
            totales_por_estado=pagina.totales_por_estado,
        )

    def por_despachar(self, actor: Actor) -> list[VistaRequerimiento]:
        """Todas las APROBADA visibles para el actor, de la más antigua a la más nueva (006).

        Recorre todas las páginas: el panel no se pagina y un almacén tiene pocas aprobadas.
        """
        filtro = filtro_visibilidad(actor)
        reqs: list[Requerimiento] = []
        page = 1
        while True:
            pagina = self._repositorio.listar_paginado(
                filtro, EstadoRequerimiento.APROBADA, page, TAMANO_MAXIMO_PAGINA
            )
            reqs.extend(pagina.elementos)
            if not pagina.elementos or len(reqs) >= pagina.total:
                break
            page += 1
        vistas = self._vistas.construir(actor, reqs)
        return sorted(vistas, key=lambda v: (v.actualizado_en is None, v.actualizado_en, v.codigo))

    def resumen_por_usuario(self, actor: Actor) -> ConteosUsuario:
        """Conteos del resumen del usuario, con el mismo filtro de visibilidad que su bandeja."""
        return self._repositorio.conteos_de_usuario(filtro_visibilidad(actor), actor.id)

    def despachos_recientes(self, actor: Actor, limite: int = 10) -> list[VistaDespacho]:
        """Los últimos despachos del almacén del actor; vacío si no tiene almacén (006)."""
        if actor.almacen_id is None:
            return []
        despachos: list[DespachoRegistrado] = self._repositorio.despachos_recientes(
            actor.almacen_id, limite
        )
        return [
            VistaDespacho(
                id=d.requerimiento_id,
                codigo=d.codigo,
                unidad=self._vistas.organo(d.unidad_id) or Resumen(d.unidad_id, "", ""),
                usuario_id=d.usuario_id,
                despachado_en=d.ocurrido_en,
            )
            for d in despachos
        ]

    def detalle(self, actor: Actor, requerimiento_id: uuid.UUID) -> VistaRequerimiento:
        return self._vistas.una(actor, cargar_visible(self._repositorio, actor, requerimiento_id))
