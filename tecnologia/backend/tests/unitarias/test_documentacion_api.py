"""T024 de 005 [DOC] — La documentación OpenAPI es completa y dice la verdad sobre los roles.

Si se agrega un endpoint sin "Roles permitidos", o con roles distintos de los que exige el código,
estas pruebas fallan.
"""

import re

import pytest
from fastapi.routing import APIRoute
from pydantic import TypeAdapter

from app.core.documentacion import CLAVE_ROLES, ETIQUETAS, ROLES, TODOS
from app.core.seguridad import usuario_actual
from app.main import ROUTERS, app
from app.modules.identity.dominio.rol import Rol

ESQUEMA = app.openapi()
OPERACIONES = {
    f"{metodo.upper()} {ruta}": operacion
    for ruta, metodos in ESQUEMA["paths"].items()
    for metodo, operacion in metodos.items()
}
RUTAS = {
    f"{metodo} {ruta.path}": ruta
    for router in ROUTERS
    for ruta in router.routes
    if isinstance(ruta, APIRoute)
    for metodo in ruta.methods
}
CODIGOS_INTERNOS = re.compile(r"\b(FR-|HU\d|RF\d|RN\d|EQ-\d|ADR-|SC-\d|US\d)|research|data-model|§")


def roles_exigidos(ruta: APIRoute) -> list[str]:
    """Los roles que el código exige: los de ``requiere_rol``, todos con sesión, o ninguno."""
    pendientes, con_sesion = [ruta.dependant], False
    while pendientes:
        dependencia = pendientes.pop()
        llamada = dependencia.call
        if llamada is usuario_actual:
            con_sesion = True
        if getattr(llamada, "__qualname__", "").startswith("requiere_rol."):
            libres = dict(zip(llamada.__code__.co_freevars, llamada.__closure__, strict=True))
            return sorted(libres["permitidos"].cell_contents)
        pendientes.extend(dependencia.dependencies)
    return sorted(TODOS) if con_sesion else []


def test_se_revisan_todos_los_endpoints():
    assert len(OPERACIONES) >= 23
    assert set(OPERACIONES) == set(RUTAS)
    assert set(ROLES) == {str(r) for r in Rol}


@pytest.mark.parametrize("nombre", sorted(OPERACIONES))
def test_cada_endpoint_indica_roles_estado_errores_y_trazabilidad(nombre):
    operacion = OPERACIONES[nombre]
    descripcion = operacion.get("description", "")
    for seccion in ("Roles permitidos:", "Cuándo se puede usar:", "Errores:", "Trazabilidad:"):
        assert seccion in descripcion, f"{nombre} no tiene «{seccion}» en su descripción"
    assert descripcion.splitlines()[-1].startswith("**Trazabilidad:**")
    antes_de_trazabilidad = descripcion.split("**Trazabilidad:**")[0]
    assert not CODIGOS_INTERNOS.search(operacion["summary"] + antes_de_trazabilidad)
    for codigo in operacion["responses"]:
        assert codigo.startswith("2") or f"**{codigo}**" in descripcion


@pytest.mark.parametrize("nombre", sorted(RUTAS))
def test_los_roles_documentados_son_los_que_exige_el_codigo(nombre):
    ruta, operacion = RUTAS[nombre], OPERACIONES[nombre]
    exigidos = roles_exigidos(ruta)
    assert sorted(operacion[CLAVE_ROLES]) == exigidos
    assert ("401" in operacion["responses"]) == (bool(exigidos) or nombre.endswith("/login"))
    assert ("403" in operacion["responses"]) == (0 < len(exigidos) < len(TODOS))


def test_secciones_en_el_orden_del_flujo():
    esperadas = [
        "Sesión",
        "Catálogo",
        "Solicitudes",
        "Firmas del conducto regular",
        "Despacho e inventario",
        "Acta de recepción",
        "Documentos y verificación",
        "Salud",
    ]
    assert [e["name"] for e in ESQUEMA["tags"]] == esperadas
    assert all(e["description"] for e in ETIQUETAS)
    for operacion in OPERACIONES.values():
        assert len(operacion["tags"]) == 1
        assert operacion["tags"][0] in esperadas


def test_la_portada_explica_el_uso_y_tiene_la_tabla_de_roles():
    info = ESQUEMA["info"]
    assert info["title"] == "SGA — API de Gestión de Almacén con Firma Digital"
    assert info["version"] == "1.0.0"
    assert "Authorize" in info["description"]
    for nombre in OPERACIONES:
        assert f"`{nombre}`" in info["description"]


CON_EJEMPLOS = {
    "POST /api/v1/auth/login": "200",
    "POST /api/v1/requerimientos": "201",
    "POST /api/v1/requerimientos/{id}/firmas": "201",
    "POST /api/v1/requerimientos/{id}/despacho": "201",
    "POST /api/v1/requerimientos/{id}/acta": "201",
    "GET /api/v1/requerimientos/{id}/verificacion": "200",
    "POST /api/v1/documentos/verificacion": "200",
}


@pytest.mark.parametrize(("nombre", "codigo"), CON_EJEMPLOS.items())
def test_los_ejemplos_existen_y_cumplen_el_contrato(nombre, codigo):
    operacion, ruta = OPERACIONES[nombre], RUTAS[nombre]
    assert operacion["responses"][codigo]["content"]["application/json"]["example"]
    # El declarado: al generar el JSON, FastAPI quita los valores null.
    ejemplo = ruta.responses[int(codigo)]["content"]["application/json"]["example"]
    TypeAdapter(ruta.response_model).validate_python(ejemplo)
    if ruta.body_field is not None:
        ejemplos = operacion["requestBody"]["content"]["application/json"]["examples"]
        assert ejemplos
        for entrada in ejemplos.values():
            TypeAdapter(ruta.body_field.field_info.annotation).validate_python(entrada["value"])
