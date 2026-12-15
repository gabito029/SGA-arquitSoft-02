"""Documentación OpenAPI de la API (Swagger UI en /docs): textos, roles y ejemplos.

Cada endpoint declara aquí, con ``documentar``, sus roles, cuándo se puede usar y sus errores. La
tabla de roles de la portada sale de esas mismas declaraciones. Es solo documentación: el permiso
lo exige ``requiere_rol`` (``core/seguridad.py``), y una prueba compara ambos.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from fastapi import APIRouter
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict

TITULO = "SGA — API de Gestión de Almacén con Firma Digital"
VERSION = "1.0.0"

SESION = "Sesión"
CATALOGO = "Catálogo"
SOLICITUDES = "Solicitudes"
FIRMAS = "Firmas del conducto regular"
DESPACHO = "Despacho e inventario"
ACTA = "Acta de recepción"
DOCUMENTOS = "Documentos y verificación"
SALUD = "Salud"

# Swagger UI muestra las secciones en este orden, que es el del flujo.
ETIQUETAS = [
    {"name": SESION, "description": "Inicie sesión y consulte su rol y su órgano. Empiece aquí."},
    {"name": CATALOGO, "description": "Los materiales que se pueden pedir."},
    {
        "name": SOLICITUDES,
        "description": "La unidad registra, edita, envía o anula su solicitud. Cada usuario sigue "
        "las que le corresponden.",
    },
    {
        "name": FIRMAS,
        "description": "Cada nivel firma o rechaza cuando le toca: comandante de la unidad, "
        "División/Brigada, COLOGE (cuando corresponde) y almacén.",
    },
    {
        "name": DESPACHO,
        "description": "El almacén consulta su stock y despacha lo aprobado.",
    },
    {"name": ACTA, "description": "La unidad firma lo que recibió y la solicitud queda cerrada."},
    {
        "name": DOCUMENTOS,
        "description": "Documento oficial, PDF firmado y comprobación de que nada fue alterado.",
    },
    {"name": SALUD, "description": "Estado del servicio, para el monitoreo."},
]

# Rol → (nombre, nombre corto para la tabla). Los valores son los de ``identity.dominio.rol.Rol``.
ROLES: dict[str, tuple[str, str]] = {
    "OFICIAL_LOGISTICA": ("Oficial de logística de la unidad", "Oficial"),
    "COMANDANTE_UNIDAD": ("Comandante de la unidad", "Comandante"),
    "JEFE_LOGISTICA_GU": ("Jefe de logística de la División/Brigada", "División/ Brigada"),
    "JEFE_LOGISTICA_COLOGE": ("Jefe de logística del COLOGE", "COLOGE"),
    "JEFE_ALMACEN": ("Jefe de almacén", "Jefe de almacén"),
    "ALMACENERO": ("Almacenero", "Almacenero"),
    "AUDITOR": ("Auditor", "Auditor"),
    "ADMINISTRADOR": ("Administrador general", "Administrador"),
}
TODOS = tuple(ROLES)
CLAVE_ROLES = "x-roles-permitidos"

PORTADA = """
El SGA lleva el pedido de materiales de una unidad del Ejército desde que se registra hasta que se
recibe. Reemplaza los oficios en papel: cada nivel firma digitalmente, el almacén descuenta su
stock y cualquier cambio posterior en un documento firmado se detecta.

## Cómo autenticarse

1. Abra **Sesión → Iniciar sesión**, pulse *Try it out* y envíe su usuario y su contraseña.
2. Copie el valor de `access_token` de la respuesta.
3. Pulse **Authorize**, arriba a la derecha, pegue el token (sin escribir "Bearer") y confirme.

Desde ese momento, cada petición lleva su sesión. Cuando vence, la API responde 401 y hay que
iniciar sesión otra vez.

## El conducto regular, paso a paso

| Paso | Quién | Qué hace | La solicitud queda en |
|---|---|---|---|
| 1 | Oficial de logística de la unidad | Registra la solicitud | `BORRADOR` |
| 2 | Oficial de logística de la unidad | La envía | `PENDIENTE_VB_UNIDAD` |
| 3 | Comandante de la unidad | Da el visto bueno | `PENDIENTE_CONFORMIDAD` |
| 4 | Jefe de logística de la División/Brigada | Da la conformidad | Según las reglas de abajo |
| 5 | Jefe de logística del COLOGE (cuando corresponde) | Autoriza | `PENDIENTE_APROBACION` |
| 6 | Jefe de almacén | Aprueba la atención | `APROBADA` |
| 7 | Almacenero | Despacha y descuenta el stock | `EN_TRANSITO` |
| 8 | Oficial de logística de la unidad | Firma el acta de recepción | `CONFIRMADA` |

