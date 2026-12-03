"""Reglas de aprobación configurables (RF04, ADR-008; RN03 y RN04). Patrón Strategy (plan de 005).

``requests`` depende solo del protocolo ``ReglaAprobacion``: cambiar una regla o su umbral no toca
los demás módulos (lo que mide EQ-07). Los umbrales llegan de la configuración.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from app.modules.catalog.dominio.tipos import Categoria


class CaminoAprobacion(StrEnum):
    """Qué sigue después de la conformidad de la Gran Unidad."""

    COLOGE = "COLOGE"
    ALMACEN = "ALMACEN"
    AUTOMATICA = "AUTOMATICA"


@dataclass(frozen=True)
class DecisionCamino:
    camino: CaminoAprobacion
    # La regla que se aplicó, con sus montos. Queda en el historial de la aprobación automática.
    motivo: str


class ReglaAprobacion(Protocol):
    def decidir(self, categoria: Categoria, monto_total: Decimal) -> DecisionCamino: ...


class ReglaCologePorCategoriaOMonto:
    """RN03: exige la autorización del COLOGE para material de guerra o monto alto.

    ``requiere_cologe = categoria == MATERIAL_GUERRA or monto_total >= umbral`` (data-model.md §6).
    """

    def __init__(self, umbral_monto_alto: Decimal) -> None:
        if umbral_monto_alto < 0:
            raise ValueError("El umbral de monto alto no puede ser negativo")
        self._umbral = umbral_monto_alto

    def requiere_cologe(self, categoria: Categoria, monto_total: Decimal) -> bool:
        return categoria == Categoria.MATERIAL_GUERRA or monto_total >= self._umbral


class ReglaAutomaticaBajoRiesgo:
    """RN04: la intendencia de monto bajo se aprueba automáticamente en el almacén."""

    def __init__(self, umbral_aprobacion_automatica: Decimal) -> None:
        if umbral_aprobacion_automatica < 0:
            raise ValueError("El umbral de aprobación automática no puede ser negativo")
        self._umbral = umbral_aprobacion_automatica

    def aprueba(self, categoria: Categoria, monto_total: Decimal) -> bool:
        return categoria == Categoria.INTENDENCIA and monto_total <= self._umbral

    def motivo(self, monto_total: Decimal) -> str:
        return (
            "Aprobación automática por la regla de bajo riesgo de la configuración "
            f"(RN04, ADR-008): intendencia y monto S/ {monto_total:.2f}, que no supera "
            f"S/ {self._umbral:.2f}. Sin firma de persona en el nivel del almacén."
        )


class PoliticaAprobacion:
    """Combina las reglas. La del COLOGE va primero: ningún nivel se omite (RN02)."""

    def __init__(
        self, cologe: ReglaCologePorCategoriaOMonto, automatica: ReglaAutomaticaBajoRiesgo
    ) -> None:
        self._cologe = cologe
        self._automatica = automatica

    def decidir(self, categoria: Categoria, monto_total: Decimal) -> DecisionCamino:
        if self._cologe.requiere_cologe(categoria, monto_total):
            return DecisionCamino(
                CaminoAprobacion.COLOGE, "Material de guerra o monto alto (RN03)."
            )
        if self._automatica.aprueba(categoria, monto_total):
            return DecisionCamino(CaminoAprobacion.AUTOMATICA, self._automatica.motivo(monto_total))
        return DecisionCamino(CaminoAprobacion.ALMACEN, "Caso normal.")
