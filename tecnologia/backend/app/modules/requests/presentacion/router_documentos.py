"""Verificación de un PDF subido (incremento 002, US5; FR-016 a FR-019; EQ-02).

``POST /api/v1/documentos/verificacion`` recibe el archivo como cuerpo ``application/pdf`` (sin
multipart) y responde AUTENTICO o ALTERADO con el motivo. Lo ajeno responde 404, como en 001.
"""

from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool

from app.core.documentacion import DOCUMENTOS, E401, TODOS, documentar
from app.core.seguridad import UsuarioActual, usuario_actual
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.requests.infraestructura.dependencias import construir_verificar_pdf_subido
from app.modules.requests.presentacion import ejemplos
from app.modules.requests.presentacion.esquemas import VerificacionPdfSalida
from app.modules.requests.presentacion.router import _actor

router = APIRouter(prefix="/api/v1/documentos", tags=[DOCUMENTOS])


@router.post(
    "/verificacion",
    response_model=VerificacionPdfSalida,
    **documentar(
        resumen="Comprobar si un PDF es auténtico",
        descripcion="Suba un PDF emitido por el SGA. Responde `AUTENTICO` si el archivo es "
        "exactamente el que se emitió y sus firmas siguen íntegras. Cualquier cambio, aunque sea "
        "de un byte, da `ALTERADO` con el motivo.",
        roles=TODOS,
        alcance="Cada usuario verifica los documentos de las solicitudes que puede ver.",
        cuando="en cualquier momento, con un PDF de hasta 5 MB.",
        errores={
            401: E401,
            404: "el PDF es de una solicitud de otro órgano (se responde igual que si no "
            "existiera, para no revelarla).",
            422: "el archivo está vacío, no es un PDF o supera el tamaño máximo.",
        },
        trazabilidad="HU12, RF05, EQ-02.",
        salida=(200, ejemplos.VERIFICACION_PDF_SALIDA),
        extra={
            "requestBody": {
                "required": True,
                "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}},
            }
        },
    ),
)
async def verificar_pdf(
    request: Request,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> VerificacionPdfSalida:
    contenido = await request.body()

    def verificar():  # la base de datos es síncrona: fuera del bucle de eventos
        with fabrica_uow() as uow:
            vista = construir_verificar_pdf_subido(uow.sesion).ejecutar(_actor(usuario), contenido)
            return VerificacionPdfSalida.desde_vista(vista)

    return await run_in_threadpool(verificar)
