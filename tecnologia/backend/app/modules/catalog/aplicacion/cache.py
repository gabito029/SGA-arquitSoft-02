"""Contrato de la caché del catálogo (incremento 003; contracts/cache-catalogo.md).

Lo cumplen ``CacheTTL`` (en memoria, una por proceso) y ``CacheRedis`` (compartida por todas las
instancias, DV-11). ``ConsultarCatalogo`` depende solo de este protocolo: cambiar de caché no
cambia el caso de uso (inversión de dependencias, sustitución de Liskov).
"""

from collections.abc import Callable, Hashable
from typing import Any, Protocol


class CacheCatalogo(Protocol):
    def obtener_o_calcular(self, clave: Hashable, calcular: Callable[[], Any]) -> Any:
        """Devuelve el valor guardado para ``clave`` o lo calcula, lo guarda y lo devuelve."""
        ...

    def invalidar(self, clave: Hashable | None = None) -> int:
        """Borra una entrada, o todas si no se indica la clave. Devuelve cuántas borró."""
        ...


class MemoriaDePeticion:
    """Memoria de una sola petición delante de la caché compartida (incremento 003).

    La bandeja consulta el mismo órgano y el mismo almacén en cada fila: sin esta memoria, una
    página de 20 solicitudes hacía 80 lecturas a Redis (un viaje de red y una decodificación cada
    una). Con ella, cada clave se lee una vez por petición. Vive lo que dura el caso de uso (se
    crea en cada ``construir_consulta_catalogo``), así que no guarda datos entre peticiones y la
    invalidación compartida sigue viéndose en la petición siguiente.
    """

    def __init__(self, base: CacheCatalogo) -> None:
        self._base = base
        self._valores: dict[Hashable, Any] = {}

    def obtener_o_calcular(self, clave: Hashable, calcular: Callable[[], Any]) -> Any:
        if clave not in self._valores:
            self._valores[clave] = self._base.obtener_o_calcular(clave, calcular)
        return self._valores[clave]

    def invalidar(self, clave: Hashable | None = None) -> int:
        if clave is None:
            self._valores.clear()
        else:
            self._valores.pop(clave, None)
        return self._base.invalidar(clave)