Después de la conformidad, las reglas de la configuración deciden el camino:

- **Material de guerra o monto alto:** pasa al COLOGE (`PENDIENTE_AUTORIZACION_COLOGE`).
- **Intendencia de monto bajo:** queda `APROBADA` sin la firma del jefe de almacén, y el historial
  indica qué regla se aplicó.
- **Los demás casos:** pasa directamente al jefe de almacén (`PENDIENTE_APROBACION`).

Quien firma un nivel también puede rechazar con un motivo: la solicitud termina en `RECHAZADA`. El
oficial puede anular su borrador, que termina en `ANULADA`.

## Quién puede hacer qué

**Sí** significa que el rol puede usar el endpoint. Además, cada usuario solo alcanza las
solicitudes que le corresponden (ver la tabla siguiente).

{tabla}

## Qué solicitudes alcanza cada rol

| Rol | Solicitudes que ve | Qué firma o registra |
|---|---|---|
| Oficial de logística (`OFICIAL_LOGISTICA`) | Las de su unidad, incluidos los borradores | \
Registro, envío, anulación y acta |
| Comandante (`COMANDANTE_UNIDAD`) | Las enviadas de su unidad | Visto bueno |
| División/Brigada (`JEFE_LOGISTICA_GU`) | Las enviadas de sus unidades | Conformidad |
| COLOGE (`JEFE_LOGISTICA_COLOGE`) | Las que llegaron a su nivel, de cualquier División/Brigada | \
Autorización |
| Jefe de almacén (`JEFE_ALMACEN`) | Las que llegaron a su almacén | Aprobación |
| Almacenero (`ALMACENERO`) | Las que llegaron a su almacén | Despacho |
| Auditor (`AUDITOR`) | Todas las enviadas | Nada: solo consulta y verifica |
| Administrador general (`ADMINISTRADOR`) | Ninguna | Gestión del catálogo de ítems |

## Varias instancias

La API corre en varias instancias detrás de Nginx (mínimo 2, hasta 4 según la carga). Cada
respuesta trae la cabecera `X-Instancia` con el identificador de la instancia que la atendió.
Si una instancia cae, las consultas se reintentan en otra; un registro, una firma o un despacho
nunca se reintentan solos.

Una solicitud que no le corresponde responde **404**, igual que si no existiera: así nadie puede
averiguar qué solicitudes tienen los demás órganos.

## Errores

Todos los errores tienen la misma forma: `codigo` (para el programa), `mensaje` (para la persona) y
`detalles` (el campo y el motivo, cuando los datos son inválidos).

