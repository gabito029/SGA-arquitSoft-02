"""Registro de decisiones en JSON Lines: archivo y salida estándar (research R12; data-model §6)."""

import json
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TextIO

from autoescalador.politica import Accion


@dataclass(frozen=True)
class Decision:
    fecha: datetime
    accion: Accion
    cpu_promedio: float | None
    cpu_por_replica: dict[str, float]
    replicas_antes: int
    replicas_despues: int
    motivo: str

    def a_json(self) -> str:
        return json.dumps(
            {
                "fecha": self.fecha.isoformat(timespec="seconds"),
                "accion": str(self.accion),
                "cpu_promedio": None if self.cpu_promedio is None else round(self.cpu_promedio, 1),
                "cpu_por_replica": {
                    k: round(v, 1) for k, v in sorted(self.cpu_por_replica.items())
                },
                "replicas_antes": self.replicas_antes,
                "replicas_despues": self.replicas_despues,
                "motivo": self.motivo,
            },
            ensure_ascii=False,
        )


class Registro:
    def __init__(self, archivo: str | None, salida: TextIO = sys.stdout) -> None:
        self._archivo = Path(archivo) if archivo else None
        self._salida = salida
        if self._archivo is not None:
            self._archivo.parent.mkdir(parents=True, exist_ok=True)

    def escribir(self, decision: Decision) -> None:
        linea = decision.a_json()
        print(linea, file=self._salida, flush=True)
        if self._archivo is not None:
            try:
                with self._archivo.open("a", encoding="utf-8") as f:
                    f.write(linea + "\n")
            except OSError as error:  # el registro nunca detiene el autoescalador
                print(f"no se pudo escribir {self._archivo}: {error}", file=sys.stderr, flush=True)
