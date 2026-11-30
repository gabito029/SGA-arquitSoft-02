"""Caché del catálogo compartida en Redis (DV-11; research §1–§3; data-model.md §2).

Adaptador del protocolo ``CacheCatalogo``: todas las instancias de la API leen y escriben las mismas
entradas, así una invalidación se ve en todas (EQ-09). Reglas:

- Claves ``sga:catalogo:v1:<tipo>:<argumento>``; ``None`` se escribe ``*``. Al cambiar el formato
  de las entidades se sube la versión (``v2``) y las entradas viejas se ignoran.
- Valores en JSON con una etiqueta de tipo (nunca ``pickle``: leerlo de la red permitiría ejecutar
  código si Redis se comprometiera).
- Cada entrada vence a los ``segundos`` indicados (``SET … EX``).
- Si Redis falla, se registra una advertencia, se calcula desde PostgreSQL y las peticiones dejan
  de usar Redis (disyuntor). Cada ``PAUSA_TRAS_FALLO`` segundos un hilo en segundo plano prueba
  ``PING`` y, si responde, se reanuda: ninguna petición espera a un Redis caído.
- La caché nunca guarda sesiones ni datos de negocio (FR-010).
"""

import dataclasses
import json
import logging
import threading
import time
import uuid
from collections.abc import Callable, Hashable
from decimal import Decimal
from enum import Enum
from typing import Any, get_type_hints

import redis

from app.modules.catalog.dominio.entidades import Almacen, Item, Organo
from app.modules.catalog.dominio.tipos import Categoria, TipoOrgano

PREFIJO = "sga:catalogo:v1:"
PAUSA_TRAS_FALLO = 30.0
TIEMPO_ESPERA_SEGUNDOS = 0.2

registro = logging.getLogger(__name__)

_ENTIDADES: dict[str, type] = {"Item": Item, "Organo": Organo, "Almacen": Almacen}
_ENUMS: dict[Any, type[Enum]] = {Categoria: Categoria, TipoOrgano: TipoOrgano}


def clave_redis(clave: Hashable) -> str:
    partes = clave if isinstance(clave, tuple) else (clave,)
    return PREFIJO + ":".join("*" if p is None else str(p) for p in partes)


def _codificar_campo(valor: Any) -> Any:
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, uuid.UUID | Decimal):
        return str(valor)
    return valor


def _codificar(valor: Any) -> Any:
    if valor is None:
        return {"t": "nulo"}
    if isinstance(valor, list):
        return {"t": "lista", "v": [_codificar(v) for v in valor]}
    nombre = type(valor).__name__
    if nombre in _ENTIDADES and dataclasses.is_dataclass(valor):
        campos = {
            f.name: _codificar_campo(getattr(valor, f.name)) for f in dataclasses.fields(valor)
        }
        return {"t": nombre, **campos}
    raise TypeError(f"Tipo no admitido en la caché del catálogo: {nombre}")


def _decodificar_campo(tipo: Any, valor: Any) -> Any:
    if valor is None:
        return None
    # Uniones con None (por ejemplo ``uuid.UUID | None``): se usa el tipo no nulo.
    argumentos = [a for a in getattr(tipo, "__args__", ()) if a is not type(None)]
    if argumentos:
        tipo = argumentos[0]
    if tipo is uuid.UUID:
        return uuid.UUID(valor)
    if tipo is Decimal:
        return Decimal(valor)
    if tipo in _ENUMS:
        return _ENUMS[tipo](valor)
    return valor


def _decodificar(dato: Any) -> Any:
    etiqueta = dato["t"]
    if etiqueta == "nulo":
        return None
    if etiqueta == "lista":
        return [_decodificar(v) for v in dato["v"]]
    clase = _ENTIDADES[etiqueta]
    tipos = get_type_hints(clase)
    return clase(**{n: _decodificar_campo(tipos[n], dato[n]) for n in tipos})


def crear_cliente(url: str) -> redis.Redis:
    """Cliente con tiempos de espera cortos: Redis no debe frenar la API si no responde."""
    return redis.Redis.from_url(
        url,
        socket_timeout=TIEMPO_ESPERA_SEGUNDOS,
        socket_connect_timeout=TIEMPO_ESPERA_SEGUNDOS,
        health_check_interval=30,
    )


def _en_segundo_plano(tarea: Callable[[], None]) -> None:
    threading.Thread(target=tarea, name="sondeo-redis", daemon=True).start()


class CacheRedis:
    def __init__(
        self,
        cliente: redis.Redis,
        segundos: int,
        reloj: Callable[[], float] = time.monotonic,
        lanzar: Callable[[Callable[[], None]], None] = _en_segundo_plano,
    ) -> None:
        self._cliente = cliente
        self._segundos = int(segundos)
        self._reloj = reloj
        self._lanzar = lanzar
        self._candado = threading.Lock()
        self._pausado = False
        self._pausado_hasta = 0.0
        self._sondeando = False

    def _disponible(self) -> bool:
        """False mientras Redis está en pausa. Vencida la pausa, el reintento (un ``PING``) se
        hace en segundo plano: ninguna petición espera a un Redis caído (ni su DNS)."""
        with self._candado:
            if not self._pausado:
                return True
            if self._reloj() >= self._pausado_hasta and not self._sondeando:
                self._sondeando = True
                self._pausado_hasta = self._reloj() + PAUSA_TRAS_FALLO
                self._lanzar(self._sondear)
            return False

    def _sondear(self) -> None:
        try:
            self._cliente.ping()
        except redis.RedisError:
            with self._candado:
                self._sondeando = False
            return
        with self._candado:
            self._pausado = False
            self._sondeando = False
        registro.warning("Redis volvió a responder; el catálogo vuelve a la caché compartida.")

    def _fallo(self, operacion: str, error: Exception) -> None:
        with self._candado:
            self._pausado = True
            self._pausado_hasta = self._reloj() + PAUSA_TRAS_FALLO
        registro.warning(
            "Redis no respondió al %s (%s); el catálogo se lee de PostgreSQL y se reintenta en "
            "segundo plano cada %.0f s.",
            operacion,
            error,
            PAUSA_TRAS_FALLO,
        )

    def obtener_o_calcular(self, clave: Hashable, calcular: Callable[[], Any]) -> Any:
        if not self._disponible():
            return calcular()
        texto = clave_redis(clave)
        try:
            guardado = self._cliente.get(texto)
        except redis.RedisError as error:
            self._fallo("leer", error)
            return calcular()
        if guardado is not None:
            try:
                return _decodificar(json.loads(guardado))
            except (ValueError, KeyError, TypeError) as error:
                registro.warning(
                    "Entrada inválida en la caché (%s): se recalcula. %s", texto, error
                )
        valor = calcular()
        try:
            self._cliente.set(texto, json.dumps(_codificar(valor)), ex=self._segundos)
        except redis.RedisError as error:
            self._fallo("guardar", error)
        return valor

    def invalidar(self, clave: Hashable | None = None) -> int:
        """Borra una entrada o todas las del prefijo (``SCAN``, nunca ``KEYS``).

        Si Redis falla, propaga ``redis.RedisError``: quien invalida debe saber que no se pudo.
        """
        if clave is not None:
            return int(self._cliente.delete(clave_redis(clave)))
        borradas = 0
        lote: list[bytes] = []
        for encontrada in self._cliente.scan_iter(match=PREFIJO + "*", count=500):
            lote.append(encontrada)
            if len(lote) >= 500:
                borradas += int(self._cliente.delete(*lote))
                lote.clear()
        if lote:
            borradas += int(self._cliente.delete(*lote))
        return borradas
