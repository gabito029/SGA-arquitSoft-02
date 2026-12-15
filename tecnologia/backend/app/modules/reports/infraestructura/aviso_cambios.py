"""Reportes escucha los cambios de solicitudes para invalidar el resumen (006, US6; R16).

Cumple el puerto ``AvisoCambios`` de Requerimientos por su forma (sin importarlo): así Reportes lee
de Requerimientos y Requerimientos no depende de Reportes.
"""

from collections.abc import Callable

from app.modules.reports.dominio.puertos import CacheContadores


class InvalidarResumen:
    """Invalida los contadores de todos los usuarios. La caché se resuelve en cada llamada para
    seguir a la configuración vigente."""

    def __init__(self, cache: Callable[[], CacheContadores]) -> None:
        self._cache = cache

    def requerimientos_cambiaron(self) -> None:
        self._cache().invalidar()
