"""Caso de uso: enviar un requerimiento por el conducto regular (FR-009).

1. Bloquea la fila del requerimiento (``SELECT … FOR UPDATE``) y valida la jurisdicción (404).
2. Calcula ``monto_total`` = Σ cantidad × valor unitario del catálogo y lo deja fijado.
3. La entidad pasa a PENDIENTE_VB_UNIDAD y se registran el historial y la auditoría.

Desde 005 el envío no se bloquea por RN03: las reglas deciden el camino al dar la conformidad.
"""

import uuid
from decimal import Decimal

from app.modules.requests.aplicacion.politica_acceso import Actor, exigir_visible
from app.modules.requests.aplicacion.registrar_requerimiento import entrada_historial, evento
from app.modules.requests.dominio.estado import AccionHistorial
from app.modules.requests.dominio.puertos import (
    ConsultaCatalogo,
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
    ) -> None:
        self._repositorio = repositorio
        self._catalogo = catalogo
        self._auditoria = auditoria

    def _monto_total(self, req: Requerimiento) -> Decimal:
        valores = self._catalogo.items([i.item_id for i in req.items])
        total = sum(
            (valores[i.item_id].valor_unitario * i.cantidad_solicitada for i in req.items),
            Decimal("0"),
        )
        return total.quantize(Decimal("0.01"))

    def ejecutar(self, actor: Actor, requerimiento_id: uuid.UUID) -> Requerimiento:
        req = exigir_visible(actor, self._repositorio.obtener_para_actualizar(requerimiento_id))
        anterior = req.estado
        monto = self._monto_total(req)
        req.enviar(monto_total=monto)
        self._repositorio.guardar(req)
        self._repositorio.agregar_historial(
            entrada_historial(req, actor, AccionHistorial.ENVIAR, anterior)
        )
        self._auditoria.registrar(
            evento(req, actor, "REQUERIMIENTO.ENVIAR", monto_total=str(monto))
        )
        return req
