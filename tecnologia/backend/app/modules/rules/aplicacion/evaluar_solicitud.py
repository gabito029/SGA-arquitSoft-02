"""Caso de uso: evaluar las líneas de una solicitud con el modelo entrenado (007; FR-001 a FR-006).

Una línea es inusual si el Isolation Forest la marca (``predict == -1``) **y** el pedido es al
menos ``factor_minimo`` veces el promedio de referencia (FR-004): todo aviso tiene un motivo
numérico y nunca se avisa de pedir menos. Sin referencia suficiente no se evalúa la línea.
"""

import uuid

import numpy as np

from app.modules.rules.aplicacion.entrenar_modelo import referencia_para, variables
from app.modules.rules.dominio.deteccion import EvaluacionInusual, LineaPedido, Motivo, explicar


def evaluar(artefacto: dict, unidad_id: uuid.UUID, lineas: list[LineaPedido]) -> EvaluacionInusual:
    factor_minimo = artefacto["parametros"]["factor_minimo"]
    candidatas = []
    for linea in lineas:
        ref = referencia_para(artefacto, unidad_id, linea.item_id)
        if ref is not None and linea.cantidad > 0:
            candidatas.append((linea, ref))
    motivos: list[Motivo] = []
    if candidatas:
        x = np.array([variables(linea, ref) for linea, ref in candidatas])
        marcas = artefacto["modelo"].predict(x)
        for (linea, ref), marca in zip(candidatas, marcas, strict=True):
            if marca == -1:
                motivo = explicar(linea, ref, factor_minimo)
                if motivo is not None:
                    motivos.append(motivo)
    return EvaluacionInusual(modelo_version=artefacto["version"], motivos=motivos)
