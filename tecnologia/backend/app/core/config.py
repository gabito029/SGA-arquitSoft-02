"""Configuración de la API, leída de variables de entorno (constitución, principio X).

Los secretos nunca se versionan: llegan por el entorno o por el archivo ``.env`` (ignorado por Git).
"""

from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(
        # El .env vive en tecnologia/; se busca también en la carpeta actual.
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(description="URL de SQLAlchemy de la base de datos principal")
    database_url_test: str | None = None

    jwt_secreto: str = Field(min_length=16)
    jwt_minutos: int = Field(default=60, gt=0)

    firma_clave_privada: str = ""
    firma_clave_id: str = ""

    # Reglas de aprobación (ADR-008): desde este monto interviene el COLOGE (RN03)…
    umbral_monto_alto: Decimal = Field(default=Decimal("50000"), ge=0)
    # …y hasta este, la intendencia se aprueba automáticamente en el almacén (RN04).
    umbral_aprobacion_automatica: Decimal = Field(default=Decimal("500"), ge=0)
    catalogo_cache_activa: bool = True
    # Caché del catálogo (DV-11, incremento 003): "memoria" por instancia o "redis" compartida.
    cache_backend: Literal["memoria", "redis"] = "memoria"
    redis_url: str | None = None
    # Caché de los contadores del resumen (006, US6; DV-11 v1.8.0): solo con CACHE_BACKEND=redis.
    resumen_cache_activa: bool = True
    resumen_cache_segundos: int = Field(default=30, ge=30, le=60)

    # Pool de conexiones por instancia (estrategia-crecimiento-bd.md):
    # instancias × (db_pool_size + db_max_overflow) ≤ max_connections − 10 reservadas.
    db_pool_size: int = Field(default=10, gt=0)
    db_max_overflow: int = Field(default=10, ge=0)

    contrasena_demo: str | None = None

    # Almacenamiento de los PDF firmados (ADR-010). En Docker es el volumen "documentos".
    documentos_dir: str = "/datos/documentos"
    # Tamaño máximo de un PDF subido para verificarlo (FR-016).
    pdf_tamano_maximo: int = Field(default=5 * 1024 * 1024, gt=0)

    # Detector de pedidos inusuales (007, ADR-014; data-model.md §5). Apagado: sin avisos.
    detector_activo: bool = True
    # Carpeta del modelo entrenado. En Docker es el volumen "modelos_ia".
    modelos_dir: str = "/datos/modelos"
    detector_factor_minimo: float = Field(default=3.0, gt=1)
    detector_minimo_pedidos_unidad: int = Field(default=5, gt=0)
    detector_minimo_lineas: int = Field(default=200, gt=0)


@lru_cache
def obtener_configuracion() -> Configuracion:
    """Devuelve la configuración (una sola instancia por proceso)."""
    return Configuracion()  # type: ignore[call-arg]
