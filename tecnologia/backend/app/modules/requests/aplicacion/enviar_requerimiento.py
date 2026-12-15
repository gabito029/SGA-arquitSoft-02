"""Caso de uso: enviar un requerimiento por el conducto regular (FR-009).

1. Bloquea la fila del requerimiento (``SELECT … FOR UPDATE``) y valida la jurisdicción (404).
2. Calcula ``monto_total`` = Σ cantidad × valor unitario del catálogo y lo deja fijado.
3. La entidad pasa a PENDIENTE_VB_UNIDAD y se registran el historial y la auditoría.

Desde 005 el envío no se bloquea por RN03: las reglas deciden el camino al dar la conformidad.
Desde 007 el detector de pedidos inusuales evalúa las líneas al final; solo informa (FR-005) y
nunca hace fallar el envío (FR-007).
"""

import uuid
from decimal import Decimal

from app.modules.requests.aplicacion.politica_acceso import Actor, exigir_visible
from app.modules.requests.aplicacion.registrar_requerimiento import entrada_historial, evento
from app.modules.requests.dominio.estado import AccionHistorial
from app.modules.requests.dominio.puertos import (
    ConsultaCatalogo,
    DetectorInusuales,
    DetectorNulo,
    LineaParaEvaluar,
    RegistroAuditoria,
    RepositorioRequerimientos,
)
from app.modules.requests.dominio.requerimiento import Requerimiento


class EnviarRequerimiento:
    def __init__(
        self,
        repositorio: RepositorioRequerimientos,
        catalogo: ConsultaCatalogo,
        auditoria: RegistroAuditoria,
        detector: DetectorInusuales | None = None,
    ) -> None:
        self._repositorio = repositorio
        self._catalogo = catalogo
        self._auditoria = auditoria
        self._detector = detector or DetectorNulo()

    def _lineas(self, req: Requerimiento) -> list[LineaParaEvaluar]:
        valores = self._catalogo.items([i.item_id for i in req.items])
        return [
            LineaParaEvaluar(
                item_id=i.item_id,
                cantidad=i.cantidad_solicitada,
                monto=valores[i.item_id].valor_unitario * i.cantidad_solicitada,
            )
            for i in req.items
        ]

    def ejecutar(self, actor: Actor, requerimiento_id: uuid.UUID) -> Requerimiento:
        req = exigir_visible(actor, self._repositorio.obtener_para_actualizar(requerimiento_id))
        anterior = req.estado
        lineas = self._lineas(req)
        monto = sum((li.monto for li in lineas), Decimal("0")).quantize(Decimal("0.01"))
        req.enviar(monto_total=monto)
        self._repositorio.guardar(req)
        self._repositorio.agregar_historial(
            entrada_historial(req, actor, AccionHistorial.ENVIAR, anterior)
        )
        self._auditoria.registrar(
            evento(req, actor, "REQUERIMIENTO.ENVIAR", monto_total=str(monto))
        )
        # Al final y sin tocar estado, historial ni auditoría (FR-005, FR-008).
        self._detector.evaluar(req.id, req.unidad_id, lineas)
        return req
