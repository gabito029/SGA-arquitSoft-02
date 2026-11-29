"""Configuración nueva del incremento 003: caché y pool de conexiones (FR-008, FR-012)."""

import pytest
from pydantic import ValidationError

from app.core.config import Configuracion

MAX_CONNECTIONS_POSTGRES = 100
RESERVADAS = 10


def _configuracion(**valores) -> Configuracion:
    base = {"database_url": "postgresql+psycopg://x:y@localhost/z", "jwt_secreto": "x" * 32}
    return Configuracion(_env_file=None, **{**base, **valores})  # type: ignore[call-arg]


def test_por_defecto_memoria_y_pool_para_dos_instancias(monkeypatch):
    for variable in ("CACHE_BACKEND", "REDIS_URL", "DB_POOL_SIZE", "DB_MAX_OVERFLOW"):
        monkeypatch.delenv(variable, raising=False)
    conf = _configuracion()
    assert conf.cache_backend == "memoria"
    assert conf.redis_url is None
    por_instancia = conf.db_pool_size + conf.db_max_overflow
    # FR-012: al menos 2 instancias sin superar el límite de PostgreSQL.
    assert 2 * por_instancia <= MAX_CONNECTIONS_POSTGRES - RESERVADAS


def test_acepta_redis():
    conf = _configuracion(cache_backend="redis", redis_url="redis://cache:6379/0")
    assert conf.cache_backend == "redis"


def test_rechaza_un_backend_desconocido():
    with pytest.raises(ValidationError):
        _configuracion(cache_backend="memcached")


def test_rechaza_un_pool_vacio():
    with pytest.raises(ValidationError):
        _configuracion(db_pool_size=0)
