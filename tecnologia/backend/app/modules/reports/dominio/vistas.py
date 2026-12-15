"""Vistas de solo lectura del módulo Reportes (data-model.md §3 de 006).

Reportes no tiene tablas: arma estas vistas con lo que le dan los casos de uso de los demás
módulos (ADR-001).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


def bajo_umbral(cantidad: int, umbral: int) -> bool:
    """Regla de alerta (RF09): alerta si el stock queda por debajo del umbral, no si lo iguala."""
    return cantidad < umbral


@dataclass(frozen=True)
class Referencia:
    id: uuid.UUID
    codigo: str
    nombre: str


@dataclass(frozen=True)
class ItemPanel:
    id: uuid.UUID
    codigo: str
    nombre: str
    unidad_medida: str


@dataclass(frozen=True)
class LineaStock:
    item: ItemPanel
    cantidad: int
    umbral: int

    @property
    def bajo_umbral(self) -> bool:
        return bajo_umbral(self.cantidad, self.umbral)


@dataclass(frozen=True)
class PorDespachar:
    id: uuid.UUID
    codigo: str
    unidad: str
    monto_total: Decimal | None
    aprobada_en: datetime | None


@dataclass(frozen=True)
class DespachoReciente:
    id: uuid.UUID
    codigo: str
    unidad: str
    despachado_en: datetime
    despachado_por: str


@dataclass(frozen=True)
class PanelAlmacen:
    almacen: Referencia | None
    stock: list[LineaStock]
    por_despachar: list[PorDespachar]
    despachos_recientes: list[DespachoReciente]

    @property
    def alertas(self) -> list[LineaStock]:
        """Las líneas bajo umbral, de la más crítica (cantidad − umbral menor) a la menos."""
        return sorted(
            (li for li in self.stock if li.bajo_umbral),
            key=lambda li: (li.cantidad - li.umbral, li.item.codigo),
        )

    @classmethod
    def vacio(cls) -> "PanelAlmacen":
        return cls(almacen=None, stock=[], por_despachar=[], despachos_recientes=[])
