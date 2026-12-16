"""Reentrenar el detector de pedidos inusuales (007; contracts/comandos-ia.md, Reentrenar).

    python -m app.modules.rules.entrenar [--si-no-existe]

1. Agrega a ``historial_pedido`` (origen SOLICITUD) las líneas de las solicitudes aprobadas o
   despachadas que aún no están; la unicidad parcial evita duplicarlas (aclaración Q3).
2. Entrena con todo el historial y guarda de forma atómica en ``$MODELOS_DIR/detector.joblib``.

Códigos de salida: 0 bien (o ya había modelo con ``--si-no-existe``); 2 historial insuficiente,
sin tocar el modelo anterior.
"""

import argparse
import sys
import time

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as insert_pg
from sqlalchemy.orm import Session

from app.core.base_datos import obtener_fabrica_sesiones
from app.core.config import obtener_configuracion
from app.modules.rules.aplicacion.entrenar_modelo import (
    HistorialInsuficiente,
    Parametros,
    entrenar,
)
from app.modules.rules.dominio.deteccion import LineaPedido
from app.modules.rules.dominio.puertos import LecturaPedidosAprobados
from app.modules.rules.infraestructura.dependencias import construir_almacen_modelo
from app.modules.rules.infraestructura.modelos import HistorialPedidoModelo


def parametros() -> Parametros:
    c = obtener_configuracion()
    return Parametros(
        factor_minimo=c.detector_factor_minimo,
        minimo_pedidos_unidad=c.detector_minimo_pedidos_unidad,
        minimo_lineas=c.detector_minimo_lineas,
    )


def sumar_aprobadas(sesion: Session, lectura: LecturaPedidosAprobados) -> int:
    filas = [
        {
            "unidad_id": li.unidad_id,
            "item_id": li.item_id,
            "cantidad": li.cantidad,
            "monto": li.monto,
            "pedido_en": li.pedido_en,
            "origen": "SOLICITUD",
            "requerimiento_id": li.requerimiento_id,
        }
        for li in lectura.lineas_aprobadas()
    ]
    if not filas:
        return 0
    antes = _contar(sesion)
    sesion.execute(
        insert_pg(HistorialPedidoModelo)
        .values(filas)
        .on_conflict_do_nothing(
            index_elements=["requerimiento_id", "item_id"],
            index_where=HistorialPedidoModelo.requerimiento_id.is_not(None),
        )
    )
    # rowcount no es fiable con ON CONFLICT en psycopg (devuelve -1): se cuenta antes y después.
    return _contar(sesion) - antes


def _contar(sesion: Session) -> int:
    return sesion.execute(
        select(func.count())
        .select_from(HistorialPedidoModelo)
        .where(HistorialPedidoModelo.origen == "SOLICITUD")
    ).scalar_one()


def leer_historial(sesion: Session) -> list[LineaPedido]:
    filas = sesion.execute(
        select(
            HistorialPedidoModelo.unidad_id,
            HistorialPedidoModelo.item_id,
            HistorialPedidoModelo.cantidad,
            HistorialPedidoModelo.monto,
        )
    ).all()
    return [LineaPedido(f.unidad_id, f.item_id, f.cantidad, f.monto) for f in filas]


def _lectura(sesion: Session) -> LecturaPedidosAprobados:
    from app.modules.requests.infraestructura.dependencias import construir_lectura_aprobados

    return construir_lectura_aprobados(sesion)


def ejecutar(si_no_existe: bool = False) -> int:
    almacen = construir_almacen_modelo()
    if si_no_existe and almacen.existe_valido():
        print("Ya hay un modelo válido; no se reentrena.")
        return 0
    inicio = time.monotonic()
    with obtener_fabrica_sesiones()() as sesion, sesion.begin():
        nuevas = sumar_aprobadas(sesion, _lectura(sesion))
        lineas = leer_historial(sesion)
    try:
        artefacto = entrenar(lineas, parametros())
    except HistorialInsuficiente as error:
        print(str(error), file=sys.stderr)
        return 2
    almacen.guardar(artefacto)
    segundos = time.monotonic() - inicio
    print(
        f"Modelo {artefacto['version']} entrenado con {artefacto['lineas']} líneas "
        f"en {segundos:.1f} s ({nuevas} líneas nuevas de solicitudes aprobadas)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument(
        "--si-no-existe", action="store_true", help="No entrena si ya hay un modelo válido."
    )
    return ejecutar(analizador.parse_args(argv).si_no_existe)


if __name__ == "__main__":
    sys.exit(main())
