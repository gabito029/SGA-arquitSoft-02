"""T045 de 006 — Caché de los contadores del resumen (US6; data-model.md §5), sin Redis real."""

import json
import uuid

import pytest
import redis

from app.modules.reports.aplicacion.consultar_resumen import ConsultarResumen, ResumenConCache
from app.modules.reports.dominio.puertos import Conteos, Lector
from app.modules.reports.infraestructura.aviso_cambios import InvalidarResumen
from app.modules.reports.infraestructura.cache_resumen import (
    CLAVE_GENERACION,
    PREFIJO,
    CacheContadoresRedis,
    SinCache,
    a_json,
    desde_json,
)

LECTOR = Lector(
    id=uuid.UUID(int=1), rol="COMANDANTE_UNIDAD", organo_id=uuid.UUID(int=2), almacen_id=None
)
CONTEOS = Conteos(
    totales_por_estado={"PENDIENTE_VB_UNIDAD": 2, "RECHAZADA": 1}, firmadas=3, rechazadas=1
)


class RedisFalso:
    """Lo justo de redis.Redis: get, set con ex, incr. ``caido`` simula un Redis que no responde."""

    def __init__(self) -> None:
        self.datos: dict[str, bytes] = {}
        self.vencimientos: dict[str, int] = {}
        self.caido = False

    def _revisar(self) -> None:
        if self.caido:
            raise redis.ConnectionError("sin conexión")

    def get(self, clave: str):
        self._revisar()
        return self.datos.get(clave)

    def set(self, clave: str, valor: str, ex: int) -> None:
        self._revisar()
        self.datos[clave] = valor.encode()
        self.vencimientos[clave] = ex

    def incr(self, clave: str) -> int:
        self._revisar()
        nuevo = int(self.datos.get(clave, b"0")) + 1
        self.datos[clave] = str(nuevo).encode()
        return nuevo


class LecturaContada:
    def __init__(self, conteos: Conteos = CONTEOS) -> None:
        self.conteos_actuales = conteos
        self.llamadas = 0

    def conteos(self, lector: Lector) -> Conteos:
        self.llamadas += 1
        return self.conteos_actuales


class Reloj:
    def __init__(self) -> None:
        self.ahora = 0.0

    def __call__(self) -> float:
        return self.ahora


@pytest.fixture
def cliente() -> RedisFalso:
    return RedisFalso()


def test_fallo_calcula_y_guarda_y_el_acierto_no_va_a_la_base(cliente):
    lectura = LecturaContada()
    decorado = ResumenConCache(lectura, CacheContadoresRedis(cliente, 30))
    assert decorado.conteos(LECTOR) == CONTEOS
    assert decorado.conteos(LECTOR) == CONTEOS
    assert lectura.llamadas == 1
    clave = f"{PREFIJO}g0:{LECTOR.id}"
    assert cliente.vencimientos == {clave: 30}


def test_una_generacion_nueva_invalida_a_todos(cliente):
    lectura = LecturaContada()
    cache = CacheContadoresRedis(cliente, 30)
    decorado = ResumenConCache(lectura, cache)
    decorado.conteos(LECTOR)
    InvalidarResumen(lambda: cache).requerimientos_cambiaron()
    assert cliente.datos[CLAVE_GENERACION] == b"1"
    lectura.conteos_actuales = Conteos({"PENDIENTE_CONFORMIDAD": 3}, firmadas=4, rechazadas=1)
    assert decorado.conteos(LECTOR).firmadas == 4
    assert lectura.llamadas == 2


def test_lo_calculado_durante_una_invalidacion_queda_en_la_generacion_vieja(cliente):
    cache = CacheContadoresRedis(cliente, 30)

    def calcular_mientras_cambia() -> Conteos:
        cache.invalidar()  # una firma confirma mientras se calculaba
        return CONTEOS

    cache.obtener_o_calcular(LECTOR.id, calcular_mientras_cambia)
    assert f"{PREFIJO}g0:{LECTOR.id}" in cliente.datos
    assert f"{PREFIJO}g1:{LECTOR.id}" not in cliente.datos


def test_redis_caido_lee_de_postgresql_y_pausa_la_cache(cliente):
    reloj = Reloj()
    lectura = LecturaContada()
    cache = CacheContadoresRedis(cliente, 30, reloj=reloj)
    decorado = ResumenConCache(lectura, cache)
    cliente.caido = True
    assert decorado.conteos(LECTOR) == CONTEOS
    cliente.caido = False
    # En pausa no se toca Redis aunque ya responda.
    assert decorado.conteos(LECTOR) == CONTEOS
    assert cliente.datos == {}
    reloj.ahora = 61
    decorado.conteos(LECTOR)
    assert f"{PREFIJO}g0:{LECTOR.id}" in cliente.datos
    assert lectura.llamadas == 3


def test_invalidar_con_redis_caido_no_falla_y_pausa(cliente):
    cache = CacheContadoresRedis(cliente, 30, reloj=Reloj())
    cliente.caido = True
    cache.invalidar()
    cliente.caido = False
    lectura = LecturaContada()
    ResumenConCache(lectura, cache).conteos(LECTOR)
    assert cliente.datos == {}  # sigue en pausa: no sirve datos que pudieron quedar viejos


def test_el_valor_guardado_tiene_solo_enteros(cliente):
    ResumenConCache(LecturaContada(), CacheContadoresRedis(cliente, 30)).conteos(LECTOR)
    (guardado,) = [v for k, v in cliente.datos.items() if k.startswith(PREFIJO)]
    dato = json.loads(guardado)
    assert set(dato) == {"totales_por_estado", "firmadas", "rechazadas"}
    assert all(type(n) is int for n in [*dato["totales_por_estado"].values(), dato["firmadas"]])
    assert desde_json(a_json(CONTEOS)) == CONTEOS


def test_una_entrada_invalida_se_recalcula(cliente):
    cliente.datos[f"{PREFIJO}g0:{LECTOR.id}"] = b'{"totales_por_estado": {"X": "REQ-1"}}'
    lectura = LecturaContada()
    assert ResumenConCache(lectura, CacheContadoresRedis(cliente, 30)).conteos(LECTOR) == CONTEOS
    assert lectura.llamadas == 1


def test_sin_cache_siempre_calcula():
    lectura = LecturaContada()
    decorado = ResumenConCache(lectura, SinCache())
    decorado.conteos(LECTOR)
    decorado.conteos(LECTOR)
    SinCache().invalidar()
    assert lectura.llamadas == 2


def test_el_resumen_sale_igual_con_o_sin_cache(cliente):
    sin = ConsultarResumen(LecturaContada()).ejecutar(LECTOR)
    con = ConsultarResumen(
        ResumenConCache(LecturaContada(), CacheContadoresRedis(cliente, 30))
    ).ejecutar(LECTOR)
    assert sin == con
    assert (con.esperan_mi_firma, con.respondidas, con.total) == (2, 4, 3)
