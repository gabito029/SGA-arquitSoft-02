"""Garantías propias de ``CacheRedis`` (contracts/cache-catalogo.md, 6–8; data-model.md §2)."""

import logging
import uuid

import fakeredis
import pytest
import redis

from app.modules.catalog.dominio.entidades import Organo
from app.modules.catalog.dominio.tipos import Categoria, TipoOrgano
from app.modules.catalog.infraestructura.cache_redis import (
    PAUSA_TRAS_FALLO,
    PREFIJO,
    CacheRedis,
    clave_redis,
)

ORGANO = Organo(
    id=uuid.uuid4(), codigo="1DE", nombre="1.ª DE", tipo=TipoOrgano.GRAN_UNIDAD, padre_id=None
)


class Reloj:
    def __init__(self) -> None:
        self.ahora = 0.0

    def __call__(self) -> float:
        return self.ahora


class RedisCaido:
    """Cliente que falla en todas las operaciones, como un Redis detenido."""

    def __init__(self) -> None:
        self.intentos = 0

    def _falla(self, *args, **kwargs):
        self.intentos += 1
        raise redis.ConnectionError("Redis no responde")

    get = set = delete = scan_iter = ping = _falla


def test_formato_de_clave():
    assert PREFIJO == "sga:catalogo:v1:"
    assert clave_redis(("items", Categoria.INTENDENCIA)) == "sga:catalogo:v1:items:INTENDENCIA"
    assert clave_redis(("items", None)) == "sga:catalogo:v1:items:*"
    assert clave_redis(("organo", ORGANO.id)) == f"sga:catalogo:v1:organo:{ORGANO.id}"


def test_6_dos_instancias_comparten_valores_e_invalidacion():
    servidor = fakeredis.FakeServer()
    instancia_a = CacheRedis(fakeredis.FakeRedis(server=servidor), 300)
    instancia_b = CacheRedis(fakeredis.FakeRedis(server=servidor), 300)

    instancia_a.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)
    # La instancia B lo encuentra sin calcular.
    assert instancia_b.obtener_o_calcular(("organo", ORGANO.id), pytest.fail) == ORGANO

    # La invalidación hecha en B la ve A: debe recalcular.
    instancia_b.invalidar()
    llamadas = []
    instancia_a.obtener_o_calcular(("organo", ORGANO.id), lambda: llamadas.append(1) or ORGANO)
    assert llamadas == [1]


def test_guarda_con_tiempo_de_vida():
    cliente = fakeredis.FakeRedis()
    CacheRedis(cliente, 300).obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)
    assert 0 < cliente.ttl(clave_redis(("organo", ORGANO.id))) <= 300


def test_7_con_redis_caido_calcula_y_reintenta_solo_en_segundo_plano(caplog):
    cliente = RedisCaido()
    reloj = Reloj()
    tareas = []
    cache = CacheRedis(cliente, 300, reloj=reloj, lanzar=tareas.append)  # type: ignore[arg-type]

    with caplog.at_level(logging.WARNING):
        assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert "Redis no respondió" in caplog.text
    intentos_tras_fallo = cliente.intentos

    # Durante la pausa no se intenta Redis: se calcula directo de la base.
    reloj.ahora += PAUSA_TRAS_FALLO - 1
    assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert cliente.intentos == intentos_tras_fallo
    assert tareas == []

    # Vencida la pausa, la petición tampoco espera: se agenda un sondeo en segundo plano.
    reloj.ahora += 2
    assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert cliente.intentos == intentos_tras_fallo
    assert len(tareas) == 1
    # Mientras el sondeo está en curso no se agenda otro.
    assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert len(tareas) == 1

    # El sondeo falla (Redis sigue caído): sigue en pausa.
    tareas.pop()()
    assert cliente.intentos == intentos_tras_fallo + 1
    assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert cliente.intentos == intentos_tras_fallo + 1


def test_tras_un_sondeo_exitoso_vuelve_a_usar_redis():
    servidor = fakeredis.FakeServer()
    servidor.connected = False
    cliente = fakeredis.FakeRedis(server=servidor)
    reloj = Reloj()
    tareas = []
    cache = CacheRedis(cliente, 300, reloj=reloj, lanzar=tareas.append)

    cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)  # falla y pausa
    servidor.connected = True
    reloj.ahora += PAUSA_TRAS_FALLO + 1
    cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)  # agenda el sondeo
    tareas.pop()()  # PING responde

    cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)
    assert cliente.get(clave_redis(("organo", ORGANO.id))) is not None


def test_un_valor_corrupto_se_recalcula():
    cliente = fakeredis.FakeRedis()
    cliente.set(clave_redis(("organo", ORGANO.id)), b"{no es json")
    cache = CacheRedis(cliente, 300)
    assert cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert cache.obtener_o_calcular(("organo", ORGANO.id), pytest.fail) == ORGANO


def test_8_invalidar_no_borra_claves_ajenas_al_prefijo():
    cliente = fakeredis.FakeRedis()
    cliente.set("otra:aplicacion:clave", b"1")
    cliente.set("sga:catalogo:v0:organo:x", b"1")  # versión anterior del formato
    cache = CacheRedis(cliente, 300)
    cache.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO)
    assert cache.invalidar() == 1
    assert cliente.get("otra:aplicacion:clave") == b"1"
    assert cliente.get("sga:catalogo:v0:organo:x") == b"1"


def test_invalidar_con_redis_caido_propaga_el_error():
    """La orden manual debe informar el fallo; los seeds lo capturan (FR-007)."""
    cache = CacheRedis(RedisCaido(), 300)  # type: ignore[arg-type]
    with pytest.raises(redis.RedisError):
        cache.invalidar()
