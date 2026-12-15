"""Endpoints de requerimientos (contracts/openapi.yaml → /api/v1/requerimientos).

Cada petición abre una Unidad de Trabajo: o se guarda todo (estado, ítems, historial, auditoría)
o no se guarda nada (ADR-003).
"""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.documentacion import (
    ACTA,
    DESPACHO,
    DOCUMENTOS,
    E401,
    E403,
    E404,
    E422,
    E422_ID,
    FIRMAS,
    SOLICITUDES,
    TODOS,
    documentar,
)
from app.core.seguridad import UsuarioActual, requiere_rol, usuario_actual
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.identity.dominio.rol import Rol
from app.modules.requests.aplicacion.consultar_requerimientos import TAMANO_MAXIMO_PAGINA
from app.modules.requests.aplicacion.politica_acceso import Actor
from app.modules.requests.dominio.estado import EstadoRequerimiento
from app.modules.requests.infraestructura.aviso_cambios import avisar_cambios
from app.modules.requests.infraestructura.dependencias import (
    construir_anular,
    construir_confirmar_recepcion,
    construir_consultar,
    construir_consultar_acta,
    construir_consultar_documento,
    construir_consultar_firmas,
    construir_consultar_historial,
    construir_descargar_pdf,
    construir_despachar,
    construir_enviar,
    construir_firmar,
    construir_registrar,
    construir_verificar,
)
from app.modules.requests.presentacion import ejemplos
from app.modules.requests.presentacion.esquemas import (
    ActaEntrada,
    ActaSalida,
    DecisionFirmaEntrada,
    DespachoEntrada,
    DocumentoSalida,
    EntradaHistorialSalida,
    FirmaSalida,
    MotivoEntrada,
    PaginaRequerimientosSalida,
    RequerimientoEntrada,
    RequerimientoSalida,
    VerificacionSalida,
)
from app.modules.signing.dominio.documento import TipoDocumento

router = APIRouter(prefix="/api/v1/requerimientos")

solo_oficial = requiere_rol(Rol.OFICIAL_LOGISTICA)
solo_firmantes = requiere_rol(
    Rol.COMANDANTE_UNIDAD,
    Rol.JEFE_LOGISTICA_GU,
    Rol.JEFE_LOGISTICA_COLOGE,
    Rol.JEFE_ALMACEN,
)
solo_almacenero = requiere_rol(Rol.ALMACENERO)

# Textos comunes de la documentación.
_VISIBLES = "Cada usuario ve solo las solicitudes que le corresponden."
_SU_UNIDAD = "Solo con las solicitudes de su unidad."
_CONCURRENTE = "si otra persona la cambió en ese momento (`ESTADO_CAMBIADO`)."
_LECTURA = {401: E401, 404: E404, 422: E422_ID}


def _actor(usuario: UsuarioActual) -> Actor:
    return Actor(
        id=usuario.id,
        rol=Rol(usuario.rol),
        organo_id=usuario.organo_id,
        almacen_id=usuario.almacen_id,
    )


@router.get(
    "",
    response_model=PaginaRequerimientosSalida,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Ver mi bandeja de solicitudes",
        descripcion="Lista las solicitudes que le corresponden al usuario, con el total por "
        "estado. Se puede filtrar por estado.",
        roles=TODOS,
        alcance="Cada rol ve las suyas (ver la tabla de la portada). Un borrador solo lo ven los "
        "oficiales de logística de su unidad.",
        cuando="en cualquier momento.",
        errores={401: E401, 422: "el estado, la página o el tamaño no son válidos."},
        trazabilidad="HU01, HU02, RF01, RF08.",
    ),
)
def listar(
    estado: EstadoRequerimiento | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=TAMANO_MAXIMO_PAGINA),
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> PaginaRequerimientosSalida:
    with fabrica_uow() as uow:
        pagina = construir_consultar(uow.sesion).bandeja(
            _actor(usuario), estado=estado, page=page, size=size
        )
    return PaginaRequerimientosSalida.desde_pagina(pagina)


