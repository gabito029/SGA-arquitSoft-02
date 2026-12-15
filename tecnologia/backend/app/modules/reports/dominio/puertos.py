"""Lo que Reportes necesita de los demás módulos; lo dan adaptadores sobre sus casos de uso."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from app.modules.reports.dominio.vistas import ItemPanel, Referencia


@dataclass(frozen=True)
class Saldo:
    item_id: uuid.UUID
    cantidad: int
    umbral: int


@dataclass(frozen=True)
class Aprobada:
    id: uuid.UUID
    codigo: str
    unidad: str
    monto_total: Decimal | None
    aprobada_en: datetime | None


@dataclass(frozen=True)
class Despacho:
    id: uuid.UUID
    codigo: str
    unidad: str
    usuario_id: uuid.UUID
    despachado_en: datetime


@dataclass(frozen=True)
class Conteos:
    totales_por_estado: dict[str, int]
    firmadas: int
    rechazadas: int


@dataclass(frozen=True)
class Lector:
    """Quién consulta: lo que viaja en el token."""

    id: uuid.UUID
    rol: str
    organo_id: uuid.UUID
    almacen_id: uuid.UUID | None


class LecturaInventario(Protocol):
    def saldos(self, almacen_id: uuid.UUID) -> list[Saldo]: ...


class LecturaRequerimientos(Protocol):
    def por_despachar(self, lector: Lector) -> list[Aprobada]: ...

    def despachos_recientes(self, lector: Lector, limite: int) -> list[Despacho]: ...

    def conteos(self, lector: Lector) -> Conteos: ...


class LecturaCatalogo(Protocol):
    def almacen(self, almacen_id: uuid.UUID) -> Referencia | None: ...

    def items(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, ItemPanel]: ...


class LecturaUsuarios(Protocol):
    def nombres(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, str]: ...


class CacheContadores(Protocol):
    """Contadores del resumen por usuario (006, US6; data-model.md §5). Solo enteros (DV-11)."""

    def obtener_o_calcular(self, usuario_id: uuid.UUID, calcular: Callable[[], Conteos]) -> Conteos:
        """Los contadores guardados del usuario o, si no hay, ``calcular()`` (y se guardan)."""
        ...

    def invalidar(self) -> None:
        """Invalida los contadores de todos los usuarios (una solicitud cambió)."""
        ...
