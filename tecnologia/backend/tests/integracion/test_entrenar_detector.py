"""Comando de reentrenamiento del detector (007; T024; US3; FR-010, FR-011; aclaración Q3)."""

from sqlalchemy import text

from app.modules.rules import entrenar
from app.modules.rules.infraestructura.almacen_modelo import NOMBRE_ARCHIVO, AlmacenModelo
from tests.integracion.apoyo import crear_aprobada, crear_enviada, cuerpo, firmar

LINEAS_SEMILLA = 448


def lineas(motor, origen: str) -> int:
    with motor.connect() as conexion:
        return conexion.execute(
            text("SELECT count(*) FROM historial_pedido WHERE origen = :o"), {"o": origen}
        ).scalar_one()


def test_entrena_y_guarda_el_modelo(motor, modelo_detector, capsys):
    almacen = AlmacenModelo(modelo_detector)
    artefacto = almacen.cargar()
    assert artefacto is not None
    assert artefacto["lineas"] == LINEAS_SEMILLA
    assert (modelo_detector / NOMBRE_ARCHIVO).exists()
    assert not (modelo_detector / "detector.tmp").exists()  # guardado atómico
    assert entrenar.ejecutar() == 0
    assert "entrenado con 448 líneas" in capsys.readouterr().out


def test_si_no_existe_no_reentrena(modelo_detector, capsys):
    capsys.readouterr()
    antes = (modelo_detector / NOMBRE_ARCHIVO).stat().st_mtime_ns
    assert entrenar.main(["--si-no-existe"]) == 0
    assert "no se reentrena" in capsys.readouterr().out
    assert (modelo_detector / NOMBRE_ARCHIVO).stat().st_mtime_ns == antes


def test_suma_las_aprobadas_y_no_las_rechazadas_ni_duplica(
    cliente, login, motor, modelo_detector, capsys
):
    crear_aprobada(cliente, login, cuerpo(("INT-001", 10), ("INT-002", 5)))
    rechazada = crear_enviada(cliente, login, cuerpo(("INT-003", 7)))
    assert (
        firmar(cliente, login, rechazada, "cmdte.bim11", "RECHAZAR", "No corresponde").status_code
        == 201
    )
    crear_enviada(cliente, login, cuerpo(("INT-005", 3)))  # pendiente: tampoco entra

    assert entrenar.ejecutar() == 0
    assert lineas(motor, "SOLICITUD") == 2
    assert "(2 líneas nuevas" in capsys.readouterr().out
    assert entrenar.ejecutar() == 0
    assert "(0 líneas nuevas" in capsys.readouterr().out
    assert lineas(motor, "SOLICITUD") == 2  # no duplica al repetir
    assert AlmacenModelo(modelo_detector).cargar()["lineas"] == LINEAS_SEMILLA + 2


def test_con_poco_historial_sale_con_2_y_no_toca_el_modelo(motor, modelo_detector, capsys):
    ruta = modelo_detector / NOMBRE_ARCHIVO
    antes = ruta.read_bytes()
    with motor.begin() as conexion:
        conexion.execute(
            text(
                "DELETE FROM historial_pedido WHERE id IN "
                "(SELECT id FROM historial_pedido ORDER BY id LIMIT 300)"
            )
        )
    assert entrenar.ejecutar() == 2
    assert "Historial insuficiente: 148 líneas (mínimo 200)." in capsys.readouterr().err
    assert ruta.read_bytes() == antes


def test_el_historial_no_aparece_en_bandejas_ni_auditoria(cliente, login, motor, modelo_detector):
    """Aclaración Q1: el historial ficticio no son solicitudes."""
    with motor.connect() as conexion:
        assert conexion.execute(text("SELECT count(*) FROM requerimiento")).scalar_one() == 0
        assert conexion.execute(text("SELECT count(*) FROM registro_auditoria")).scalar_one() == 0
    bandeja = cliente.get("/api/v1/requerimientos", headers=login("auditor")).json()
    assert bandeja["total"] == 0
