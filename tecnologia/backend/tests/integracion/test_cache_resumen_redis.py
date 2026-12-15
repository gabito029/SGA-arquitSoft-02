"""T048 de 006 — Caché del resumen con un Redis real (US6; contracts/operacion.md §5).

Se omite si no hay ``REDIS_URL_TEST`` (en el CI hay un servicio Redis), como test_cache_redis_real.
"""

import json
import os

import pytest
import redis

from app.core.config import obtener_configuracion
from app.modules.reports.infraestructura.cache_resumen import CLAVE_GENERACION, PREFIJO
from tests.integracion.apoyo import crear_enviada, firmar

URL = os.environ.get("REDIS_URL_TEST")
pytestmark = pytest.mark.skipif(not URL, reason="Falta REDIS_URL_TEST (Redis real)")

RESUMEN = "/api/v1/reportes/resumen"
PANEL = "/api/v1/reportes/panel-almacen"


@pytest.fixture
def redis_real(monkeypatch):
    configuracion = obtener_configuracion()
    monkeypatch.setattr(configuracion, "cache_backend", "redis")
    monkeypatch.setattr(configuracion, "redis_url", URL)
    monkeypatch.setattr(configuracion, "resumen_cache_activa", True)
    cliente = redis.Redis.from_url(URL)
    for clave in cliente.scan_iter(match="sga:resumen:*"):
        cliente.delete(clave)
    yield cliente
    for clave in cliente.scan_iter(match="sga:resumen:*"):
        cliente.delete(clave)


def claves_resumen(cliente) -> list[bytes]:
    return list(cliente.scan_iter(match=PREFIJO + "*"))


def test_una_firma_se_ve_en_el_siguiente_resumen(cliente, login, redis_real):
    rid = crear_enviada(cliente, login)
    antes = cliente.get(RESUMEN, headers=login("jlog.1de")).json()
    assert antes["esperan_mi_firma"] == 0
    assert len(claves_resumen(redis_real)) == 1  # quedó en la caché

    assert firmar(cliente, login, rid, "cmdte.bim11").status_code == 201
    assert int(redis_real.get(CLAVE_GENERACION)) >= 1
    despues = cliente.get(RESUMEN, headers=login("jlog.1de")).json()
    assert despues["esperan_mi_firma"] == 1
    comandante = cliente.get(RESUMEN, headers=login("cmdte.bim11")).json()
    assert comandante["firmadas"] == 1


def test_el_envio_invalida_y_la_cache_solo_guarda_enteros(cliente, login, redis_real):
    assert cliente.get(RESUMEN, headers=login("cmdte.bim11")).json()["total"] == 0
    crear_enviada(cliente, login)
    assert cliente.get(RESUMEN, headers=login("cmdte.bim11")).json()["esperan_mi_firma"] == 1
    for clave in claves_resumen(redis_real):
        dato = json.loads(redis_real.get(clave))
        valores = [*dato["totales_por_estado"].values(), dato["firmadas"], dato["rechazadas"]]
        assert set(dato) == {"totales_por_estado", "firmadas", "rechazadas"}
        assert all(type(n) is int for n in valores)


def test_el_panel_no_deja_claves_en_redis(cliente, login, redis_real):
    assert cliente.get(PANEL, headers=login("almacenero.sinte")).status_code == 200
    assert claves_resumen(redis_real) == []


def test_con_redis_detenido_el_resumen_responde_200(cliente, login, monkeypatch):
    configuracion = obtener_configuracion()
    monkeypatch.setattr(configuracion, "cache_backend", "redis")
    # Un puerto donde no escucha nadie: equivale a un Redis detenido.
    monkeypatch.setattr(configuracion, "redis_url", "redis://127.0.0.1:1/0")
    crear_enviada(cliente, login)  # el aviso tras el commit tampoco debe fallar
    respuesta = cliente.get(RESUMEN, headers=login("cmdte.bim11"))
    assert respuesta.status_code == 200
    assert respuesta.json()["esperan_mi_firma"] == 1
