"""Ensamblado del detector de pedidos inusuales (007). Lo usa Requerimientos al enviar y al
consultar el detalle; con ``DETECTOR_ACTIVO=false`` se usa el adaptador nulo."""

from sqlalchemy.orm import Session

from app.core.config import obtener_configuracion
from app.modules.requests.dominio.puertos import DetectorInusuales, DetectorNulo
from app.modules.rules.infraestructura.almacen_modelo import AlmacenModelo
from app.modules.rules.infraestructura.detector import DetectorIsolationForest, DetectorSeguro


def construir_almacen_modelo() -> AlmacenModelo:
    return AlmacenModelo(obtener_configuracion().modelos_dir)


def construir_detector(sesion: Session) -> DetectorInusuales:
    if not obtener_configuracion().detector_activo:
        return DetectorNulo()
    return DetectorSeguro(DetectorIsolationForest(sesion, construir_almacen_modelo()))
