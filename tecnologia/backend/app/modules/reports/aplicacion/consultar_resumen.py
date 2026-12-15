"""Resumen de solicitudes del usuario (HU15, RF14; incremento 006).

Cuenta sobre **todas** las solicitudes que el usuario ve (el mismo filtro de su bandeja), no solo
la página visible: cuántas esperan su firma, cuántas respondió y el total por estado.
"""

from app.modules.reports.dominio.puertos import Lector, LecturaRequerimientos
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
