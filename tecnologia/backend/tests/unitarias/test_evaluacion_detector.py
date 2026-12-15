"""Métrica del detector sobre el conjunto etiquetado (007; T024; SC-003)."""

import json

from app.modules.rules import evaluar


def test_la_precision_cumple_sc003():
    metricas = evaluar.medir()
    assert metricas["precision"] >= evaluar.PRECISION_MINIMA
    assert metricas["casos"] == {"total": 240, "inusuales": 40, "habituales": 200}
    assert metricas["cumple"] is True


def test_el_comando_escribe_metricas_e_informe(tmp_path):
    assert evaluar.main(["--salida", str(tmp_path)]) == 0
    metricas = json.loads((tmp_path / "metricas.json").read_text(encoding="utf-8"))
    assert metricas["modelo"]["algoritmo"] == "IsolationForest"
    assert "Matriz de confusión" in (tmp_path / "informe.md").read_text(encoding="utf-8")


def test_el_comando_sale_con_1_si_no_cumple(tmp_path, monkeypatch):
    real = evaluar.medir()
    monkeypatch.setattr(evaluar, "medir", lambda: {**real, "cumple": False})
    assert evaluar.main(["--salida", str(tmp_path)]) == 1
    assert "**no cumple**" in (tmp_path / "informe.md").read_text(encoding="utf-8")
