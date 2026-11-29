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
