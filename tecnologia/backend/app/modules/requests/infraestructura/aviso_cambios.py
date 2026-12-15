"""Aviso de cambios conectado al arrancar la API (006, US6; research R16).

``main.py`` conecta el adaptador de Reportes; Requerimientos solo conoce su puerto ``AvisoCambios``.
Un fallo del aviso nunca convierte en error una escritura ya confirmada: se registra y sigue.
"""

import logging

from app.modules.requests.dominio.puertos import AvisoCambios, SinAviso

registro = logging.getLogger(__name__)

_aviso: AvisoCambios = SinAviso()


def conectar_aviso(aviso: AvisoCambios) -> None:
    global _aviso
    _aviso = aviso


def avisar_cambios() -> None:
    """Llamar tras el commit de una escritura que cambia solicitudes."""
    try:
        _aviso.requerimientos_cambiaron()
    except Exception:  # noqa: BLE001 - la escritura ya está confirmada
        registro.warning("No se pudo avisar el cambio de solicitudes.", exc_info=True)
