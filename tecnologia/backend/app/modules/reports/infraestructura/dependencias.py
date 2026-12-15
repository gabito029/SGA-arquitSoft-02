"""Armado de los casos de uso de Reportes con los servicios públicos de los demás módulos."""

from sqlalchemy.orm import Session

from app.modules.catalog.infraestructura.dependencias import construir_consulta_catalogo
from app.modules.identity.infraestructura.dependencias import construir_consulta_usuarios
from app.modules.inventory.infraestructura.dependencias import construir_servicio_despacho
from app.modules.reports.aplicacion.consultar_panel_almacen import ConsultarPanelAlmacen
from app.modules.reports.aplicacion.consultar_resumen import ConsultarResumen
from app.modules.reports.infraestructura.adaptadores import (
    CatalogoDesdeConsulta,
    InventarioDesdeDespacho,
    RequerimientosDesdeConsulta,
    UsuariosDesdeIdentidad,
)
from app.modules.requests.infraestructura.dependencias import construir_consultar


def construir_panel_almacen(sesion: Session) -> ConsultarPanelAlmacen:
    return ConsultarPanelAlmacen(
        inventario=InventarioDesdeDespacho(construir_servicio_despacho(sesion)),
        requerimientos=RequerimientosDesdeConsulta(construir_consultar(sesion)),
        catalogo=CatalogoDesdeConsulta(construir_consulta_catalogo(sesion)),
        usuarios=UsuariosDesdeIdentidad(construir_consulta_usuarios(sesion)),
    )


def construir_resumen(sesion: Session) -> ConsultarResumen:
    return ConsultarResumen(RequerimientosDesdeConsulta(construir_consultar(sesion)))
