"""Endpoints del catálogo (contracts/openapi.yaml → /api/v1/catalogo)."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Body, Depends, Response
from pydantic import BaseModel, ConfigDict

from app.core.documentacion import CATALOGO, E401, E403, E422, TODOS, documentar
from app.core.seguridad import UsuarioActual, requiere_rol, usuario_actual
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.catalog.aplicacion.consultar_catalogo import SEGUNDOS_CACHE
from app.modules.catalog.aplicacion.gestionar_items import Administrador, DatosItem
from app.modules.catalog.dominio.tipos import Categoria
from app.modules.catalog.infraestructura.dependencias import (
    construir_consulta_catalogo,
    construir_gestionar_items,
    invalidar_cache_catalogo,
)
from app.modules.identity.dominio.rol import Rol

router = APIRouter(prefix="/api/v1/catalogo", tags=[CATALOGO])


class ItemSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: str  # decimal como texto, p. ej. "35.50"
    activo: bool = True


@router.get(
    "/items",
    response_model=list[ItemSalida],
    **documentar(
        resumen="Ver los materiales que se pueden pedir",
        descripcion="Lista los materiales activos, con su unidad de medida y su valor. Se puede "
        "filtrar por categoría. El `id` de cada uno se usa al registrar una solicitud. El "
        "administrador puede pedir también los desactivados con `incluir_inactivos=true`; para "
        "los demás roles ese parámetro no cambia nada.",
        roles=TODOS,
        cuando="en cualquier momento. La lista puede tardar hasta 5 minutos en mostrar un cambio.",
        errores={401: E401, 422: "la categoría no es válida."},
        trazabilidad="HU02, RF02.",
    ),
)
def listar_items(
    response: Response,
    categoria: Categoria | None = None,
    incluir_inactivos: bool = False,
    usuario: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> list[ItemSalida]:
    todos = incluir_inactivos and usuario.rol == Rol.ADMINISTRADOR
    with fabrica_uow() as uow:
        consulta = construir_consulta_catalogo(uow.sesion)
        items = consulta.todos_los_items(categoria) if todos else consulta.items_activos(categoria)
    if not todos:
        response.headers["Cache-Control"] = f"private, max-age={SEGUNDOS_CACHE}"
    return [_salida(i) for i in items]


def _salida(i) -> ItemSalida:
    return ItemSalida(
        id=i.id,
        codigo=i.codigo,
        nombre=i.nombre,
        categoria=i.categoria,
        unidad_medida=i.unidad_medida,
        valor_unitario=f"{i.valor_unitario:.2f}",
        activo=i.activo,
    )


# --- Gestión de ítems del administrador (incremento 006, HU11, RF10) ---

solo_administrador = requiere_rol(Rol.ADMINISTRADOR)
E409_DUPLICADO = "`CODIGO_DUPLICADO`: ya existe un ítem con ese código."
E404_ITEM = "el ítem no existe."


def _administrador(usuario: UsuarioActual) -> Administrador:
    return Administrador(id=usuario.id, rol=usuario.rol, organo_id=usuario.organo_id)


class ItemNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: Decimal


class CambiosItem(BaseModel):
    """Cambios parciales. ``codigo`` y ``categoria`` se aceptan solo para responder 422
    ``CAMPO_NO_EDITABLE`` con un mensaje claro."""

    model_config = ConfigDict(extra="forbid")
    nombre: str | None = None
    unidad_medida: str | None = None
    valor_unitario: Decimal | None = None
    codigo: str | None = None
    categoria: str | None = None


EJEMPLO_NUEVO = {
    "codigo": "INT-011",
    "nombre": "Linterna táctica",
    "categoria": "INTENDENCIA",
    "unidad_medida": "unidad",
    "valor_unitario": "95.00",
}


@router.post(
    "/items",
    response_model=ItemSalida,
    status_code=201,
    **documentar(
        resumen="Registrar un ítem en el catálogo",
        descripcion="Agrega un material al catálogo, activo desde ese momento. Queda en la "
        "auditoría quién lo registró y con qué datos.",
        roles=(Rol.ADMINISTRADOR,),
        cuando="en cualquier momento. La lista de los demás usuarios lo muestra al instante.",
        errores={401: E401, 403: E403, 409: E409_DUPLICADO, 422: E422},
        trazabilidad="HU11, RF10 (incremento 006).",
    ),
)
def registrar_item(
    datos: ItemNuevo = Body(openapi_examples={"Nuevo ítem": {"value": EJEMPLO_NUEVO}}),
    usuario: UsuarioActual = Depends(solo_administrador),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> ItemSalida:
    with fabrica_uow() as uow:
        item = construir_gestionar_items(uow.sesion).registrar(
            _administrador(usuario), DatosItem(**datos.model_dump())
        )
    invalidar_cache_catalogo()
    return _salida(item)


@router.patch(
    "/items/{item_id}",
    response_model=ItemSalida,
    **documentar(
        resumen="Editar un ítem del catálogo",
        descripcion="Cambia el nombre, la unidad de medida o el valor de un ítem activo. El "
        "código y la categoría no se pueden cambiar. Las solicitudes ya registradas conservan "
        "sus montos.",
        roles=(Rol.ADMINISTRADOR,),
        cuando="mientras el ítem esté activo.",
        errores={
            401: E401,
            403: E403,
            404: E404_ITEM,
            409: "`ITEM_INACTIVO`: el ítem está desactivado.",
            422: "`CAMPO_NO_EDITABLE` si se intenta cambiar el código o la categoría; o un "
            "valor inválido.",
        },
        trazabilidad="HU11, RF10 (incremento 006).",
    ),
)
def editar_item(
    item_id: uuid.UUID,
    cambios: CambiosItem,
    usuario: UsuarioActual = Depends(solo_administrador),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> ItemSalida:
    enviados = cambios.model_dump(include=cambios.model_fields_set)
    with fabrica_uow() as uow:
        item = construir_gestionar_items(uow.sesion).editar(
            _administrador(usuario), item_id, enviados
        )
    invalidar_cache_catalogo()
    return _salida(item)


@router.post(
    "/items/{item_id}/desactivar",
    response_model=ItemSalida,
    **documentar(
        resumen="Desactivar un ítem del catálogo",
        descripcion="El ítem deja de aparecer en el catálogo y no se puede pedir en solicitudes "
        "nuevas. Las solicitudes que ya lo tienen siguen su curso.",
        roles=(Rol.ADMINISTRADOR,),
        cuando="mientras el ítem esté activo. En esta versión no se reactiva.",
        errores={
            401: E401,
            403: E403,
            404: E404_ITEM,
            409: "`ITEM_INACTIVO`: el ítem ya estaba desactivado.",
            422: "el identificador del ítem no tiene un formato válido.",
        },
        trazabilidad="HU11, RF10 (incremento 006).",
    ),
)
def desactivar_item(
    item_id: uuid.UUID,
    usuario: UsuarioActual = Depends(solo_administrador),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> ItemSalida:
    with fabrica_uow() as uow:
        item = construir_gestionar_items(uow.sesion).desactivar(_administrador(usuario), item_id)
    invalidar_cache_catalogo()
    return _salida(item)
