"""Índices de la bandeja (incremento 003; data-model.md §1; SC-006).

Con 10 000 solicitudes de una unidad, la primera página de su bandeja (sin filtro de estado,
ordenada por fecha) debe usar un índice y no recorrer toda la tabla. Se explica la consulta real
que ejecuta la API, capturada con un evento de SQLAlchemy. Además, la migración 0004 es reversible.
"""

import json

from sqlalchemy import event, text

from tests.integracion.apoyo import URL, crear_enviada
from tests.integracion.conftest import RAIZ_BACKEND, URL_PRUEBAS

INDICES_0004 = {
    "ix_requerimiento_unidad_creado",
    "ix_requerimiento_gran_unidad_creado",
    "ix_requerimiento_almacen_creado",
}


def _nodos(plan: dict):
    yield plan
    for hijo in plan.get("Plans", []):
        yield from _nodos(hijo)


def _capturar_consulta_de_pagina(motor, cliente, cabeceras) -> tuple[str, dict]:
    capturadas: list[tuple[str, dict]] = []

    def escuchar(_conexion, _cursor, sentencia, parametros, _contexto, _varios):
        if "FROM requerimiento" in sentencia and "ORDER BY" in sentencia and "LIMIT" in sentencia:
            capturadas.append((sentencia, parametros))

    event.listen(motor, "before_cursor_execute", escuchar)
    try:
        respuesta = cliente.get(URL, headers=cabeceras)
        assert respuesta.status_code == 200, respuesta.text
    finally:
        event.remove(motor, "before_cursor_execute", escuchar)
    assert capturadas, "No se capturó la consulta de la bandeja"
    return capturadas[0]


def test_la_bandeja_de_la_unidad_usa_un_indice_con_10000_solicitudes(motor, cliente, login):
    base = crear_enviada(cliente, login)
    with motor.begin() as conexion:
        conexion.execute(
            text(
                """
                INSERT INTO requerimiento (codigo, unidad_id, gran_unidad_id, almacen_id,
                                           categoria, estado, monto_total, creado_por, creado_en)
                SELECT 'IDX-' || lpad(n::text, 6, '0'), r.unidad_id, r.gran_unidad_id,
                       r.almacen_id, r.categoria, r.estado, r.monto_total, r.creado_por,
                       r.creado_en - n * interval '1 minute'
                FROM requerimiento r, generate_series(1, 10000) AS n
                WHERE r.id = :base
                """
            ),
            {"base": base},
        )
        conexion.execute(text("ANALYZE requerimiento"))

    sentencia, parametros = _capturar_consulta_de_pagina(motor, cliente, login("oficial.bim11"))
    with motor.connect() as conexion:
        crudo = conexion.connection.driver_connection
        with crudo.cursor() as cursor:
            cursor.execute("EXPLAIN (FORMAT JSON) " + sentencia, parametros)
            plan = cursor.fetchone()[0]
    if isinstance(plan, str):
        plan = json.loads(plan)
    nodos = list(_nodos(plan[0]["Plan"]))
    recorridos = [n for n in nodos if n.get("Relation Name") == "requerimiento"]
    assert recorridos, nodos
    assert all(n["Node Type"] != "Seq Scan" for n in recorridos), recorridos
    assert {n.get("Index Name") for n in recorridos} & {"ix_requerimiento_unidad_creado"}


def _alembic(destino: str) -> None:
    from alembic import command
    from alembic.config import Config

    configuracion = Config(str(RAIZ_BACKEND / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ_BACKEND / "migrations"))
    configuracion.set_main_option("sqlalchemy.url", URL_PRUEBAS.replace("%", "%%"))
    if destino == "head":
        command.upgrade(configuracion, "head")
    else:
        command.downgrade(configuracion, destino)


def _indices(motor) -> set[str]:
    with motor.connect() as conexion:
        return set(
            conexion.scalars(
                text("SELECT indexname FROM pg_indexes WHERE tablename = 'requerimiento'")
            )
        )


def test_la_migracion_0004_es_reversible(motor):
    antes = _indices(motor)
    assert antes >= INDICES_0004
    try:
        _alembic("0003")
        sin_0004 = _indices(motor)
        assert not (INDICES_0004 & sin_0004)
        assert sin_0004 == antes - INDICES_0004
    finally:
        _alembic("head")
    assert _indices(motor) == antes
