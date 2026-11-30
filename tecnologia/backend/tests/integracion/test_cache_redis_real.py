"""Caché compartida con un Redis real (SC-002). Se omite si no hay ``REDIS_URL_TEST`` (en el CI
hay un servicio Redis). Dos ``CacheRedis`` sobre el mismo servidor simulan dos instancias de la API.
"""

import os
import uuid

import pytest

from app.modules.catalog.dominio.entidades import Organo
from app.modules.catalog.dominio.tipos import TipoOrgano
from app.modules.catalog.infraestructura.cache_redis import CacheRedis, crear_cliente

URL = os.environ.get("REDIS_URL_TEST")
pytestmark = pytest.mark.skipif(not URL, reason="Falta REDIS_URL_TEST (Redis real)")


def _organo(nombre: str) -> Organo:
    return Organo(
        id=uuid.UUID(int=7), codigo="BIM-11", nombre=nombre, tipo=TipoOrgano.UNIDAD, padre_id=None
    )


def test_dos_instancias_ven_la_misma_invalidacion():
    instancia_a = CacheRedis(crear_cliente(URL), 300)
    instancia_b = CacheRedis(crear_cliente(URL), 300)
    instancia_a.invalidar()
    clave = ("organo", uuid.UUID(int=7))

    assert instancia_a.obtener_o_calcular(clave, lambda: _organo("antes")).nombre == "antes"
    # B lee lo que guardó A, sin ir a la base.
    assert instancia_b.obtener_o_calcular(clave, pytest.fail).nombre == "antes"

    # El catálogo cambia y B invalida: A debe ver el dato al día.
    assert instancia_b.invalidar() >= 1
    assert instancia_a.obtener_o_calcular(clave, lambda: _organo("después")).nombre == "después"
    assert instancia_b.obtener_o_calcular(clave, pytest.fail).nombre == "después"
    instancia_a.invalidar()
