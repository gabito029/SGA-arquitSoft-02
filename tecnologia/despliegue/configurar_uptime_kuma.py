"""Configura Uptime Kuma para el SGA en producción (incremento 004; research §8, EQ-06).

Crea el usuario administrador si la instancia es nueva e idempotentemente los monitores HTTP que
revisan ``/health`` cada 20 segundos (lo que fija EQ-06 en ``docs/``):

- ``SGA público``: https://sga.bluescreen404.me/health (a través de Cloudflare).
- ``API instancia 1`` y ``API instancia 2``: cada réplica de la API dentro de la red de Compose.
  Con 2 réplicas, solo estos monitores ven la caída de un contenedor (``docker kill``).

La contraseña llega por la variable de entorno ``UPTIME_KUMA_CONTRASENA``; nunca se imprime ni se
versiona. Uso dentro de la red de Compose del servidor (sin publicar el panel en Internet)::

    docker run --rm -i --network sga_default -e UPTIME_KUMA_CONTRASENA \
        -v /opt/sga/tecnologia/despliegue:/s:ro python:3.12-slim \
        sh -c "pip install -q uptime-kuma-api==1.2.1 && python /s/configurar_uptime_kuma.py"
"""

import os
import sys

from uptime_kuma_api import MonitorType, UptimeKumaApi

URL_KUMA = os.environ.get("UPTIME_KUMA_URL", "http://monitoreo:3001")
USUARIO = os.environ.get("UPTIME_KUMA_USUARIO", "sga-admin")
INTERVALO = 20  # segundos (EQ-06)

MONITORES = [
    ("SGA público", "https://sga.bluescreen404.me/health"),
    ("API instancia 1", "http://sga-api-1:8000/health"),
    ("API instancia 2", "http://sga-api-2:8000/health"),
]


def main() -> int:
    contrasena = os.environ.get("UPTIME_KUMA_CONTRASENA")
    if not contrasena:
        print("Defina UPTIME_KUMA_CONTRASENA.", file=sys.stderr)
        return 1

    with UptimeKumaApi(URL_KUMA, timeout=30) as api:
        if api.need_setup():
            api.setup(USUARIO, contrasena)
            print(f"Administrador '{USUARIO}' creado.")
        api.login(USUARIO, contrasena)

        existentes = {m["name"]: m for m in api.get_monitors()}
        for nombre, url in MONITORES:
            datos = dict(
                type=MonitorType.HTTP,
                name=nombre,
                url=url,
                interval=INTERVALO,
                retryInterval=INTERVALO,
                maxretries=0,  # la primera respuesta fallida ya cuenta como caída
            )
            if nombre in existentes:
                api.edit_monitor(existentes[nombre]["id"], **datos)
                print(f"Monitor actualizado: {nombre} -> {url} cada {INTERVALO} s")
            else:
                api.add_monitor(**datos)
                print(f"Monitor creado: {nombre} -> {url} cada {INTERVALO} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
