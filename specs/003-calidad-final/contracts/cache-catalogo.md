# Contrato: caché del catálogo

## Protocolo `CacheCatalogo` (`app/modules/catalog/aplicacion/cache.py`)

```python
class CacheCatalogo(Protocol):
    def obtener_o_calcular(self, clave: Hashable, calcular: Callable[[], Any]) -> Any: ...
    def invalidar(self, clave: Hashable | None = None) -> None: ...
```

Lo cumplen `CacheTTL` (memoria, por proceso) y `CacheRedis` (compartida). `ConsultarCatalogo`
recibe `CacheCatalogo | None` (`None` = sin caché).

## Garantías que verifican las pruebas de contrato (ambas implementaciones)

1. La segunda llamada con la misma clave dentro del TTL no ejecuta `calcular`.
2. Vencido el TTL, `calcular` se ejecuta de nuevo.
3. `invalidar(clave)` fuerza el recálculo de esa clave y no de las demás.
4. `invalidar()` fuerza el recálculo de todas.
5. El valor devuelto es igual (`==`) al calculado, incluidos `None`, listas vacías, `Decimal`,
   `UUID` y enumeraciones.

## Garantías propias de `CacheRedis`

6. Dos instancias de `CacheRedis` sobre el mismo servidor comparten los valores (simula dos
   instancias de la API).
7. Si Redis lanza un error, `obtener_o_calcular` devuelve `calcular()` y registra una advertencia;
   durante los 30 s siguientes no intenta Redis.
8. `invalidar()` usa `SCAN` con el prefijo `sga:catalogo:v1:`; no borra claves ajenas.

## Memoria de la petición (`MemoriaDePeticion`)

Hallazgo de la primera medición de EQ-04 con Redis (p95 de 3 447 ms): la bandeja leía el mismo
órgano y el mismo almacén en cada fila, unas 80 lecturas a Redis por página. `construir_consulta_catalogo`
envuelve la caché configurada en una `MemoriaDePeticion`, que cumple el mismo protocolo y guarda
cada clave solo durante la petición:

9. Dentro de una petición, cada clave se lee una vez de la caché compartida.
10. Entre peticiones no guarda nada, así que la garantía 6 (invalidación vista por todas las
    instancias) no cambia.
