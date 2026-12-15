"""Composición del módulo de catálogo: arma el caso de uso con sus adaptadores.

La caché se elige aquí (inyección de dependencias, FR-008): ninguna si
``CATALOGO_CACHE_ACTIVA=false``; Redis compartido si ``CACHE_BACKEND=redis`` y hay ``REDIS_URL``
(DV-11); si no, la caché en memoria de cada proceso (como en 002).
"""

import logging
from functools import lru_cache

from sqlalchemy.orm import Session

from app.core.config import obtener_configuracion
from app.modules.audit.infraestructura.dependencias import construir_registro_auditoria
from app.modules.catalog.aplicacion.cache import CacheCatalogo, MemoriaDePeticion
from app.modules.catalog.aplicacion.cache_ttl import CacheTTL
from app.modules.catalog.aplicacion.consultar_catalogo import SEGUNDOS_CACHE, ConsultarCatalogo
from app.modules.catalog.aplicacion.gestionar_items import GestionarItems
from app.modules.catalog.infraestructura.cache_redis import CacheRedis, crear_cliente
from app.modules.catalog.infraestructura.repositorio_postgres import RepositorioCatalogoPostgres

registro = logging.getLogger(__name__)

# Caché en memoria: una sola por proceso, compartida por todas las peticiones.
CACHE_CATALOGO = CacheTTL(SEGUNDOS_CACHE)


@lru_cache
def _cache_redis(url: str) -> CacheRedis:
    # Un cliente (con su pool de conexiones) por proceso.
    return CacheRedis(crear_cliente(url), SEGUNDOS_CACHE)


@lru_cache
def _advertir_sin_url() -> None:
    registro.warning("CACHE_BACKEND=redis sin REDIS_URL: se usa la caché en memoria.")


def cache_configurada() -> CacheCatalogo | None:
    """La caché del catálogo que pide la configuración, o None si está desactivada."""
    configuracion = obtener_configuracion()
    if not configuracion.catalogo_cache_activa:
        return None
    if configuracion.cache_backend == "redis":
        if configuracion.redis_url:
            return _cache_redis(configuracion.redis_url)
        _advertir_sin_url()
    return CACHE_CATALOGO


def construir_consulta_catalogo(sesion: Session) -> ConsultarCatalogo:
    # CATALOGO_CACHE_ACTIVA=false la desactiva, para medir EQ-04 con y sin caché. Con caché, una
    # memoria de la petición evita leer la misma clave de Redis en cada fila de la bandeja.
    cache = cache_configurada()
    if cache is not None:
        cache = MemoriaDePeticion(cache)
    return ConsultarCatalogo(RepositorioCatalogoPostgres(sesion), cache)


def construir_gestionar_items(sesion: Session) -> GestionarItems:
    return GestionarItems(RepositorioCatalogoPostgres(sesion), construir_registro_auditoria(sesion))


def invalidar_cache_catalogo() -> None:
    """Invalida la caché del catálogo tras un cambio (006). Si Redis falla, el cambio ya está
    guardado y la caché vence sola a los 300 s: se registra y no se responde con error."""
    cache = cache_configurada()
    if cache is None:
        return
    try:
        cache.invalidar()
    except Exception:  # noqa: BLE001 - la caché nunca debe tumbar una escritura confirmada
        registro.warning("No se pudo invalidar la caché del catálogo; vence sola.", exc_info=True)
