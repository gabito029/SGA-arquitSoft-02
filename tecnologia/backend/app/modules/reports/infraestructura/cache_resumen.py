"""Caché de los contadores del resumen en Redis (006, US6; data-model.md §5; research R16).

- Clave ``sga:resumen:v1:g{generacion}:{usuario_id}``, vence a los ``segundos`` (30 a 60).
- Valor: JSON con **solo enteros** (por estado, firmadas y rechazadas); nada de códigos, ids ni
  datos de solicitudes (DV-11). ``estado_de_mi_nivel`` y ``total`` se calculan al responder.
- Invalidar es ``INCR sga:resumen:generacion``: O(1) e invalida a todos a la vez; las claves viejas
  vencen solas. La generación se lee **una vez** por consulta y se guarda bajo esa misma clave: si
  una invalidación llega mientras se calcula, lo calculado queda en la generación vieja, que ya
  nadie lee.
- Si Redis falla, se lee de PostgreSQL y la caché se pausa ``PAUSA_TRAS_FALLO`` segundos (no menos
  que el vencimiento: al volver, ya no queda ninguna entrada que una invalidación perdida dejara
  vieja en esta instancia).
"""

import json
import logging
import threading
import time
import uuid
from collections.abc import Callable

import redis

from app.modules.reports.dominio.puertos import Conteos

PREFIJO = "sga:resumen:v1:"
CLAVE_GENERACION = "sga:resumen:generacion"
PAUSA_TRAS_FALLO = 60.0

registro = logging.getLogger(__name__)


def a_json(conteos: Conteos) -> str:
    return json.dumps(
        {
            "totales_por_estado": {str(e): int(n) for e, n in conteos.totales_por_estado.items()},
            "firmadas": int(conteos.firmadas),
            "rechazadas": int(conteos.rechazadas),
        },
        sort_keys=True,
    )


def desde_json(texto: str | bytes) -> Conteos:
    dato = json.loads(texto)
    totales = {str(e): n for e, n in dato["totales_por_estado"].items()}
    enteros = [*totales.values(), dato["firmadas"], dato["rechazadas"]]
    if not all(type(n) is int for n in enteros):
        raise ValueError("La caché del resumen solo guarda enteros.")
    return Conteos(
        totales_por_estado=totales, firmadas=dato["firmadas"], rechazadas=dato["rechazadas"]
    )


class SinCache:
    """Sin Redis o con ``RESUMEN_CACHE_ACTIVA=false``: siempre se lee de PostgreSQL."""

    def obtener_o_calcular(self, usuario_id: uuid.UUID, calcular: Callable[[], Conteos]) -> Conteos:
        return calcular()

    def invalidar(self) -> None:
        return None


class CacheContadoresRedis:
    def __init__(
        self,
        cliente: redis.Redis,
        segundos: int,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self._cliente = cliente
        self._segundos = int(segundos)
        self._reloj = reloj
        self._candado = threading.Lock()
        self._pausado_hasta = 0.0

    def _disponible(self) -> bool:
        with self._candado:
            return self._reloj() >= self._pausado_hasta

    def _fallo(self, operacion: str, error: Exception) -> None:
        with self._candado:
            self._pausado_hasta = self._reloj() + max(PAUSA_TRAS_FALLO, self._segundos)
        registro.warning(
            "Redis no respondió al %s del resumen (%s); se lee de PostgreSQL por %.0f s.",
            operacion,
            error,
            max(PAUSA_TRAS_FALLO, self._segundos),
        )

    def _clave(self, generacion: int, usuario_id: uuid.UUID) -> str:
        return f"{PREFIJO}g{generacion}:{usuario_id}"

    def obtener_o_calcular(self, usuario_id: uuid.UUID, calcular: Callable[[], Conteos]) -> Conteos:
        if not self._disponible():
            return calcular()
        try:
            valor = self._cliente.get(CLAVE_GENERACION)
            clave = self._clave(int(valor) if valor is not None else 0, usuario_id)
            guardado = self._cliente.get(clave)
        except redis.RedisError as error:
            self._fallo("leer", error)
            return calcular()
        if guardado is not None:
            try:
                return desde_json(guardado)
            except (ValueError, KeyError, TypeError) as error:
                registro.warning(
                    "Entrada inválida en la caché del resumen (%s); se recalcula.", error
                )
        conteos = calcular()
        try:
            self._cliente.set(clave, a_json(conteos), ex=self._segundos)
        except redis.RedisError as error:
            self._fallo("guardar", error)
        return conteos

    def invalidar(self) -> None:
        try:
            self._cliente.incr(CLAVE_GENERACION)
        except redis.RedisError as error:
            # La caché de esta instancia se pausa más que el vencimiento: no sirve datos viejos.
            self._fallo("invalidar", error)
