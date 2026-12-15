"""Política del autoescalador (research R10; data-model.md §6 y §7). Pura: sin Docker ni reloj.

Cada ciclo recibe el CPU promedio de las réplicas y cuántas hay, y decide:

- **Subir 1** si todas las muestras de la ventana de subida superan ``umbral_subida``.
- **Bajar 1** si todas las de la ventana de bajada están por debajo de ``umbral_bajada``.
- Nunca pasa de ``replicas_max`` ni baja de ``replicas_min``; si hay menos que el mínimo, sube a él.
- Después de cualquier decisión vacía las muestras: es el enfriamiento entre cambios.
- Un ciclo sin métricas no decide y no cuenta como muestra.
"""

from dataclasses import dataclass, field
from enum import StrEnum


class Accion(StrEnum):
    SUBIR = "SUBIR"
    BAJAR = "BAJAR"
    MANTENER_EN_MAXIMO = "MANTENER_EN_MAXIMO"
    MANTENER_EN_MINIMO = "MANTENER_EN_MINIMO"
    SIN_METRICAS = "SIN_METRICAS"
    ERROR_ESCALADO = "ERROR_ESCALADO"
    LATIDO = "LATIDO"


@dataclass(frozen=True)
class Politica:
    umbral_subida: float = 70.0
    umbral_bajada: float = 30.0
    intervalo_segundos: int = 15
    ventana_subida_segundos: int = 60
    ventana_bajada_segundos: int = 300
    replicas_min: int = 2
    replicas_max: int = 4

    @property
    def muestras_subida(self) -> int:
        return self.ventana_subida_segundos // self.intervalo_segundos

    @property
    def muestras_bajada(self) -> int:
        return self.ventana_bajada_segundos // self.intervalo_segundos


@dataclass(frozen=True)
class Estado:
    """Las últimas muestras de CPU promedio, de la más antigua a la más nueva."""

    muestras: tuple[float, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Resultado:
    accion: Accion | None  # None: nada que registrar en este ciclo
    replicas_despues: int
    motivo: str
    estado: Estado


def _todas(muestras: tuple[float, ...], n: int, condicion) -> bool:
    return len(muestras) >= n and all(condicion(m) for m in muestras[-n:])


def decidir(
    politica: Politica, estado: Estado, cpu_promedio: float | None, replicas: int
) -> Resultado:
    p = politica
    if cpu_promedio is None:
        return Resultado(Accion.SIN_METRICAS, replicas, "no se pudo medir el CPU", estado)
    if replicas < p.replicas_min:
        return Resultado(
            Accion.SUBIR,
            p.replicas_min,
            f"hay {replicas} réplicas y el mínimo es {p.replicas_min}",
            Estado(),
        )

    largo = max(p.muestras_subida, p.muestras_bajada)
    muestras = (*estado.muestras, cpu_promedio)[-largo:]
    nuevo = Estado(muestras)

    if _todas(muestras, p.muestras_subida, lambda m: m > p.umbral_subida):
        motivo = f"CPU > {p.umbral_subida:g} % durante {p.ventana_subida_segundos} s"
        if replicas < p.replicas_max:
            return Resultado(Accion.SUBIR, replicas + 1, motivo, Estado())
        return Resultado(Accion.MANTENER_EN_MAXIMO, replicas, motivo, Estado())

    if _todas(muestras, p.muestras_bajada, lambda m: m < p.umbral_bajada):
        motivo = f"CPU < {p.umbral_bajada:g} % durante {p.ventana_bajada_segundos} s"
        if replicas > p.replicas_min:
            return Resultado(Accion.BAJAR, replicas - 1, motivo, Estado())
        return Resultado(Accion.MANTENER_EN_MINIMO, replicas, motivo, Estado())

    return Resultado(None, replicas, "", nuevo)