| Código | Qué significa |
|---|---|
| 401 | No hay sesión, o venció |
| 403 | Su rol no puede realizar esa acción |
| 404 | No existe, o es de otro órgano |
| 409 | El estado de la solicitud no lo permite |
| 422 | Los datos enviados son inválidos |
"""


class DetalleErrorSalida(BaseModel):
    campo: str
    mensaje: str


class ErrorSalida(BaseModel):
    """Forma de todos los errores de la API."""

    model_config = ConfigDict(title="Error")

    codigo: str
    mensaje: str
    detalles: list[DetalleErrorSalida] = []


E401 = "sin sesión, o la sesión venció."
E403 = "su rol no puede realizar esta acción."
E404 = "la solicitud no existe o es de otro órgano (se responde igual, para no revelar que existe)."
E422 = "los datos enviados son inválidos; la respuesta indica el campo y el motivo."
E422_ID = "el identificador de la solicitud no tiene un formato válido."

_EJEMPLOS_ERROR: dict[int, dict[str, Any]] = {
    401: {
        "codigo": "NO_AUTENTICADO",
        "mensaje": "Debe iniciar sesión para continuar.",
        "detalles": [],
    },
    403: {
        "codigo": "SIN_PERMISO",
        "mensaje": "Su rol no permite realizar esta acción.",
        "detalles": [],
    },
    404: {
        "codigo": "NO_ENCONTRADO",
        "mensaje": "La solicitud no existe o no pertenece a su jurisdicción.",
        "detalles": [],
    },
    409: {
        "codigo": "TRANSICION_NO_PERMITIDA",
        "mensaje": "La acción no está permitida en el estado actual del requerimiento.",
        "detalles": [],
    },
    422: {
        "codigo": "VALIDACION",
        "mensaje": "Los datos enviados no son válidos.",
        "detalles": [{"campo": "nombre_del_campo", "mensaje": "Este campo es obligatorio."}],
    },
}


def _texto_roles(roles: Sequence[str] | None, alcance: str) -> str:
    if roles is None:
        quienes = "cualquiera; no necesita iniciar sesión"
    elif set(roles) == set(TODOS):
        quienes = "todos los roles, con la sesión iniciada"
    else:
        quienes = ", ".join(f"{ROLES[str(r)][0]} (`{r}`)" for r in roles)
    return f"{quienes}. {alcance}".strip()


def documentar(
    *,
    resumen: str,
    descripcion: str,
    roles: Sequence[str] | None,
    cuando: str,
    errores: Mapping[int, str],
    trazabilidad: str,
    alcance: str = "",
    entradas: Mapping[str, Any] | None = None,
    salida: tuple[int, Any] | None = None,
    mensajes_error: Mapping[int, str] | None = None,
    respuestas: Mapping[int, dict[str, Any]] | None = None,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Argumentos de documentación para el decorador de un endpoint (``**documentar(...)``).

    ``roles``: None si no exige sesión. ``alcance``: qué datos ve cada rol. ``entradas``: ejemplos
    del cuerpo (título → valor). ``salida``: (código HTTP, ejemplo de la respuesta).
    ``mensajes_error``: el mensaje del ejemplo de un error, si no es el habitual.
    """
    lineas_error = "\n".join(f"- **{codigo}**: {texto}" for codigo, texto in errores.items())
    if not errores:
        lineas_error = "- Ninguno propio de este endpoint."
    texto = (
        f"{descripcion}\n\n"
        f"**Roles permitidos:** {_texto_roles(roles, alcance)}\n\n"
        f"**Cuándo se puede usar:** {cuando}\n\n"
        f"**Errores:**\n\n{lineas_error}\n\n"
        f"**Trazabilidad:** {trazabilidad}"
    )
    mensajes = mensajes_error or {}
    todas: dict[int | str, dict[str, Any]] = {
        codigo: {
            "model": ErrorSalida,
            "description": texto_error[0].upper() + texto_error[1:],
            "content": {
                "application/json": {
                    "example": {
                        **_EJEMPLOS_ERROR[codigo],
                        **({"mensaje": mensajes[codigo]} if codigo in mensajes else {}),
                    }
                }
            },
        }
        for codigo, texto_error in errores.items()
    }
    todas.update(respuestas or {})
    if salida is not None:
        codigo, ejemplo = salida
        todas[codigo] = {
            "description": "Operación realizada",
            "content": {"application/json": {"example": ejemplo}},
        }
    openapi_extra: dict[str, Any] = {
        CLAVE_ROLES: [] if roles is None else [str(r) for r in roles],
        **(extra or {}),
    }
    if entradas:
        openapi_extra["requestBody"] = {
            "content": {
                "application/json": {
                    "examples": {
                        f"ejemplo{n}": {"summary": titulo, "value": valor}
                        for n, (titulo, valor) in enumerate(entradas.items(), start=1)
                    }
                }
            }
        }
    return {
        "summary": resumen,
        "description": texto,
        "responses": todas,
        "openapi_extra": openapi_extra,
    }


def portada(routers: Iterable[APIRouter]) -> str:
    """Descripción general, con la tabla de roles × endpoints que declaran los routers."""
    orden = [e["name"] for e in ETIQUETAS]
    rutas = [r for router in routers for r in router.routes if isinstance(r, APIRoute)]
    rutas.sort(key=lambda r: orden.index(str(r.tags[0])))
    cortos = " | ".join(corto for _, corto in ROLES.values())
    filas = [f"| Acción | Endpoint | {cortos} |", "|---" * (len(ROLES) + 2) + "|"]
    for ruta in rutas:
        permitidos = (ruta.openapi_extra or {})[CLAVE_ROLES]
        publico = not permitidos
        celdas = " | ".join("Sí" if publico or rol in permitidos else "—" for rol in ROLES)
        metodo = next(iter(ruta.methods))
        accion = f"{ruta.summary} (sin sesión)" if publico else ruta.summary
        filas.append(f"| {accion} | `{metodo} {ruta.path}` | {celdas} |")
    return PORTADA.replace("{tabla}", "\n".join(filas)).strip()
