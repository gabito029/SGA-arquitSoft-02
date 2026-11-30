"""Cabeceras de caché de la API (contracts/cabeceras-http.md; FR-015, SC-007)."""


def test_las_respuestas_de_la_api_no_se_cachean_por_defecto(cliente, login):
    cabeceras = login("oficial.bim11")
    for ruta in ("/api/v1/requerimientos", "/api/v1/auth/me", "/health"):
        respuesta = cliente.get(ruta, headers=cabeceras)
        assert respuesta.headers["cache-control"] == "no-store", ruta


def test_los_errores_tampoco_se_cachean(cliente):
    respuesta = cliente.get("/api/v1/requerimientos")
    assert respuesta.status_code == 401
    assert respuesta.headers["cache-control"] == "no-store"


def test_el_catalogo_conserva_su_cache_privada(cliente, login):
    respuesta = cliente.get("/api/v1/catalogo/items", headers=login("oficial.bim11"))
    assert respuesta.status_code == 200
    assert respuesta.headers["cache-control"] == "private, max-age=300"
    # "private": una CDN o un proxy compartido no lo guardan.
    assert "public" not in respuesta.headers["cache-control"]
