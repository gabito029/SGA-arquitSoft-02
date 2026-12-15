"""Cliente de Redis compartido por los módulos que usan caché (catálogo y reportes; research R16).

Vive en ``core`` para que Reportes no dependa de la infraestructura de Catálogo.
"""

import redis

TIEMPO_ESPERA_SEGUNDOS = 0.2


def crear_cliente(url: str) -> redis.Redis:
    """Cliente con tiempos de espera cortos: Redis no debe frenar la API si no responde."""
    return redis.Redis.from_url(
        url,
        socket_timeout=TIEMPO_ESPERA_SEGUNDOS,
        socket_connect_timeout=TIEMPO_ESPERA_SEGUNDOS,
        health_check_interval=30,
    )
