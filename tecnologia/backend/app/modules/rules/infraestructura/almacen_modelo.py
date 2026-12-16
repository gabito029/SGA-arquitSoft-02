"""Almacén del modelo del detector en el volumen ``modelos_ia`` (007; research R5 y R6).

- Guarda con joblib en un ``.tmp`` y lo renombra con ``os.replace``: una réplica nunca lee un
  archivo a medio escribir.
- Carga perezosa con caché por proceso: vuelve a leer el archivo solo si cambió su ``mtime``, así
  todas las réplicas toman el modelo nuevo tras reentrenar sin reiniciarse.
- Valida ``formato`` y la versión de scikit-learn. Ante cualquier problema devuelve ``None`` con
  una advertencia en el log: sin modelo no hay aviso (FR-007).

El archivo solo lo escribe el comando ``entrenar`` dentro del contenedor; joblib usa pickle, por
eso nunca se carga un modelo que venga de fuera del volumen.
"""

import logging
import os
import threading
from pathlib import Path

import joblib
import sklearn

from app.modules.rules.aplicacion.entrenar_modelo import FORMATO

registro = logging.getLogger(__name__)

NOMBRE_ARCHIVO = "detector.joblib"

_cache: dict[Path, tuple[float, dict]] = {}
_candado = threading.Lock()


class AlmacenModelo:
    def __init__(self, carpeta: str | Path) -> None:
        self.ruta = Path(carpeta) / NOMBRE_ARCHIVO

    def guardar(self, artefacto: dict) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.ruta.with_suffix(".tmp")
        joblib.dump(artefacto, temporal)
        os.replace(temporal, self.ruta)

    def cargar(self) -> dict | None:
        try:
            mtime = self.ruta.stat().st_mtime
        except FileNotFoundError:
            return None
        except OSError as error:
            registro.warning("No se pudo leer el modelo del detector: %s", error)
            return None
        with _candado:
            en_cache = _cache.get(self.ruta)
            if en_cache and en_cache[0] == mtime:
                return en_cache[1]
            try:
                artefacto = joblib.load(self.ruta)
            except Exception as error:  # noqa: BLE001 — cualquier archivo dañado es "sin modelo"
                registro.warning("Modelo del detector ilegible (%s): %s", self.ruta, error)
                _cache.pop(self.ruta, None)
                return None
            if not isinstance(artefacto, dict) or artefacto.get("formato") != FORMATO:
                registro.warning("Modelo del detector con formato desconocido: se ignora.")
                _cache.pop(self.ruta, None)
                return None
            if artefacto.get("sklearn") != sklearn.__version__:
                registro.warning(
                    "Modelo entrenado con scikit-learn %s y se ejecuta %s: reentrene el modelo.",
                    artefacto.get("sklearn"),
                    sklearn.__version__,
                )
                _cache.pop(self.ruta, None)
                return None
            _cache[self.ruta] = (mtime, artefacto)
            return artefacto

    def existe_valido(self) -> bool:
        return self.cargar() is not None
