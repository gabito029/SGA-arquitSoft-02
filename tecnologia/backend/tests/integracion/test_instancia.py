"""T028 de 006 — ``X-Instancia`` en toda respuesta de la API (contracts/operacion.md §4)."""

import socket
import uuid

import pytest

ESPERADA = socket.gethostname()


@pytest.mark.parametrize(
    ("metodo", "ruta", "cuerpo", "usuario", "codigo"),
    [
        ("GET", "/health", None, None, 200),
        ("GET", "/openapi.json", None, None, 200),
        ("GET", "/api/v1/catalogo/items", None, "oficial.bim11", 200),
        ("GET", "/api/v1/reportes/panel-almacen", None, None, 401),
        ("GET", "/api/v1/reportes/panel-almacen", None, "auditor", 403),
        ("GET", f"/api/v1/requerimientos/{uuid.uuid4()}", None, "auditor", 404),
        ("POST", "/api/v1/requerimientos", {"items": []}, "oficial.bim11", 422),
    ],
)
def test_toda_respuesta_dice_que_instancia_la_atendio(
    cliente, login, metodo, ruta, cuerpo, usuario, codigo
):
    cabeceras = login(usuario) if usuario else {}
    respuesta = cliente.request(metodo, ruta, json=cuerpo, headers=cabeceras)
    assert respuesta.status_code == codigo, respuesta.text
    assert respuesta.headers["x-instancia"] == ESPERADA
