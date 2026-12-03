"""Endpoints del catálogo (contracts/openapi.yaml → /api/v1/catalogo)."""

import uuid

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.core.documentacion import CATALOGO, E401, TODOS, documentar
from app.core.seguridad import UsuarioActual, usuario_actual
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.catalog.aplicacion.consultar_catalogo import SEGUNDOS_CACHE
from app.modules.catalog.dominio.tipos import Categoria
from app.modules.catalog.infraestructura.dependencias import construir_consulta_catalogo

router = APIRouter(prefix="/api/v1/catalogo", tags=[CATALOGO])


class ItemSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: str  # decimal como texto, p. ej. "35.50"


@router.get(
    "/items",
    response_model=list[ItemSalida],
    **documentar(
        resumen="Ver los materiales que se pueden pedir",
        descripcion="Lista los materiales activos, con su unidad de medida y su valor. Se puede "
        "filtrar por categoría. El `id` de cada uno se usa al registrar una solicitud.",
        roles=TODOS,
        cuando="en cualquier momento. La lista puede tardar hasta 5 minutos en mostrar un cambio.",
        errores={401: E401, 422: "la categoría no es válida."},
        trazabilidad="HU02, RF02.",
    ),
)
def listar_items(
    response: Response,
    categoria: Categoria | None = None,
    _: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> list[ItemSalida]:
    with fabrica_uow() as uow:
        items = construir_consulta_catalogo(uow.sesion).items_activos(categoria)
    response.headers["Cache-Control"] = f"private, max-age={SEGUNDOS_CACHE}"
    return [
        ItemSalida(
            id=i.id,
            codigo=i.codigo,
            nombre=i.nombre,
            categoria=i.categoria,
            unidad_medida=i.unidad_medida,
            valor_unitario=f"{i.valor_unitario:.2f}",
        )
        for i in items
    ]
