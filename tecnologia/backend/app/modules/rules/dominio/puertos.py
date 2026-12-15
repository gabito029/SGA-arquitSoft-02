"""Puertos que consume el módulo Reglas (007).

``LecturaPedidosAprobados`` lo implementa Requerimientos: Reglas no lee tablas de otro módulo
(ADR-001). Al reentrenar se suman las líneas de solicitudes aprobadas o despachadas; las
rechazadas y anuladas no (aclaración Q3).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class LineaAprobada:
    requerimiento_id: uuid.UUID
    unidad_id: uuid.UUID
    item_id: uuid.UUID
    cantidad: int
    monto: Decimal
    pedido_en: datetime


class LecturaPedidosAprobados(Protocol):
    def lineas_aprobadas(self) -> list[LineaAprobada]: ...
