"""Configuración por variables de entorno (data-model.md §7). Inválida → error claro y salida."""

import os
from collections.abc import Mapping
from dataclasses import dataclass

from autoescalador.politica import Politica


class ConfiguracionInvalida(ValueError):
    pass


@dataclass(frozen=True)
class Configuracion:
    activo: bool
    politica: Politica
    proyecto_dir: str
    proyecto_nombre: str
    compose_archivo: str
    servicio: str = "api"
    registro: str = "/var/log/autoescalador/decisiones.jsonl"
    latido_segundos: int = 300


def _entero(entorno: Mapping[str, str], nombre: str, defecto: int) -> int:
    valor = entorno.get(nombre, str(defecto)).strip()
    try:
        return int(valor)
    except ValueError:
        raise ConfiguracionInvalida(f"{nombre}={valor!r} no es un número entero") from None


def _decimal(entorno: Mapping[str, str], nombre: str, defecto: float) -> float:
    valor = entorno.get(nombre, str(defecto)).strip()
    try:
        return float(valor)
    except ValueError:
        raise ConfiguracionInvalida(f"{nombre}={valor!r} no es un número") from None


def _booleano(entorno: Mapping[str, str], nombre: str, defecto: bool) -> bool:
    valor = entorno.get(nombre, "true" if defecto else "false").strip().lower()
    if valor in {"true", "1", "si", "sí", "yes"}:
        return True
    if valor in {"false", "0", "no"}:
        return False
    raise ConfiguracionInvalida(f"{nombre}={valor!r} debe ser true o false")


def cargar(entorno: Mapping[str, str] | None = None) -> Configuracion:
    e = os.environ if entorno is None else entorno
    intervalo = _entero(e, "INTERVALO_SEGUNDOS", 15)
    subida = _decimal(e, "UMBRAL_SUBIDA", 70)
    bajada = _decimal(e, "UMBRAL_BAJADA", 30)
    v_subida = _entero(e, "VENTANA_SUBIDA_SEGUNDOS", 60)
    v_bajada = _entero(e, "VENTANA_BAJADA_SEGUNDOS", 300)
    minimo = _entero(e, "REPLICAS_MIN", 2)
    maximo = _entero(e, "REPLICAS_MAX", 4)

    if intervalo < 5:
        raise ConfiguracionInvalida(f"INTERVALO_SEGUNDOS={intervalo} debe ser al menos 5")
    if not 0 < bajada < subida <= 100:
        raise ConfiguracionInvalida(
            f"se necesita 0 < UMBRAL_BAJADA ({bajada:g}) < UMBRAL_SUBIDA ({subida:g}) <= 100"
        )
    ventanas = (("VENTANA_SUBIDA_SEGUNDOS", v_subida), ("VENTANA_BAJADA_SEGUNDOS", v_bajada))
    for nombre, ventana in ventanas:
        if ventana < intervalo or ventana % intervalo:
            raise ConfiguracionInvalida(
                f"{nombre}={ventana} debe ser un múltiplo de INTERVALO_SEGUNDOS ({intervalo})"
            )
    if not 1 <= minimo <= maximo:
        raise ConfiguracionInvalida(
            f"se necesita 1 <= REPLICAS_MIN ({minimo}) <= REPLICAS_MAX ({maximo})"
        )

    return Configuracion(
        activo=_booleano(e, "AUTOESCALADO_ACTIVO", True),
        politica=Politica(
            umbral_subida=subida,
            umbral_bajada=bajada,
            intervalo_segundos=intervalo,
            ventana_subida_segundos=v_subida,
            ventana_bajada_segundos=v_bajada,
            replicas_min=minimo,
            replicas_max=maximo,
        ),
        proyecto_dir=e.get("PROYECTO_DIR", "/opt/sga/tecnologia"),
        proyecto_nombre=e.get("PROYECTO_NOMBRE", "sga"),
        compose_archivo=e.get("COMPOSE_ARCHIVO", "docker-compose.despliegue.yml"),
        servicio=e.get("SERVICIO", "api"),
        registro=e.get("REGISTRO", "/var/log/autoescalador/decisiones.jsonl"),
    )
