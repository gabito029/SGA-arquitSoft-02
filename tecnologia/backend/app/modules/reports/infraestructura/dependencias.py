"""Armado de los casos de uso de Reportes con los servicios públicos de los demás módulos."""

from functools import lru_cache

from sqlalchemy.orm import Session

from app.core.config import obtener_configuracion
from app.core.redis_cliente import crear_cliente
from app.modules.catalog.infraestructura.dependencias import construir_consulta_catalogo
from app.modules.identity.infraestructura.dependencias import construir_consulta_usuarios
from app.modules.inventory.infraestructura.dependencias import construir_servicio_despacho
from app.modules.reports.aplicacion.consultar_panel_almacen import ConsultarPanelAlmacen
from app.modules.reports.aplicacion.consultar_resumen import ConsultarResumen, ResumenConCache
from app.modules.reports.dominio.puertos import CacheContadores
from app.modules.reports.infraestructura.adaptadores import (
    CatalogoDesdeConsulta,
    InventarioDesdeDespacho,
    RequerimientosDesdeConsulta,
    UsuariosDesdeIdentidad,
)
from app.modules.reports.infraestructura.cache_resumen import CacheContadoresRedis, SinCache
from app.modules.requests.infraestructura.dependencias import construir_consultar

SIN_CACHE = SinCache()


def construir_panel_almacen(sesion: Session) -> ConsultarPanelAlmacen:
    return ConsultarPanelAlmacen(
        inventario=InventarioDesdeDespacho(construir_servicio_despacho(sesion)),
        requerimientos=RequerimientosDesdeConsulta(construir_consultar(sesion)),
        catalogo=CatalogoDesdeConsulta(construir_consulta_catalogo(sesion)),
        usuarios=UsuariosDesdeIdentidad(construir_consulta_usuarios(sesion)),
    )


@lru_cache
def _cache_redis(url: str, segundos: int) -> CacheContadoresRedis:
    # Un cliente (con su pool de conexiones) por proceso.
    return CacheContadoresRedis(crear_cliente(url), segundos)


def cache_resumen_configurada() -> CacheContadores:
    """Redis si la configuración lo pide (CACHE_BACKEND=redis y RESUMEN_CACHE_ACTIVA); si no, nada.

    El panel del almacenero nunca usa esta caché (DV-11).
    """
    configuracion = obtener_configuracion()
    if (
        configuracion.resumen_cache_activa
        and configuracion.cache_backend == "redis"
        and configuracion.redis_url
    ):
        return _cache_redis(configuracion.redis_url, configuracion.resumen_cache_segundos)
    return SIN_CACHE


def construir_resumen(sesion: Session) -> ConsultarResumen:
    lectura = RequerimientosDesdeConsulta(construir_consultar(sesion))
    return ConsultarResumen(ResumenConCache(lectura, cache_resumen_configurada()))
