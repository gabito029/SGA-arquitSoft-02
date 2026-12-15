"""Panel del almacenero (HU14, RF13, RF09; incremento 006).

Junta en una vista el stock del almacén con su umbral, las alertas, las solicitudes APROBADA que
esperan despacho y los últimos despachos. Solo lee: no tiene caché (DV-11 enmendada en v1.8.0).
"""

from app.modules.reports.dominio.puertos import (
    Lector,
    LecturaCatalogo,
    LecturaInventario,
    LecturaRequerimientos,
    LecturaUsuarios,
)
from app.modules.reports.dominio.vistas import (
    DespachoReciente,
    LineaStock,
    PanelAlmacen,
    PorDespachar,
)

LIMITE_DESPACHOS = 10


class ConsultarPanelAlmacen:
    def __init__(
        self,
        inventario: LecturaInventario,
        requerimientos: LecturaRequerimientos,
        catalogo: LecturaCatalogo,
        usuarios: LecturaUsuarios,
    ) -> None:
        self._inventario = inventario
        self._requerimientos = requerimientos
        self._catalogo = catalogo
        self._usuarios = usuarios

    def ejecutar(self, lector: Lector) -> PanelAlmacen:
        if lector.almacen_id is None:
            return PanelAlmacen.vacio()
        almacen = self._catalogo.almacen(lector.almacen_id)
        saldos = self._inventario.saldos(lector.almacen_id)
        items = self._catalogo.items([s.item_id for s in saldos])
        stock = sorted(
            (
                LineaStock(item=items[s.item_id], cantidad=s.cantidad, umbral=s.umbral)
                for s in saldos
                if s.item_id in items
            ),
            key=lambda li: li.item.codigo,
        )
        aprobadas = self._requerimientos.por_despachar(lector)
        despachos = self._requerimientos.despachos_recientes(lector, LIMITE_DESPACHOS)
        nombres = self._usuarios.nombres([d.usuario_id for d in despachos])
        return PanelAlmacen(
            almacen=almacen,
            stock=stock,
            por_despachar=[
                PorDespachar(
                    id=a.id,
                    codigo=a.codigo,
                    unidad=a.unidad,
                    monto_total=a.monto_total,
                    aprobada_en=a.aprobada_en,
                )
                for a in aprobadas
            ],
            despachos_recientes=[
                DespachoReciente(
                    id=d.id,
                    codigo=d.codigo,
                    unidad=d.unidad,
                    despachado_en=d.despachado_en,
                    despachado_por=nombres.get(d.usuario_id, ""),
                )
                for d in despachos
            ],
        )
