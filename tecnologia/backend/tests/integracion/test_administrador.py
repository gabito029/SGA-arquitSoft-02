"""Incremento 006, fase 1 (T005): rol ADMINISTRADOR, órgano DITELE, usuario admin y umbrales.

Spec 006: US3 escenarios 1–3, FR-012 a FR-014, FR-014c; data-model.md §1 y §2.
"""

from sqlalchemy import text

from tests.integracion.apoyo import crear_enviada
from tests.integracion.conftest import _cargar_seeds


def test_admin_inicia_sesion_con_rol_administrador_y_organo_ditele(cliente, login):
    perfil = cliente.get("/api/v1/auth/me", headers=login("admin"))
    assert perfil.status_code == 200
    cuerpo = perfil.json()
    assert cuerpo["rol"] == "ADMINISTRADOR"
    assert cuerpo["organo"]["codigo"] == "DITELE"
    assert cuerpo["organo"]["nombre"] == "Dirección de Telemática y Estadística"
    assert cuerpo["almacen_id"] is None


def test_admin_no_ve_solicitudes(cliente, login):
    # Hay una solicitud enviada, pero el administrador no participa en el conducto regular.
    crear_enviada(cliente, login)

    bandeja = cliente.get("/api/v1/requerimientos", headers=login("admin"))
    assert bandeja.status_code == 200
    assert bandeja.json()["items"] == []
    assert bandeja.json()["total"] == 0


def test_seeds_dos_veces_no_duplican_organo_usuario_ni_umbrales(motor):
    def contar(conexion):
        return (
            conexion.scalar(text("SELECT count(*) FROM organo WHERE codigo = 'DITELE'")),
            conexion.scalar(text("SELECT count(*) FROM usuario WHERE usuario = 'admin'")),
            conexion.scalar(text("SELECT count(*) FROM stock")),
            conexion.scalar(text("SELECT sum(umbral) FROM stock")),
        )

    with motor.connect() as conexion:
        antes = contar(conexion)
    _cargar_seeds()
    _cargar_seeds()
    with motor.connect() as conexion:
        despues = contar(conexion)

    assert antes == despues
    assert antes[0] == 1 and antes[1] == 1


def test_cada_almacen_tiene_un_producto_bajo_umbral_y_otro_justo_en_el_umbral(motor):
    with motor.connect() as conexion:
        filas = conexion.execute(
            text(
                "SELECT a.nombre, i.codigo, s.cantidad, s.umbral "
                "FROM stock s JOIN item i ON i.id = s.item_id JOIN almacen a ON a.id = s.almacen_id"
            )
        ).all()
    por_almacen: dict[str, list[tuple[str, int, int]]] = {}
    for almacen, codigo, cantidad, umbral in filas:
        por_almacen.setdefault(almacen, []).append((codigo, cantidad, umbral))

    assert len(por_almacen) == 2
    for productos in por_almacen.values():
        assert all(umbral > 0 for _, _, umbral in productos)
        assert any(cantidad < umbral for _, cantidad, umbral in productos)
        assert any(cantidad == umbral for _, cantidad, umbral in productos)


def test_los_seeds_no_pisan_un_umbral_ya_cambiado(motor):
    with motor.begin() as conexion:
        conexion.execute(
            text(
                "UPDATE stock SET umbral = 999 "
                "WHERE item_id = (SELECT id FROM item WHERE codigo = 'INT-001')"
            )
        )
    _cargar_seeds()
    with motor.connect() as conexion:
        umbral = conexion.scalar(
            text(
                "SELECT umbral FROM stock "
                "WHERE item_id = (SELECT id FROM item WHERE codigo = 'INT-001')"
            )
        )
    assert umbral == 999


def test_el_umbral_no_puede_ser_negativo(motor):
    import pytest
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError), motor.begin() as conexion:
        conexion.execute(text("UPDATE stock SET umbral = -1"))
