"""Correspondencia entre los estados pendientes y el nivel de firma del conducto regular
(data-model.md §6). Python puro."""

from app.modules.requests.dominio.estado import EstadoRequerimiento
from app.modules.rules.dominio.regla_aprobacion import CaminoAprobacion
from app.modules.signing.dominio.tipos import NivelFirma

# Estado pendiente → (nivel que firma, estado al que pasa si aprueba). La conformidad no tiene un
# único destino (None): lo deciden las reglas de aprobación (``TRAS_CONFORMIDAD``).
CONDUCTO_REGULAR: dict[EstadoRequerimiento, tuple[NivelFirma, EstadoRequerimiento | None]] = {
    EstadoRequerimiento.PENDIENTE_VB_UNIDAD: (
        NivelFirma.VB_UNIDAD,
        EstadoRequerimiento.PENDIENTE_CONFORMIDAD,
    ),
    EstadoRequerimiento.PENDIENTE_CONFORMIDAD: (NivelFirma.CONFORMIDAD_GU, None),
    EstadoRequerimiento.PENDIENTE_AUTORIZACION_COLOGE: (
        NivelFirma.AUTORIZACION_COLOGE,
        EstadoRequerimiento.PENDIENTE_APROBACION,
    ),
    EstadoRequerimiento.PENDIENTE_APROBACION: (
        NivelFirma.APROBACION_ALMACEN,
        EstadoRequerimiento.APROBADA,
    ),
}

# Camino decidido por las reglas al dar la conformidad → estado siguiente (RN03, RN04).
TRAS_CONFORMIDAD: dict[CaminoAprobacion, EstadoRequerimiento] = {
    CaminoAprobacion.COLOGE: EstadoRequerimiento.PENDIENTE_AUTORIZACION_COLOGE,
    CaminoAprobacion.ALMACEN: EstadoRequerimiento.PENDIENTE_APROBACION,
    CaminoAprobacion.AUTOMATICA: EstadoRequerimiento.APROBADA,
}


def nivel_de(estado: EstadoRequerimiento) -> NivelFirma | None:
    """Nivel que debe firmar en ``estado``, o None si el estado no espera una firma de nivel."""
    paso = CONDUCTO_REGULAR.get(estado)
    return paso[0] if paso else None
