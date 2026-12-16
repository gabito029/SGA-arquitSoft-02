"""Adaptadores del puerto ``DetectorInusuales`` (007; plan, Patrones; FR-001 a FR-008).

- ``DetectorIsolationForest`` evalúa con el modelo guardado y escribe ``aviso_inusual`` dentro de
  un SAVEPOINT: si algo falla ahí, se deshace solo eso y el envío sigue.
- ``DetectorSeguro`` (fachada) atrapa cualquier error y lo registra: el detector **nunca** cambia
  el resultado de enviar ni de consultar (FR-005, FR-007).
"""

import logging
import uuid
from decimal import Decimal

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.modules.requests.dominio.puertos import (
    AvisoItemInusual,
    AvisoRequerimientoInusual,
    DetectorInusuales,
    LineaParaEvaluar,
)
from app.modules.rules.aplicacion.evaluar_solicitud import evaluar
from app.modules.rules.dominio.deteccion import LineaPedido
from app.modules.rules.infraestructura.almacen_modelo import AlmacenModelo
from app.modules.rules.infraestructura.modelos import AvisoInusualModelo

registro = logging.getLogger(__name__)


class DetectorIsolationForest:
    def __init__(self, sesion: Session, almacen: AlmacenModelo) -> None:
        self._sesion = sesion
        self._almacen = almacen

    def evaluar(
        self, requerimiento_id: uuid.UUID, unidad_id: uuid.UUID, lineas: list[LineaParaEvaluar]
    ) -> None:
        artefacto = self._almacen.cargar()
        if artefacto is None:
            return  # sin modelo: no se evalúa ni se guarda nada (FR-007)
        resultado = evaluar(
            artefacto,
            unidad_id,
            [LineaPedido(unidad_id, li.item_id, li.cantidad, li.monto) for li in lineas],
        )
        cantidades = {li.item_id: li.cantidad for li in lineas}
        filas = [
            {
                "requerimiento_id": requerimiento_id,
                "item_id": m.item_id,
                "cantidad": cantidades[m.item_id],
                "pedido": m.pedido,
                "promedio": m.promedio,
                "factor": m.factor,
                "referencia": m.referencia.value,
                "variable": m.variable.value,
                "motivo": m.texto,
                "modelo_version": resultado.modelo_version,
            }
            for m in resultado.motivos
        ] or [{"requerimiento_id": requerimiento_id, "modelo_version": resultado.modelo_version}]
        with self._sesion.begin_nested():
            self._sesion.execute(insert(AvisoInusualModelo), filas)

    def aviso_de(self, requerimiento_id: uuid.UUID) -> AvisoRequerimientoInusual | None:
        with self._sesion.begin_nested():
            filas = (
                self._sesion.execute(
                    select(AvisoInusualModelo)
                    .where(AvisoInusualModelo.requerimiento_id == requerimiento_id)
                    .order_by(AvisoInusualModelo.id)
                )
                .scalars()
                .all()
            )
        items = [f for f in filas if f.item_id is not None]
        if not items:
            return None  # no evaluada, o evaluada sin avisos
        return AvisoRequerimientoInusual(
            modelo_version=items[0].modelo_version,
            evaluado_en=items[0].evaluado_en,
            items=[
                AvisoItemInusual(
                    item_id=f.item_id,
                    variable=f.variable or "CANTIDAD",
                    pedido=f.pedido or Decimal("0"),
                    promedio=f.promedio or Decimal("0"),
                    factor=f.factor or Decimal("0"),
                    referencia=f.referencia or "UNIDAD",
                    motivo=f.motivo or "",
                )
                for f in items
            ],
        )


class DetectorSeguro:
    """Fachada a prueba de fallas: cualquier error del detector se registra y se ignora."""

    def __init__(self, interno: DetectorInusuales) -> None:
        self._interno = interno

    def evaluar(
        self, requerimiento_id: uuid.UUID, unidad_id: uuid.UUID, lineas: list[LineaParaEvaluar]
    ) -> None:
        try:
            self._interno.evaluar(requerimiento_id, unidad_id, lineas)
        except Exception:  # noqa: BLE001 — el detector nunca debe romper el envío (FR-007)
            registro.warning(
                "El detector de pedidos inusuales falló al evaluar %s; el envío sigue sin aviso.",
                requerimiento_id,
                exc_info=True,
            )

    def aviso_de(self, requerimiento_id: uuid.UUID) -> AvisoRequerimientoInusual | None:
        try:
            return self._interno.aviso_de(requerimiento_id)
        except Exception:  # noqa: BLE001
            registro.warning(
                "No se pudo leer el aviso de %s; se muestra sin aviso.",
                requerimiento_id,
                exc_info=True,
            )
            return None
