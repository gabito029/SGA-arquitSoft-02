"""Resumen de solicitudes del usuario (HU15, RF14; incremento 006).

Cuenta sobre **todas** las solicitudes que el usuario ve (el mismo filtro de su bandeja), no solo
la página visible: cuántas esperan su firma, cuántas respondió y el total por estado.

Con ``ResumenConCache`` (US6) los contadores se guardan en Redis 30 s por usuario y se invalidan
para todos cuando una solicitud cambia (``AvisoCambios`` de Requerimientos, tras el commit).
"""

from app.modules.reports.dominio.puertos import (
    CacheContadores,
    Conteos,
    Lector,
    LecturaRequerimientos,
)
from app.modules.reports.dominio.vistas import ESTADO_DE_MI_NIVEL, ResumenSolicitudes


class ConsultarResumen:
    def __init__(self, requerimientos: LecturaRequerimientos) -> None:
        self._requerimientos = requerimientos

    def ejecutar(self, lector: Lector) -> ResumenSolicitudes:
        conteos = self._requerimientos.conteos(lector)
        return ResumenSolicitudes(
            estado_de_mi_nivel=ESTADO_DE_MI_NIVEL.get(lector.rol),
            totales_por_estado=dict(conteos.totales_por_estado),
            firmadas=conteos.firmadas,
            rechazadas=conteos.rechazadas,
        )


class ResumenConCache:
    """Decorador de la lectura de conteos: primero la caché y, si no está, PostgreSQL."""

    def __init__(self, lectura: LecturaRequerimientos, cache: CacheContadores) -> None:
        self._lectura = lectura
        self._cache = cache

    def conteos(self, lector: Lector) -> Conteos:
        return self._cache.obtener_o_calcular(lector.id, lambda: self._lectura.conteos(lector))

    def __getattr__(self, nombre: str):
        # El resto de la lectura (panel) pasa sin caché.
        return getattr(self._lectura, nombre)
