"""T034 de 006 — Registro JSON Lines de las decisiones (data-model.md §6)."""

import io
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from autoescalador.politica import Accion
from autoescalador.registro import Decision, Registro

FECHA = datetime(2026, 12, 15, 10, 0, 5, tzinfo=ZoneInfo("America/Lima"))


def test_escribe_la_misma_linea_en_archivo_y_salida(tmp_path):
    salida = io.StringIO()
    archivo = tmp_path / "sub" / "decisiones.jsonl"
    registro = Registro(str(archivo), salida)
    registro.escribir(
        Decision(FECHA, Accion.SUBIR, 81.234, {"sga-api-2": 80.0, "sga-api-1": 82.46}, 2, 3, "m")
    )
    registro.escribir(Decision(FECHA, Accion.SIN_METRICAS, None, {}, 3, 3, "sin datos"))

    lineas = archivo.read_text(encoding="utf-8").splitlines()
    assert lineas == salida.getvalue().splitlines()
    primera = json.loads(lineas[0])
    assert primera == {
        "fecha": "2026-12-15T10:00:05-05:00",
        "accion": "SUBIR",
        "cpu_promedio": 81.2,
        "cpu_por_replica": {"sga-api-1": 82.5, "sga-api-2": 80.0},
        "replicas_antes": 2,
        "replicas_despues": 3,
        "motivo": "m",
    }
    assert json.loads(lineas[1])["cpu_promedio"] is None


def test_un_archivo_inaccesible_no_detiene_el_registro(tmp_path):
    salida = io.StringIO()
    registro = Registro(str(tmp_path), salida)  # es una carpeta: no se puede abrir para escribir
    registro.escribir(Decision(FECHA, Accion.LATIDO, 10.0, {}, 2, 2, "latido"))
    assert '"LATIDO"' in salida.getvalue()
