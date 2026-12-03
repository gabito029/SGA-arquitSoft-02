"""Endpoints de identidad (contracts/openapi.yaml → /api/v1/auth)."""

from fastapi import APIRouter, Depends

from app.core.documentacion import E422, SESION, TODOS, documentar
from app.core.seguridad import UsuarioActual, usuario_actual
from app.core.unidad_trabajo import FabricaUnidadTrabajo, obtener_fabrica_uow
from app.modules.identity.infraestructura.dependencias import (
    construir_consultar_perfil,
    construir_iniciar_sesion,
)
from app.modules.identity.presentacion.esquemas import (
    CredencialesEntrada,
    TokenSalida,
    UsuarioSalida,
)

router = APIRouter(prefix="/api/v1/auth", tags=[SESION])

_USUARIO_EJEMPLO = {
    "id": "24b412a7-1a83-51a4-8f0c-917b65b8db7a",
    "usuario": "oficial.bim11",
    "nombre_completo": "Oficial de logística BIM-11",
    "rol": "OFICIAL_LOGISTICA",
    "organo": {
        "id": "e886cf9d-eb68-5d4b-b503-dcf0ce5fca42",
        "codigo": "BIM-11",
        "nombre": "Batallón de Infantería Motorizado N.° 11",
    },
    "almacen_id": None,
}


@router.post(
    "/login",
    response_model=TokenSalida,
    **documentar(
        resumen="Iniciar sesión",
        descripcion="Comprueba el usuario y la contraseña, y entrega el token de la sesión. Copie "
        "`access_token` y péguelo en **Authorize** para usar los demás endpoints.",
        roles=None,
        cuando="en cualquier momento. `expira_en` indica cuántos segundos dura la sesión.",
        errores={401: "el usuario o la contraseña no son correctos.", 422: E422},
        mensajes_error={401: "Usuario o contraseña incorrectos."},
        trazabilidad="HU01, RF01.",
        entradas={
            "Oficial de logística": {"usuario": "oficial.bim11", "contrasena": "su-contraseña"}
        },
        salida=(
            200,
            {
                "access_token": "token-de-la-sesion",
                "token_type": "bearer",
                "expira_en": 3600,
                "usuario": _USUARIO_EJEMPLO,
            },
        ),
    ),
)
def iniciar_sesion(
    credenciales: CredencialesEntrada,
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> TokenSalida:
    with fabrica_uow() as uow:
        sesion = construir_iniciar_sesion(uow.sesion).ejecutar(
            credenciales.usuario, credenciales.contrasena
        )
    return TokenSalida(
        access_token=sesion.token,
        expira_en=sesion.expira_en,
        usuario=UsuarioSalida.desde_perfil(sesion.perfil),
    )


@router.get(
    "/me",
    response_model=UsuarioSalida,
    **documentar(
        resumen="Ver mis datos",
        descripcion="Muestra el nombre, el rol y el órgano de quien inició la sesión.",
        roles=TODOS,
        alcance="Cada usuario ve solo sus propios datos.",
        cuando="en cualquier momento, con la sesión iniciada.",
        errores={401: "sin sesión, la sesión venció o el usuario ya no está activo."},
        trazabilidad="HU01, RF01.",
        salida=(200, _USUARIO_EJEMPLO),
    ),
)
def usuario_autenticado(
    actual: UsuarioActual = Depends(usuario_actual),
    fabrica_uow: FabricaUnidadTrabajo = Depends(obtener_fabrica_uow),
) -> UsuarioSalida:
    with fabrica_uow() as uow:
        perfil = construir_consultar_perfil(uow.sesion).ejecutar(actual.id)
    return UsuarioSalida.desde_perfil(perfil)
