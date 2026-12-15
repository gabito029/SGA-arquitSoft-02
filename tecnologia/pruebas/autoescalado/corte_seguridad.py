"""Corte de seguridad para las pruebas de carga contra producción (006, EQ-09).

Lee la salida CSV de k6 (K6_OUT=csv=<archivo>, sin comprimir) mientras corre y agrupa
http_req_failed en ventanas de 10 s. Si las 6 ventanas del último minuto tienen más del 5 % de
errores, detiene k6 por su API REST local: todos los VU paran, así que la carga baja a 0.

Uso: python corte_seguridad.py <k6.csv> [--umbral 0.05] [--ventanas 6] [--api http://localhost:6565]
Termina solo cuando k6 deja de responder en su API (la prueba terminó).
"""

import argparse
import json
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

VENTANA_S = 10


def k6_vivo(api: str) -> bool:
    try:
        with urllib.request.urlopen(f"{api}/v1/status", timeout=3):
            return True
    except (urllib.error.URLError, OSError):
        return False


def detener_k6(api: str) -> None:
    cuerpo = {"data": {"type": "status", "id": "default", "attributes": {"stopped": True}}}
    peticion = urllib.request.Request(
        f"{api}/v1/status",
        data=json.dumps(cuerpo).encode(),
        method="PATCH",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=5):
        pass


def registrar(mensaje: str) -> None:
    print(f"[corte {time.strftime('%H:%M:%S')}] {mensaje}", flush=True)


def main() -> int:
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("csv")
    argumentos.add_argument("--umbral", type=float, default=0.05)
    argumentos.add_argument("--ventanas", type=int, default=6)
    argumentos.add_argument("--api", default="http://localhost:6565")
    a = argumentos.parse_args()

    total, fallidas = defaultdict(int), defaultdict(int)
    columnas, resto, posicion = None, "", 0
    visto_k6 = False
    registrar(f"vigilando {a.csv}: corte si > {a.umbral:.0%} durante {a.ventanas * VENTANA_S} s")
    while True:
        time.sleep(VENTANA_S)
        vivo = k6_vivo(a.api)
        visto_k6 = visto_k6 or vivo
        ruta = Path(a.csv)
        if ruta.exists():
            with open(ruta, encoding="utf-8") as f:
                f.seek(posicion)
                datos = resto + f.read()
                posicion = f.tell()
            lineas = datos.split("\n")
            resto = lineas.pop()  # la última puede estar incompleta
            for linea in lineas:
                campos = linea.split(",")
                if columnas is None:
                    columnas = {nombre: i for i, nombre in enumerate(campos)}
                    continue
                if campos[columnas["metric_name"]] != "http_req_failed":
                    continue
                ventana = int(campos[columnas["timestamp"]]) // VENTANA_S
                total[ventana] += 1
                fallidas[ventana] += float(campos[columnas["metric_value"]]) > 0
        # Solo ventanas ya cerradas: la actual todavía recibe filas.
        actual = int(time.time()) // VENTANA_S
        ultimas = [actual - 1 - i for i in range(a.ventanas)]
        tasas = [fallidas[v] / total[v] if total[v] else None for v in ultimas]
        if all(t is not None and t > a.umbral for t in tasas):
            registrar(f"CORTE: errores por ventana del último minuto {[f'{t:.0%}' for t in tasas]}")
            detener_k6(a.api)
            registrar("k6 detenido")
            return 2
        if visto_k6 and not vivo:
            registrar("k6 terminó; sin corte")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
