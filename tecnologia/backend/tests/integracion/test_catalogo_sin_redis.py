"""Con Redis caído, la API sigue respondiendo desde PostgreSQL (FR-009, SC-003; research §3)."""

import pytest

from app.modules.catalog.infraestructura import dependencias
from app.modules.catalog.infraestructura.cache_redis import CacheRedis, crear_cliente

# Puerto 1: no hay nada escuchando, la conexión se rechaza enseguida.
REDIS_INALCANZABLE = "redis://127.0.0.1:1/0"


@pytest.fixture
def redis_caido(monkeypatch):
    cache = CacheRedis(crear_cliente(REDIS_INALCANZABLE), 300)
    monkeypatch.setattr(dependencias, "cache_configurada", lambda: cache)
    return cache


def test_catalogo_y_bandeja_responden_con_redis_caido(cliente, login, redis_caido, caplog):
    cabeceras = login("oficial.bim11")

    items = cliente.get("/api/v1/catalogo/items", headers=cabeceras)
    assert items.status_code == 200
    assert len(items.json()) > 0

    for _ in range(5):
        bandeja = cliente.get("/api/v1/requerimientos", headers=cabeceras)
        assert bandeja.status_code == 200

    registro = cliente.post(
        "/api/v1/requerimientos",
        headers=cabeceras,
        json={"items": [{"item_id": items.json()[0]["id"], "cantidad": 1}]},
    )
    assert registro.status_code == 201, registro.text
    assert "Redis no respondió" in caplog.text
