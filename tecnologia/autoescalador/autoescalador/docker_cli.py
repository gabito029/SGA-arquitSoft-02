"""Adaptadores sobre la CLI de Docker (research R10, R13).

- ``MedidorDocker``: réplicas en ejecución del servicio (por etiquetas de Compose) y su CPU con
  ``docker stats --no-stream``. ``CPUPerc`` es el porcentaje de **un núcleo** del servidor, así que
  se divide por el límite de CPU de cada réplica (``HostConfig.NanoCpus``, con ``docker inspect``):
  70 % significa 70 % de su límite, con 2 o con 4 réplicas.
- ``EscaladorCompose``: ``docker compose ... up -d --no-build --no-deps --no-recreate --scale``,
  solo sobre el servicio de la API.

``DOCKER_HOST`` apunta al proxy del socket; estos comandos solo usan las rutas que el proxy permite.
"""

import json
import subprocess
from collections.abc import Callable, Sequence

Ejecutor = Callable[[Sequence[str]], subprocess.CompletedProcess]


def ejecutar(comando: Sequence[str]) -> subprocess.CompletedProcess:
    return subprocess.run(list(comando), capture_output=True, text=True, timeout=120, check=False)


class ErrorDocker(RuntimeError):
    pass


def _porcentaje(texto: str) -> float:
    return float(texto.strip().rstrip("%") or 0)


class MedidorDocker:
    def __init__(self, proyecto: str, servicio: str, ejecutor: Ejecutor = ejecutar) -> None:
        self._proyecto = proyecto
        self._servicio = servicio
        self._ejecutor = ejecutor

    def replicas(self) -> list[str]:
        r = self._ejecutor(
            [
                "docker",
                "ps",
                "--filter",
                f"label=com.docker.compose.project={self._proyecto}",
                "--filter",
                f"label=com.docker.compose.service={self._servicio}",
                "--format",
                "{{.Names}}",
            ]
        )
        if r.returncode != 0:
            raise ErrorDocker(r.stderr.strip() or "docker ps falló")
        return sorted(n for n in r.stdout.split() if n)

    def cpu(self, nombres: list[str]) -> dict[str, float]:
        if not nombres:
            return {}
        r = self._ejecutor(["docker", "stats", "--no-stream", "--format", "{{json .}}", *nombres])
        if r.returncode != 0:
            raise ErrorDocker(r.stderr.strip() or "docker stats falló")
        limites = self._limites(nombres)
        medidas: dict[str, float] = {}
        for linea in r.stdout.splitlines():
            if linea.strip():
                fila = json.loads(linea)
                nombre = fila["Name"]
                medidas[nombre] = _porcentaje(fila["CPUPerc"]) / limites.get(nombre, 1.0)
        return medidas

    def _limites(self, nombres: list[str]) -> dict[str, float]:
        """Límite de CPU de cada réplica en núcleos; 1.0 si no tiene límite."""
        r = self._ejecutor(
            ["docker", "inspect", "--format", "{{.Name}} {{.HostConfig.NanoCpus}}", *nombres]
        )
        if r.returncode != 0:
            raise ErrorDocker(r.stderr.strip() or "docker inspect falló")
        limites: dict[str, float] = {}
        for linea in r.stdout.splitlines():
            partes = linea.split()
            if len(partes) == 2:
                nano = int(partes[1])
                limites[partes[0].lstrip("/")] = nano / 1e9 if nano > 0 else 1.0
        return limites


class EscaladorCompose:
    def __init__(
        self,
        proyecto: str,
        directorio: str,
        archivo: str,
        servicio: str,
        ejecutor: Ejecutor = ejecutar,
    ) -> None:
        self._base = ["docker", "compose", "-p", proyecto, "--project-directory", directorio]
        self._base += ["-f", f"{directorio}/{archivo}"]
        self._servicio = servicio
        self._ejecutor = ejecutor

    def escalar(self, replicas: int) -> None:
        r = self._ejecutor(
            [
                *self._base,
                "up",
                "-d",
                "--no-build",
                "--no-deps",
                "--no-recreate",
                "--scale",
                f"{self._servicio}={replicas}",
                self._servicio,
            ]
        )
        if r.returncode != 0:
            raise ErrorDocker((r.stderr or r.stdout).strip()[-500:] or "docker compose falló")
