"""Bucle del autoescalador (T037): mide, decide con la política pura, escala y registra.

Si algo falla (medición o ``docker compose``), lo registra y sigue en el ciclo siguiente; la API
conserva las réplicas que tenga (FR-026, research R13).
"""

import sys
import time
from collections.abc import Callable
from datetime import datetime
from typing import Protocol
from zoneinfo import ZoneInfo

from autoescalador.configuracion import Configuracion, ConfiguracionInvalida, cargar
from autoescalador.docker_cli import ErrorDocker, EscaladorCompose, MedidorDocker
from autoescalador.politica import Accion, Estado, decidir
from autoescalador.registro import Decision, Registro

ZONA = ZoneInfo("America/Lima")


class Medidor(Protocol):
    def replicas(self) -> list[str]: ...

    def cpu(self, nombres: list[str]) -> dict[str, float]: ...


class Escalador(Protocol):
    def escalar(self, replicas: int) -> None: ...


class Autoescalador:
    def __init__(
        self,
        configuracion: Configuracion,
        medidor: Medidor,
        escalador: Escalador,
        registro: Registro,
        reloj: Callable[[], float] = time.monotonic,
        ahora: Callable[[], datetime] = lambda: datetime.now(ZONA),
    ) -> None:
        self._c = configuracion
        self._medidor = medidor
        self._escalador = escalador
        self._registro = registro
        self._reloj = reloj
        self._ahora = ahora
        self._estado = Estado()
        self._ultimo_latido: float | None = None

    def _anotar(self, accion, cpu, por_replica, antes, despues, motivo) -> None:
        self._registro.escribir(
            Decision(self._ahora(), accion, cpu, por_replica, antes, despues, motivo)
        )

    def ciclo(self) -> None:
        try:
            nombres = self._medidor.replicas()
            por_replica = self._medidor.cpu(nombres)
        except (ErrorDocker, ValueError, KeyError, OSError) as error:
            self._anotar(Accion.SIN_METRICAS, None, {}, 0, 0, f"error al medir: {error}")
            return
        replicas = len(nombres)
        cpu = sum(por_replica.values()) / len(por_replica) if por_replica else None

        if self._latido_pendiente():
            self._anotar(Accion.LATIDO, cpu, por_replica, replicas, replicas, "latido")
        if not self._c.activo:
            return

        resultado = decidir(self._c.politica, self._estado, cpu, replicas)
        self._estado = resultado.estado
        if resultado.accion is None:
            return
        despues = resultado.replicas_despues
        if despues != replicas:
            try:
                self._escalador.escalar(despues)
            except (ErrorDocker, OSError) as error:
                self._anotar(
                    Accion.ERROR_ESCALADO,
                    cpu,
                    por_replica,
                    replicas,
                    replicas,
                    f"{resultado.motivo}; docker compose falló: {error}",
                )
                return
        self._anotar(resultado.accion, cpu, por_replica, replicas, despues, resultado.motivo)

    def _latido_pendiente(self) -> bool:
        ahora = self._reloj()
        if self._ultimo_latido is None or ahora - self._ultimo_latido >= self._c.latido_segundos:
            self._ultimo_latido = ahora
            return True
        return False

    def correr(self, dormir: Callable[[float], None] = time.sleep) -> None:
        while True:
            inicio = self._reloj()
            self.ciclo()
            dormir(max(0.0, self._c.politica.intervalo_segundos - (self._reloj() - inicio)))


def main() -> int:
    try:
        configuracion = cargar()
    except ConfiguracionInvalida as error:
        print(f"Configuración inválida del autoescalador: {error}", file=sys.stderr, flush=True)
        return 2
    c = configuracion
    Autoescalador(
        c,
        MedidorDocker(c.proyecto_nombre, c.servicio),
        EscaladorCompose(c.proyecto_nombre, c.proyecto_dir, c.compose_archivo, c.servicio),
        Registro(c.registro),
    ).correr()
    return 0
