"""Verificación de estado ``/health`` (ADR-013): la usan Docker y, en 002, Uptime Kuma (EQ-06)."""

import logging
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.core.base_datos import obtener_motor
from app.core.documentacion import SALUD, documentar

registro = logging.getLogger(__name__)

router = APIRouter(tags=[SALUD])


class EstadoSalud(BaseModel):
    estado: Literal["OK"]
    base_datos: Literal["OK", "ERROR"]


@router.get(
    "/health",
    response_model=EstadoSalud,
    **documentar(
        resumen="Comprobar que el servicio funciona",
        descripcion="Indica si la API responde y si llega a la base de datos. La usan Docker y el "
        "monitoreo.",
        roles=None,
        cuando="siempre. Si la base de datos falla, responde 200 con `base_datos` en `ERROR`.",
        errores={},
        trazabilidad="EQ-06, ADR-013.",
        salida=(200, {"estado": "OK", "base_datos": "OK"}),
    ),
)
def salud() -> EstadoSalud:
    try:
        with obtener_motor().connect() as conexion:
            conexion.execute(text("SELECT 1"))
        base_datos: Literal["OK", "ERROR"] = "OK"
    except Exception:  # cualquier fallo de conexión se informa como ERROR
        registro.warning("La base de datos no responde", exc_info=True)
        base_datos = "ERROR"
    return EstadoSalud(estado="OK", base_datos=base_datos)
