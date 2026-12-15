"""T008 de 006 — Panel del almacenero (HU14, RF13, RF09) sobre PostgreSQL."""

from tests.integracion.apoyo import crear_aprobada, despachar, stock

URL = "/api/v1/reportes/panel-almacen"


def test_el_panel_muestra_stock_alertas_y_aprobadas_del_almacen(cliente, login):
    rid = crear_aprobada(cliente, login)
    panel = cliente.get(URL, headers=login("almacenero.sinte"))
    assert panel.status_code == 200, panel.text
    datos = panel.json()

    assert datos["almacen"]["codigo"] == "SINTE"
    codigos = [li["item"]["codigo"] for li in datos["stock"]]
    assert codigos == sorted(codigos)
    assert all(li["item"]["codigo"].startswith("INT-") for li in datos["stock"])
    # Seed: INT-010 está bajo su umbral (10 < 20) y INT-008 lo iguala (60 = 60).
    alertas = {a["item"]["codigo"] for a in datos["alertas"]}
    assert "INT-010" in alertas
    assert "INT-008" not in alertas
    assert [p["id"] for p in datos["por_despachar"]] == [rid]
    assert datos["por_despachar"][0]["unidad"] == "BIM-11"
    assert datos["despachos_recientes"] == []


def test_despachar_mueve_la_solicitud_a_recientes_y_baja_el_stock(cliente, login, motor):
    rid = crear_aprobada(cliente, login)
    antes = stock(motor, "INT-001")
    assert despachar(cliente, login, rid, {"INT-001": 10, "INT-002": 5}).status_code == 201

    datos = cliente.get(URL, headers=login("almacenero.sinte")).json()
    assert datos["por_despachar"] == []
    assert [d["id"] for d in datos["despachos_recientes"]] == [rid]
    assert datos["despachos_recientes"][0]["despachado_por"]
    linea = next(li for li in datos["stock"] if li["item"]["codigo"] == "INT-001")
    assert linea["cantidad"] == antes - 10


def test_cada_almacenero_ve_solo_su_almacen(cliente, login):
    crear_aprobada(cliente, login)
    datos = cliente.get(URL, headers=login("almacenero.smge")).json()
    assert datos["almacen"]["codigo"] == "SMGE"
    assert all(li["item"]["codigo"].startswith("MG-") for li in datos["stock"])
    assert {a["item"]["codigo"] for a in datos["alertas"]} >= {"MG-004"}
    assert "MG-003" not in {a["item"]["codigo"] for a in datos["alertas"]}
    assert datos["por_despachar"] == []


def test_otros_roles_reciben_403_y_sin_sesion_401(cliente, login):
    for usuario in ("jalm.sinte", "oficial.bim11", "auditor", "admin"):
        assert cliente.get(URL, headers=login(usuario)).status_code == 403, usuario
    assert cliente.get(URL).status_code == 401
