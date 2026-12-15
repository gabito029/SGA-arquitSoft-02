"""El sistema sigue igual sin el detector (007; T020; US2; FR-007, SC-002).

Sin modelo, con el modelo dañado, con otro formato, con un detector que falla (también con un
error de la base dentro del SAVEPOINT), apagado o con poco historial: el envío responde 200, el
aviso es ``null`` y el recorrido completo pasa por los mismos estados.
"""

import joblib
import pytest
from sqlalchemy import text

from app.core.config import obtener_configuracion
from app.modules.rules import entrenar
from app.modules.rules.infraestructura.almacen_modelo import NOMBRE_ARCHIVO
from app.modules.rules.infraestructura.detector import DetectorIsolationForest
from tests.integracion.apoyo import (
    FIRMANTES_BIM11,
    URL,
    crear_enviada,
    cuerpo,
    firmar,
)

INUSUAL = cuerpo(("INT-001", 400))


def recorrido(cliente, login) -> tuple[list[str], dict | None]:
    """Envía un pedido inusual, lo firma hasta el final y devuelve los estados y el aviso."""
    rid = crear_enviada(cliente, login, INUSUAL)
    estados = [cliente.get(f"{URL}/{rid}", headers=login("auditor")).json()["estado"]]
    aviso = cliente.get(f"{URL}/{rid}", headers=login("cmdte.bim11")).json()["aviso_inusual"]
    for usuario in FIRMANTES_BIM11:
        vista = cliente.get(f"{URL}/{rid}", headers=login("auditor")).json()
        if vista["estado"] == "APROBADA":
            break
        assert firmar(cliente, login, rid, usuario).status_code == 201
        estados.append(cliente.get(f"{URL}/{rid}", headers=login("auditor")).json()["estado"])
    return estados, aviso


@pytest.fixture
def carpeta_vacia(tmp_path, monkeypatch):
    monkeypatch.setattr(obtener_configuracion(), "modelos_dir", str(tmp_path))
    return tmp_path


@pytest.fixture
def estados_con_detector(cliente, login, modelo_detector) -> list[str]:
    estados, aviso = recorrido(cliente, login)
    assert aviso is not None  # con el modelo sí hay aviso
    return estados


def test_sin_archivo_de_modelo(cliente, login, carpeta_vacia):
    estados, aviso = recorrido(cliente, login)
    assert aviso is None
    assert estados[0] == "PENDIENTE_VB_UNIDAD" and estados[-1] == "APROBADA"


def test_el_recorrido_es_identico_con_y_sin_detector(
    cliente, login, estados_con_detector, tmp_path
):
    obtener_configuracion().modelos_dir = str(tmp_path / "vacia")
    estados, aviso = recorrido(cliente, login)
    assert aviso is None
    assert estados == estados_con_detector


def test_con_el_modelo_danado(cliente, login, carpeta_vacia):
    (carpeta_vacia / NOMBRE_ARCHIVO).write_bytes(b"esto no es un modelo")
    assert recorrido(cliente, login)[1] is None


def test_con_otro_formato_de_modelo(cliente, login, carpeta_vacia):
    joblib.dump({"formato": 999}, carpeta_vacia / NOMBRE_ARCHIVO)
    assert recorrido(cliente, login)[1] is None


def test_si_el_detector_lanza_una_excepcion(cliente, login, modelo_detector, monkeypatch):
    def falla(*_args, **_kwargs):
        raise RuntimeError("falla simulada del detector")

    monkeypatch.setattr(DetectorIsolationForest, "evaluar", falla)
    monkeypatch.setattr(DetectorIsolationForest, "aviso_de", falla)
    estados, aviso = recorrido(cliente, login)
    assert aviso is None and estados[-1] == "APROBADA"


def test_un_error_de_la_base_en_el_detector_no_aborta_el_envio(
    cliente, login, motor, modelo_detector, monkeypatch
):
    def error_sql(self, *_args, **_kwargs):
        with self._sesion.begin_nested():
            self._sesion.execute(text("SELECT 1 / 0"))

    monkeypatch.setattr(DetectorIsolationForest, "evaluar", error_sql)
    rid = crear_enviada(cliente, login, INUSUAL)
    with motor.connect() as conexion:
        estado = conexion.execute(
            text("SELECT estado FROM requerimiento WHERE id = :id"), {"id": rid}
        ).scalar_one()
    assert estado == "PENDIENTE_VB_UNIDAD"  # el envío se confirmó


def test_con_el_detector_apagado(cliente, login, modelo_detector, monkeypatch):
    monkeypatch.setattr(obtener_configuracion(), "detector_activo", False)
    estados, aviso = recorrido(cliente, login)
    assert aviso is None and estados[-1] == "APROBADA"


def test_con_poco_historial_no_hay_modelo_ni_aviso(cliente, login, motor, carpeta_vacia, capsys):
    with motor.begin() as conexion:
        conexion.execute(text("DELETE FROM historial_pedido WHERE origen = 'SEMILLA'"))
    assert entrenar.ejecutar() == 2
    assert "Historial insuficiente" in capsys.readouterr().err
    assert not (carpeta_vacia / NOMBRE_ARCHIVO).exists()
    assert recorrido(cliente, login)[1] is None