@router.post(
    "",
    response_model=RequerimientoSalida,
    status_code=status.HTTP_201_CREATED,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Registrar una solicitud",
        descripcion="Crea la solicitud en `BORRADOR` con los materiales y sus cantidades. La "
        "unidad sale del usuario y el almacén, de la categoría de los materiales.",
        roles=(Rol.OFICIAL_LOGISTICA,),
        alcance="La solicitud queda a nombre de su unidad.",
        cuando="en cualquier momento. Todos los materiales deben ser de la misma categoría.",
        errores={
            401: E401,
            403: "su rol no puede registrar, o su usuario no pertenece a una unidad.",
            422: "no hay materiales, se repiten, no existen, son de categorías distintas o la "
            "cantidad no es un entero mayor que 0.",
        },
        trazabilidad="HU02, RF02.",
        entradas=ejemplos.REGISTRAR_ENTRADA,
        salida=(201, ejemplos.REGISTRAR_SALIDA),
    ),
)
def registrar(
    entrada: RequerimientoEntrada,
    usuario: UsuarioActual = Depends(solo_oficial),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        req = construir_registrar(uow.sesion).registrar(actor, entrada.a_lineas())
        vista = construir_consultar(uow.sesion).detalle(actor, req.id)
    avisar_cambios()  # tras el commit (006, US6)
    return RequerimientoSalida.desde_vista(vista)


@router.get(
    "/{id}",
    response_model=RequerimientoSalida,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Ver una solicitud",
        descripcion="Muestra los materiales, el estado y, en `acciones_disponibles`, lo que el "
        "usuario puede hacer ahora con ella.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="en cualquier estado que el usuario pueda ver.",
        errores=_LECTURA,
        trazabilidad="HU02, RF01, RF08.",
    ),
)
def detalle(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    with fabrica_uow() as uow:
        vista = construir_consultar(uow.sesion).detalle(_actor(usuario), id)
    return RequerimientoSalida.desde_vista(vista)


@router.put(
    "/{id}",
    response_model=RequerimientoSalida,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Cambiar los materiales de un borrador",
        descripcion="Reemplaza la lista de materiales y cantidades. La categoría no se puede "
        "cambiar.",
        roles=(Rol.OFICIAL_LOGISTICA,),
        alcance=_SU_UNIDAD,
        cuando="solo si la solicitud está en `BORRADOR`.",
        errores={
            401: E401,
            403: E403,
            404: E404,
            409: "la solicitud ya fue enviada o anulada.",
            422: E422,
        },
        trazabilidad="HU02, RF02.",
        entradas=ejemplos.REGISTRAR_ENTRADA,
    ),
)
def editar(
    id: uuid.UUID,
    entrada: RequerimientoEntrada,
    usuario: UsuarioActual = Depends(solo_oficial),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_registrar(uow.sesion).editar(actor, id, entrada.a_lineas())
        vista = construir_consultar(uow.sesion).detalle(actor, id)
    return RequerimientoSalida.desde_vista(vista)


@router.post(
    "/{id}/enviar",
    response_model=RequerimientoSalida,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Enviar la solicitud a firma",
        descripcion="Fija el monto total y la envía al comandante de la unidad. Si interviene el "
        "COLOGE o si la aprobación es automática se decide después, al dar la conformidad.",
        roles=(Rol.OFICIAL_LOGISTICA,),
        alcance=_SU_UNIDAD,
        cuando="solo si la solicitud está en `BORRADOR`. Pasa a `PENDIENTE_VB_UNIDAD`.",
        errores={
            401: E401,
            403: E403,
            404: E404,
            409: "la solicitud ya fue enviada o anulada.",
            422: E422_ID,
        },
        trazabilidad="HU02, RF03.",
    ),
)
def enviar(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(solo_oficial),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_enviar(uow.sesion).ejecutar(actor, id)
        vista = construir_consultar(uow.sesion).detalle(actor, id)
    avisar_cambios()  # tras el commit (006, US6)
    return RequerimientoSalida.desde_vista(vista)


# --- Firmas del conducto regular (US2) ---


@router.get(
    "/{id}/firmas",
    response_model=list[FirmaSalida],
    tags=[FIRMAS],
    **documentar(
        resumen="Ver las firmas de una solicitud",
        descripcion="Lista quién firmó o rechazó en cada nivel, con su órgano, la fecha y la "
        "huella digital.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="en cualquier estado que el usuario pueda ver. Sin firmas, la lista está vacía.",
        errores=_LECTURA,
        trazabilidad="HU02, HU03, RF05, RF08.",
    ),
)
def listar_firmas(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> list[FirmaSalida]:
    with fabrica_uow() as uow:
        vistas = construir_consultar_firmas(uow.sesion).ejecutar(_actor(usuario), id)
    return [FirmaSalida.desde_vista(v) for v in vistas]


@router.post(
    "/{id}/firmas",
    response_model=RequerimientoSalida,
    status_code=status.HTTP_201_CREATED,
    tags=[FIRMAS],
    **documentar(
        resumen="Firmar o rechazar en mi nivel",
        descripcion="Registra la decisión del nivel que tiene la solicitud, con firma digital. "
        "Después de la conformidad, las reglas de la configuración la llevan al COLOGE, al almacén "
        "o a la aprobación automática. Rechazar exige un motivo. Siempre hay que confirmar que se "
        "revisó el documento (`documento_revisado`).",
        roles=(
            Rol.COMANDANTE_UNIDAD,
            Rol.JEFE_LOGISTICA_GU,
            Rol.JEFE_LOGISTICA_COLOGE,
            Rol.JEFE_ALMACEN,
        ),
        alcance="Cada uno firma solo su nivel y solo las solicitudes que le corresponden.",
        cuando="según el rol: el comandante, en `PENDIENTE_VB_UNIDAD`; la División/Brigada, en "
        "`PENDIENTE_CONFORMIDAD`; el COLOGE, en `PENDIENTE_AUTORIZACION_COLOGE`; el jefe de "
        "almacén, en `PENDIENTE_APROBACION`.",
        errores={
            401: E401,
            403: E403,
            404: "la solicitud no existe, es de otro órgano o aún no llega a su nivel (se responde "
            "igual, para no revelar que existe).",
            409: "el estado no corresponde a su nivel (`TRANSICION_NO_PERMITIDA`), su nivel ya "
            f"firmó (`NIVEL_YA_FIRMADO`) o {_CONCURRENTE}",
            422: "falta el motivo del rechazo, no confirmó que revisó el documento u otro dato es "
            "inválido.",
        },
        trazabilidad="HU03, HU04, HU05, HU06, RF03, RF04, RF05.",
        entradas=ejemplos.FIRMAR_ENTRADA,
        salida=(201, ejemplos.FIRMAR_SALIDA),
    ),
)
def firmar(
    id: uuid.UUID,
    entrada: DecisionFirmaEntrada,
    usuario: UsuarioActual = Depends(solo_firmantes),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_firmar(uow.sesion).ejecutar(actor, id, entrada.decision, entrada.motivo)
        vista = construir_consultar(uow.sesion).detalle(actor, id)
    avisar_cambios()  # tras el commit (006, US6)
    return RequerimientoSalida.desde_vista(vista)


# --- Despacho (US3) ---


@router.post(
    "/{id}/despacho",
    response_model=RequerimientoSalida,
    status_code=status.HTTP_201_CREATED,
    tags=[DESPACHO],
    **documentar(
        resumen="Despachar una solicitud aprobada",
        descripcion="Registra la cantidad enviada de cada material y la descuenta del stock. Se "
        "puede enviar menos de lo solicitado, pero no más. O se registra todo o no se registra "
        "nada.",
        roles=(Rol.ALMACENERO,),
        alcance="Solo con las solicitudes de su almacén.",
        cuando="solo si la solicitud está en `APROBADA`. Pasa a `EN_TRANSITO`.",
        errores={
            401: E401,
            403: E403,
            404: "la solicitud no existe, es de otro almacén o aún no llega al suyo (se responde "
            "igual, para no revelar que existe).",
            409: "la solicitud no está aprobada, el stock no alcanza (`STOCK_INSUFICIENTE`) o "
            f"{_CONCURRENTE}",
            422: "faltan materiales, se repiten, se supera lo solicitado o todo va en 0.",
        },
        trazabilidad="HU07, RF06.",
        entradas=ejemplos.DESPACHAR_ENTRADA,
        salida=(201, ejemplos.DESPACHAR_SALIDA),
    ),
)
def despachar(
    id: uuid.UUID,
    entrada: DespachoEntrada,
    usuario: UsuarioActual = Depends(solo_almacenero),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_despachar(uow.sesion).ejecutar(actor, id, entrada.a_cantidades())
        vista = construir_consultar(uow.sesion).detalle(actor, id)
    avisar_cambios()  # tras el commit (006, US6)
    return RequerimientoSalida.desde_vista(vista)


# --- Acta de recepción y verificación (US4) ---


@router.post(
    "/{id}/acta",
    response_model=ActaSalida,
    status_code=status.HTTP_201_CREATED,
    tags=[ACTA],
    **documentar(
        resumen="Firmar el acta de recepción",
        descripcion="Registra lo que llegó de cada material, con sus observaciones, y lo firma "
        "digitalmente. El acta no se puede modificar después.",
        roles=(Rol.OFICIAL_LOGISTICA,),
        alcance=_SU_UNIDAD,
        cuando="solo si la solicitud está en `EN_TRANSITO`. Pasa a `CONFIRMADA`.",
        errores={
            401: E401,
            403: E403,
            404: E404,
            409: f"la solicitud no está en tránsito, el acta ya se firmó o {_CONCURRENTE}",
            422: "faltan materiales, se repiten o alguna cantidad no es válida.",
        },
        trazabilidad="HU08, RF05, RF07.",
        entradas=ejemplos.ACTA_ENTRADA,
        salida=(201, ejemplos.ACTA_SALIDA),
    ),
)
def firmar_acta(
    id: uuid.UUID,
    entrada: ActaEntrada,
    usuario: UsuarioActual = Depends(solo_oficial),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> ActaSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_confirmar_recepcion(uow.sesion).ejecutar(actor, id, entrada.a_recepcion())
        vista = construir_consultar_acta(uow.sesion).ejecutar(actor, id)
    avisar_cambios()  # tras el commit (006, US6)
    return ActaSalida.desde_vista(vista)


@router.get(
    "/{id}/acta",
    response_model=ActaSalida,
    tags=[ACTA],
    **documentar(
        resumen="Ver el acta de recepción",
        descripcion="Muestra lo despachado, lo recibido, las diferencias y la firma del acta.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="cuando la solicitud está en `CONFIRMADA`, es decir, con el acta firmada.",
        errores={
            401: E401,
            404: "la solicitud no existe, es de otro órgano (se responde igual, para no revelar "
            "que existe) o todavía no tiene acta.",
            422: E422_ID,
        },
        trazabilidad="HU08, RF07, RF08.",
        salida=(200, ejemplos.ACTA_SALIDA),
    ),
)
def consultar_acta(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> ActaSalida:
    with fabrica_uow() as uow:
        vista = construir_consultar_acta(uow.sesion).ejecutar(_actor(usuario), id)
    return ActaSalida.desde_vista(vista)


@router.get(
    "/{id}/verificacion",
    response_model=VerificacionSalida,
    tags=[DOCUMENTOS],
    **documentar(
        resumen="Comprobar que las firmas siguen íntegras",
        descripcion="Compara cada firma con los datos actuales de la solicitud. Responde `INTEGRA` "
        "si nada cambió, o `ALTERADA` si algún dato firmado fue modificado. Para comprobar un "
        "archivo PDF, use «Comprobar si un PDF es auténtico».",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="en cualquier estado que el usuario pueda ver.",
        errores=_LECTURA,
        trazabilidad="HU12, RF05, EQ-02.",
        salida=(200, ejemplos.VERIFICACION_SALIDA),
    ),
)
def verificar(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> VerificacionSalida:
    with fabrica_uow() as uow:
        vista = construir_verificar(uow.sesion).ejecutar(_actor(usuario), id)
    return VerificacionSalida.desde_vista(vista)


# --- Documento oficial (incremento 002, US1 y US4) ---


@router.get(
    "/{id}/documento",
    response_model=DocumentoSalida,
    tags=[DOCUMENTOS],
    **documentar(
        resumen="Ver el documento oficial de la solicitud",
        descripcion="Entrega el encabezado, los materiales y los sellos de las firmas: los mismos "
        "datos que imprime el PDF. Es lo que cada firmante revisa antes de decidir.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="en cualquier estado que el usuario pueda ver.",
        errores=_LECTURA,
        trazabilidad="HU03, HU04, HU05, RF05.",
    ),
)
def documento(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> DocumentoSalida:
    with fabrica_uow() as uow:
        vista = construir_consultar_documento(uow.sesion).ejecutar(_actor(usuario), id)
    return DocumentoSalida.desde_vista(vista)


_E409_PDF = (
    "la solicitud todavía no tiene firmas (`SIN_FIRMAS`), o el archivo guardado no coincide con su "
    "huella y no se entrega (`DOCUMENTO_INCONSISTENTE`)."
)
_RESPUESTA_PDF = {
    200: {
        "content": {"application/pdf": {}},
        "description": "El PDF emitido, con la cabecera X-Codigo-Verificacion",
    }
}


def _respuesta_pdf(pdf) -> Response:
    return Response(
        content=pdf.contenido,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{pdf.nombre_archivo}"',
            "X-Codigo-Verificacion": pdf.codigo_verificacion,
            "Cache-Control": "no-store",
        },
    )


@router.get(
    "/{id}/documento.pdf",
    response_class=Response,
    tags=[DOCUMENTOS],
    **documentar(
        resumen="Descargar el PDF firmado de la solicitud",
        descripcion="Entrega el PDF con los sellos y su código de verificación. Mientras no haya "
        "una firma nueva, siempre es el mismo archivo.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="cuando la solicitud ya tiene al menos una firma.",
        errores={**_LECTURA, 409: _E409_PDF},
        trazabilidad="RF05, EQ-02, ADR-004, ADR-010.",
        respuestas=_RESPUESTA_PDF,
    ),
)
def documento_pdf(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> Response:
    with fabrica_uow() as uow:
        pdf = construir_descargar_pdf(uow.sesion).ejecutar(_actor(usuario), id)
    return _respuesta_pdf(pdf)


@router.get(
    "/{id}/acta/documento",
    response_model=DocumentoSalida,
    tags=[DOCUMENTOS],
    **documentar(
        resumen="Ver el documento del acta",
        descripcion="Entrega, por cada material, lo despachado, lo recibido y la observación, con "
        "el sello de quien firmó el acta.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="cuando la solicitud está en `CONFIRMADA`, es decir, con el acta firmada.",
        errores={
            401: E401,
            404: "la solicitud no existe, es de otro órgano (se responde igual, para no revelar "
            "que existe) o todavía no tiene acta.",
            422: E422_ID,
        },
        trazabilidad="HU08, RF05, RF07.",
    ),
)
def documento_acta(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> DocumentoSalida:
    with fabrica_uow() as uow:
        vista = construir_consultar_documento(uow.sesion).ejecutar(
            _actor(usuario), id, TipoDocumento.ACTA
        )
    return DocumentoSalida.desde_vista(vista)


@router.get(
    "/{id}/acta/documento.pdf",
    response_class=Response,
    tags=[DOCUMENTOS],
    **documentar(
        resumen="Descargar el PDF firmado del acta",
        descripcion="Entrega el PDF del acta, con un código de verificación propio, distinto del "
        "de la solicitud.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="cuando la solicitud está en `CONFIRMADA`, es decir, con el acta firmada.",
        errores={
            401: E401,
            404: "la solicitud no existe, es de otro órgano (se responde igual, para no revelar "
            "que existe) o todavía no tiene acta.",
            409: "el archivo guardado no coincide con su huella y no se entrega "
            "(`DOCUMENTO_INCONSISTENTE`).",
            422: E422_ID,
        },
        trazabilidad="HU08, RF05, RF07.",
        respuestas=_RESPUESTA_PDF,
    ),
)
def documento_acta_pdf(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> Response:
    with fabrica_uow() as uow:
        pdf = construir_descargar_pdf(uow.sesion).ejecutar(_actor(usuario), id, TipoDocumento.ACTA)
    return _respuesta_pdf(pdf)


# --- Línea de tiempo (US5) ---


@router.get(
    "/{id}/historial",
    response_model=list[EntradaHistorialSalida],
    tags=[SOLICITUDES],
    **documentar(
        resumen="Ver la línea de tiempo de una solicitud",
        descripcion="Muestra en orden cada acción, con la persona, su rol, su órgano, la fecha y "
        "el motivo. Una aprobación automática indica la regla que se aplicó. El historial no se "
        "puede modificar ni borrar.",
        roles=TODOS,
        alcance=_VISIBLES,
        cuando="en cualquier estado que el usuario pueda ver.",
        errores=_LECTURA,
        trazabilidad="HU02, RF08, EQ-08.",
    ),
)
def historial(
    id: uuid.UUID,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> list[EntradaHistorialSalida]:
    with fabrica_uow() as uow:
        vistas = construir_consultar_historial(uow.sesion).ejecutar(_actor(usuario), id)
    return [EntradaHistorialSalida.desde_vista(v) for v in vistas]


# --- Anulación (US6) ---


@router.post(
    "/{id}/anular",
    response_model=RequerimientoSalida,
    tags=[SOLICITUDES],
    **documentar(
        resumen="Anular un borrador",
        descripcion="Cancela la solicitud con un motivo. No se borra: queda en `ANULADA`, con el "
        "motivo en el historial.",
        roles=(Rol.OFICIAL_LOGISTICA,),
        alcance=_SU_UNIDAD,
        cuando="solo si la solicitud está en `BORRADOR`.",
        errores={
            401: E401,
            403: E403,
            404: E404,
            409: f"la solicitud ya fue enviada o anulada, o {_CONCURRENTE}",
            422: "falta el motivo, o tiene menos de 5 caracteres.",
        },
        trazabilidad="HU02, RF02, RN06.",
        entradas={"Con motivo": {"motivo": "La unidad ya no necesita el material"}},
    ),
)
def anular(
    id: uuid.UUID,
    entrada: MotivoEntrada,
    usuario: UsuarioActual = Depends(solo_oficial),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> RequerimientoSalida:
    actor = _actor(usuario)
    with fabrica_uow() as uow:
        construir_anular(uow.sesion).ejecutar(actor, id, entrada.motivo)
        vista = construir_consultar(uow.sesion).detalle(actor, id)
    avisar_cambios()  # tras el commit (006, US6)
    return RequerimientoSalida.desde_vista(vista)
