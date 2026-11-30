"""Orden manual para invalidar la caché del catálogo (FR-007; research §2).

Uso (en el contenedor de la API)::

    python -m app.modules.catalog.infraestructura.invalidar_cache

Con Redis, borra las entradas de todas las instancias a la vez. Con la caché en memoria solo
afecta al proceso que la ejecuta (cada instancia vence sola a los 300 s).
"""

import sys

import redis

from app.modules.catalog.infraestructura.dependencias import cache_configurada


def invalidar_catalogo() -> int:
    """Invalida la caché configurada y devuelve cuántas entradas borró (0 si está desactivada)."""
    cache = cache_configurada()
    return 0 if cache is None else cache.invalidar()


def main() -> int:
    try:
        borradas = invalidar_catalogo()
    except redis.RedisError as error:
        print(f"No se pudo invalidar la caché del catálogo: {error}", file=sys.stderr)
        return 1
    print(f"Caché del catálogo invalidada: {borradas} entradas borradas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
