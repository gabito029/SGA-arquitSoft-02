"""T033 de 006 — Política del autoescalador, sin Docker (data-model.md §7)."""

from autoescalador.politica import Accion, Estado, Politica, decidir

P = Politica()  # 70/30 %, intervalo 15 s, ventanas 60 s (4 muestras) y 300 s (20), 2..4 réplicas


def correr(muestras, replicas, estado: Estado | None = None):
    """Aplica varias muestras seguidas; devuelve los resultados de cada ciclo."""
    estado = estado or Estado()
    resultados = []
    for m in muestras:
        r = decidir(P, estado, m, replicas)
        resultados.append(r)
        estado, replicas = r.estado, r.replicas_despues
    return resultados


def test_sube_tras_60_s_sobre_70():
    rs = correr([80, 85, 90, 75], 2)
    assert [r.accion for r in rs[:3]] == [None, None, None]
    assert rs[3].accion is Accion.SUBIR
    assert rs[3].replicas_despues == 3
    assert "70 %" in rs[3].motivo and "60 s" in rs[3].motivo


def test_no_sube_de_4():
    r = correr([90] * 4, 4)[-1]
    assert r.accion is Accion.MANTENER_EN_MAXIMO
    assert r.replicas_despues == 4


def test_baja_tras_300_s_bajo_30():
    rs = correr([10] * 20, 3)
    assert all(r.accion is None for r in rs[:19])
    assert rs[19].accion is Accion.BAJAR
    assert rs[19].replicas_despues == 2


def test_no_baja_de_2():
    r = correr([5] * 20, 2)[-1]
    assert r.accion is Accion.MANTENER_EN_MINIMO
    assert r.replicas_despues == 2


def test_un_pico_corto_no_cambia_nada():
    rs = correr([90, 95, 20, 90, 95, 90], 2)
    assert all(r.accion is None for r in rs)
    assert rs[-1].replicas_despues == 2


def test_la_zona_intermedia_no_cambia_nada():
    rs = correr([50] * 30, 3)
    assert all(r.accion is None for r in rs)


def test_igual_al_umbral_no_cuenta():
    assert all(r.accion is None for r in correr([70] * 8, 2))
    assert all(r.accion is None for r in correr([30] * 25, 3))


def test_tras_un_cambio_las_ventanas_se_reinician():
    rs = correr([90] * 8, 2)
    assert [r.accion for r in rs].count(Accion.SUBIR) == 2  # en la 4.ª y la 8.ª, no en la 5.ª
    assert rs[3].estado == Estado()
    assert rs[4].accion is None
    assert rs[-1].replicas_despues == 4


def test_ciclo_sin_metricas_no_decide_ni_cuenta():
    estado = Estado((90.0, 90.0, 90.0))
    r = decidir(P, estado, None, 2)
    assert r.accion is Accion.SIN_METRICAS
    assert r.replicas_despues == 2
    assert r.estado == estado


def test_con_menos_replicas_que_el_minimo_sube_al_minimo():
    r = decidir(P, Estado(), 50, 1)
    assert r.accion is Accion.SUBIR
    assert r.replicas_despues == 2
