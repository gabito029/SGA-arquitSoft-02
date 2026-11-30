"""Pruebas de contrato de la caché del catálogo (contracts/cache-catalogo.md, garantías 1–5).

Las mismas pruebas corren para ``CacheTTL`` (memoria) y ``CacheRedis`` (con fakeredis): ambas
cumplen ``CacheCatalogo`` y son intercambiables (sustitución de Liskov, FR-006).
"""

import time
import uuid
from collections.abc import Callable
from decimal import Decimal

import fakeredis
import pytest

from app.modules.catalog.aplicacion.cache import CacheCatalogo
from app.modules.catalog.aplicacion.cache_ttl import CacheTTL
from app.modules.catalog.dominio.entidades import Almacen, Item, Organo
from app.modules.catalog.dominio.tipos import Categoria, TipoOrgano
from app.modules.catalog.infraestructura.cache_redis import CacheRedis

ITEM = Item(
    id=uuid.uuid4(),
    codigo="INT-001",
    nombre="Ración de campaña",
    categoria=Categoria.INTENDENCIA,
    unidad_medida="unidad",
    valor_unitario=Decimal("35.50"),
    activo=True,
)
ORGANO = Organo(
    id=uuid.uuid4(), codigo="BIM-11", nombre="BIM 11", tipo=TipoOrgano.UNIDAD, padre_id=uuid.uuid4()
)
RAIZ = Organo(id=uuid.uuid4(), codigo="COLOGE", nombre="C", tipo=TipoOrgano.COLOGE, padre_id=None)
ALMACEN = Almacen(
    id=uuid.uuid4(), nombre="Almacén", organo_id=uuid.uuid4(), categoria=Categoria.INTENDENCIA
)


class Reloj:
    def __init__(self) -> None:
        self.ahora = 1000.0

    def __call__(self) -> float:
        return self.ahora


def _memoria(segundos: int) -> CacheCatalogo:
    return CacheTTL(segundos)


def _redis(segundos: int) -> CacheCatalogo:
    return CacheRedis(fakeredis.FakeRedis(), segundos)


FABRICAS: dict[str, Callable[[int], CacheCatalogo]] = {"memoria": _memoria, "redis": _redis}


@pytest.fixture(params=list(FABRICAS))
def fabrica(request) -> Callable[[int], CacheCatalogo]:
    return FABRICAS[request.param]


class Contador:
    def __init__(self, valor):
        self.valor = valor
        self.llamadas = 0

    def __call__(self):
        self.llamadas += 1
        return self.valor


def test_1_la_segunda_lectura_no_recalcula(fabrica):
    cache = fabrica(300)
    calcular = Contador([ITEM])
    assert cache.obtener_o_calcular(("items", Categoria.INTENDENCIA), calcular) == [ITEM]
    assert cache.obtener_o_calcular(("items", Categoria.INTENDENCIA), calcular) == [ITEM]
    assert calcular.llamadas == 1


def test_2_vencido_el_tiempo_de_vida_recalcula():
    # Memoria: reloj inyectado.
    reloj = Reloj()
    memoria = CacheTTL(300, reloj=reloj)
    calcular = Contador(ORGANO)
    memoria.obtener_o_calcular(("organo", ORGANO.id), calcular)
    reloj.ahora += 301
    memoria.obtener_o_calcular(("organo", ORGANO.id), calcular)
    assert calcular.llamadas == 2

    # Redis: el vencimiento lo aplica el servidor (EX); con 1 s se espera a que venza.
    redis = CacheRedis(fakeredis.FakeRedis(), 1)
    calcular = Contador(ORGANO)
    redis.obtener_o_calcular(("organo", ORGANO.id), calcular)
    time.sleep(1.2)
    redis.obtener_o_calcular(("organo", ORGANO.id), calcular)
    assert calcular.llamadas == 2


def test_3_invalidar_una_clave_no_afecta_a_las_demas(fabrica):
    cache = fabrica(300)
    organo, almacen = Contador(ORGANO), Contador(ALMACEN)
    cache.obtener_o_calcular(("organo", ORGANO.id), organo)
    cache.obtener_o_calcular(("almacen", ALMACEN.id), almacen)
    assert cache.invalidar(("organo", ORGANO.id)) == 1
    cache.obtener_o_calcular(("organo", ORGANO.id), organo)
    cache.obtener_o_calcular(("almacen", ALMACEN.id), almacen)
    assert (organo.llamadas, almacen.llamadas) == (2, 1)


def test_4_invalidar_todo_recalcula_todo(fabrica):
    cache = fabrica(300)
    organo, almacen = Contador(ORGANO), Contador(ALMACEN)
    cache.obtener_o_calcular(("organo", ORGANO.id), organo)
    cache.obtener_o_calcular(("almacen", ALMACEN.id), almacen)
    assert cache.invalidar() == 2
    cache.obtener_o_calcular(("organo", ORGANO.id), organo)
    cache.obtener_o_calcular(("almacen", ALMACEN.id), almacen)
    assert (organo.llamadas, almacen.llamadas) == (2, 2)


@pytest.mark.parametrize(
    "valor",
    [None, [], [ITEM], ORGANO, RAIZ, ALMACEN],
    ids=["nulo", "lista-vacia", "items", "organo", "organo-sin-padre", "almacen"],
)
def test_5_devuelve_un_valor_igual_al_calculado(fabrica, valor):
    cache = fabrica(300)
    calcular = Contador(valor)
    cache.obtener_o_calcular(("clave", "x"), calcular)
    leido = cache.obtener_o_calcular(("clave", "x"), calcular)
    assert leido == valor
    assert calcular.llamadas == 1
    if isinstance(valor, list) and valor:
        assert isinstance(leido[0].valor_unitario, Decimal)
        assert isinstance(leido[0].id, uuid.UUID)
        assert leido[0].categoria is Categoria.INTENDENCIA


def test_la_memoria_de_peticion_lee_cada_clave_una_sola_vez_de_la_cache_compartida():
    from app.modules.catalog.aplicacion.cache import MemoriaDePeticion

    cliente = fakeredis.FakeRedis()
    compartida = CacheRedis(cliente, 300)
    lecturas = []
    original = cliente.get
    cliente.get = lambda clave: lecturas.append(clave) or original(clave)  # type: ignore[method-assign]

    peticion = MemoriaDePeticion(compartida)
    for _ in range(20):  # como las 20 filas de una página de la bandeja
        assert peticion.obtener_o_calcular(("organo", ORGANO.id), lambda: ORGANO) == ORGANO
    assert len(lecturas) == 1

    # Otra petición vuelve a leer la caché compartida: no hay datos viejos entre peticiones.
    compartida.invalidar()
    otra = MemoriaDePeticion(compartida)
    assert otra.obtener_o_calcular(("organo", ORGANO.id), lambda: RAIZ) == RAIZ


def test_la_memoria_de_peticion_cumple_el_contrato_de_invalidacion():
    from app.modules.catalog.aplicacion.cache import MemoriaDePeticion

    peticion = MemoriaDePeticion(CacheTTL(300))
    calcular = Contador(ORGANO)
    peticion.obtener_o_calcular(("organo", ORGANO.id), calcular)
    assert peticion.invalidar() == 1
    peticion.obtener_o_calcular(("organo", ORGANO.id), calcular)
    assert calcular.llamadas == 2
