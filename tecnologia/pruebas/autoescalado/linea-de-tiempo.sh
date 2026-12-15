#!/usr/bin/env bash
# Línea de tiempo del autoescalado (006, US4; research R17; SC-009).
#
# Corre k6/eq09_autoescalado.js (modo tramos), anota el inicio y el fin, y cruza el resultado con
# el log de decisiones del autoescalador (JSON Lines). Escribe en la carpeta de salida:
#   - k6.json               resumen de k6 (--summary-export), con el p95 de cada tramo
#   - decisiones.jsonl      las decisiones del autoescalador durante la corrida
#   - linea-de-tiempo.csv   segundo desde el inicio, tramo, acción, réplicas antes/después, CPU
#   - resumen.json          p95 por tramo, réplicas máximas y cuánto tardó en subir y en bajar
#
# Uso (solo en local; contra producción, únicamente con confirmación de la autora):
#   CONTRASENA=... ./linea-de-tiempo.sh [salida]
# Variables: CARGA (lectura por defecto: bandeja, detalle y panel, sin registrar nada; mixta usa la
# mezcla de EQ-04 con registros), BASE_URL (http://localhost:8080), COMPOSE ("docker compose -f
# docker-compose.despliegue.yml"), DECISIONES (archivo ya extraído; si no, se leen los logs del
# servicio autoescalador), SOLO_PROCESAR=1 con INICIO y FIN (ISO 8601) para no volver a correr k6,
# y VUS_SUBIDA, SUBIDA_SEG, VUS_BAJADA y BAJADA_SEG para cambiar los tramos (ver eq09_autoescalado.js).
# k6 expone su API REST en K6_DIRECCION (localhost:6565): corte_seguridad.py la usa para detenerlo.
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$AQUI/../../.." && pwd)"
SALIDA="${1:-$RAIZ/evidencias/EQ-09/autoescalado}"
COMPOSE="${COMPOSE:-docker compose -f $RAIZ/tecnologia/docker-compose.despliegue.yml}"
mkdir -p "$SALIDA"

if [[ "${SOLO_PROCESAR:-0}" != "1" ]]; then
  : "${CONTRASENA:?Defina CONTRASENA (la de CONTRASENA_DEMO del .env)}"
  INICIO="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  # k6 devuelve 99 si algún umbral falla: igual se procesa la evidencia.
  k6 run -e CONTRASENA="$CONTRASENA" -e BASE_URL="${BASE_URL:-http://localhost:8080}" \
    -e MODO=tramos -e CARGA="${CARGA:-lectura}" -e VUS_SUBIDA="${VUS_SUBIDA:-60}" \
    -e SUBIDA_SEG="${SUBIDA_SEG:-240}" -e VUS_BAJADA="${VUS_BAJADA:-2}" \
    -e BAJADA_SEG="${BAJADA_SEG:-960}" --address "${K6_DIRECCION:-localhost:6565}" --summary-export "$SALIDA/k6.json" \
    "$RAIZ/tecnologia/pruebas/k6/eq09_autoescalado.js" || echo "k6 terminó con código $?"
  FIN="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
else
  : "${INICIO:?Con SOLO_PROCESAR=1 defina INICIO}" "${FIN:?y FIN}"
fi

if [[ -n "${DECISIONES:-}" ]]; then
  cp "$DECISIONES" "$SALIDA/decisiones-completo.jsonl"
else
  # El autoescalador escribe cada decisión también en su salida estándar.
  $COMPOSE logs --no-log-prefix --no-color autoescalador | grep '^{' >"$SALIDA/decisiones-completo.jsonl" || true
fi

SUBIDA_SEG="${SUBIDA_SEG:-240}" BAJADA_SEG="${BAJADA_SEG:-960}" \
python3 - "$SALIDA" "$INICIO" "$FIN" <<'PY'
import csv, json, os, sys
from datetime import datetime
from pathlib import Path

salida, inicio, fin = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
t0 = datetime.fromisoformat(inicio.replace("Z", "+00:00"))
t1 = datetime.fromisoformat(fin.replace("Z", "+00:00"))
FIN_SUBIDA = 120 + int(os.environ["SUBIDA_SEG"])
TRAMOS = [("calentamiento", 120), ("subida", FIN_SUBIDA),
          ("bajada", FIN_SUBIDA + int(os.environ["BAJADA_SEG"]))]

def tramo(segundos):
    return next((n for n, f in TRAMOS if segundos < f), "despues")

decisiones = []
for linea in (salida / "decisiones-completo.jsonl").read_text(encoding="utf-8").splitlines():
    try:
        d = json.loads(linea)
        fecha = datetime.fromisoformat(d["fecha"])
    except (ValueError, KeyError):
        continue
    if fecha.tzinfo is None:
        fecha = fecha.astimezone()
    if t0 <= fecha <= t1:
        d["segundo"] = round((fecha - t0).total_seconds())
        decisiones.append(d)
(salida / "decisiones.jsonl").write_text(
    "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in decisiones), encoding="utf-8"
)
(salida / "decisiones-completo.jsonl").unlink()

with open(salida / "linea-de-tiempo.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["segundo", "tramo", "accion", "replicas_antes", "replicas_despues", "cpu_promedio", "motivo"])
    for d in decisiones:
        w.writerow([d["segundo"], tramo(d["segundo"]), d["accion"], d["replicas_antes"],
                    d["replicas_despues"], d["cpu_promedio"], d["motivo"]])

p95 = {}
k6 = salida / "k6.json"
if k6.exists():
    metricas = json.loads(k6.read_text(encoding="utf-8")).get("metrics", {})
    for nombre, _ in TRAMOS:
        m = metricas.get(f"http_req_duration{{tramo:{nombre}}}")
        if m:
            p95[nombre] = round(m.get("p(95)", 0), 1)
    fallidas = metricas.get("http_req_failed", {}).get("value")
else:
    fallidas = None

cambios = [d for d in decisiones if d["replicas_despues"] != d["replicas_antes"]]
subidas = [d for d in cambios if d["replicas_despues"] > d["replicas_antes"]]
bajadas = [d for d in cambios if d["replicas_despues"] < d["replicas_antes"] and d["segundo"] >= FIN_SUBIDA]
resumen = {
    "inicio": inicio,
    "fin": fin,
    "p95_ms_por_tramo": p95,
    "tasa_errores": fallidas,
    "replicas_maximas": max([d["replicas_despues"] for d in decisiones], default=None),
    "primera_subida_s_desde_inicio_de_la_subida": (subidas[0]["segundo"] - 120) if subidas else None,
    "primera_bajada_s_desde_inicio_de_la_bajada": (bajadas[0]["segundo"] - FIN_SUBIDA) if bajadas else None,
    # SC-008: llegar al máximo (4) en <= 5 min desde la subida y volver al mínimo (2) en <= 15 min
    # desde el fin de la carga alta.
    "llega_a_4_s_desde_inicio_de_la_subida": next(
        (d["segundo"] - 120 for d in subidas if d["replicas_despues"] >= 4), None),
    "vuelve_a_2_s_desde_inicio_de_la_bajada": next(
        (d["segundo"] - FIN_SUBIDA for d in bajadas if d["replicas_despues"] <= 2), None),
    "cambios": [
        {"segundo": d["segundo"], "de": d["replicas_antes"], "a": d["replicas_despues"]} for d in cambios
    ],
}
(salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(resumen, ensure_ascii=False, indent=2))
PY
