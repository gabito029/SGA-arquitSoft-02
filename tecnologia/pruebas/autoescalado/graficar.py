"""Gráfico de la prueba del autoescalador: réplicas, CPU y carga de k6 en el tiempo (paneles apilados,
eje x compartido; nunca doble eje y).

Uso: python graficar.py <muestras.csv> <k6-serie.csv[.gz]> <inicio ISO> <salida.png> <serie.csv>
Los tramos salen de VUS_SUBIDA, SUBIDA_SEG, VUS_BAJADA y BAJADA_SEG (los de eq09_autoescalado.js);
TITULO cambia el título.
"""

import csv
import gzip
import os
import sys
from collections import defaultdict
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

muestras_csv, k6_csv, inicio, salida_png, salida_serie = sys.argv[1:6]
t0 = datetime.fromisoformat(inicio.replace("Z", "+00:00")).timestamp()

TINTA, TINTA2, GRILLA, SERIE = "#191919", "#666666", "#e6e6e6", "#257de0"
VUS_SUBIDA = int(os.environ.get("VUS_SUBIDA", 60))
VUS_BAJADA = int(os.environ.get("VUS_BAJADA", 2))
FIN_SUBIDA = 2 + int(os.environ.get("SUBIDA_SEG", 240)) / 60
FIN = FIN_SUBIDA + int(os.environ.get("BAJADA_SEG", 960)) / 60
TITULO = os.environ.get("TITULO", "Prueba del autoescalador en producción (carga solo de lectura)")

# Muestras del servidor: réplicas y CPU promedio de las réplicas de la API.
filas = []
with open(muestras_csv, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        s = datetime.fromisoformat(r["fecha_utc"].replace("Z", "+00:00")).timestamp() - t0
        cpus = [float(x.split("=")[1]) for x in r["cpu_por_replica"].split(";") if "=" in x]
        filas.append((s / 60, int(r["replicas"]), sum(cpus) / len(cpus) if cpus else 0.0))

# k6: VU y peticiones por segundo en ventanas de 10 s.
vus, peticiones = {}, defaultdict(int)
abrir = gzip.open if k6_csv.endswith(".gz") else open
with abrir(k6_csv, "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        s = int(r["timestamp"]) - t0
        v = int(s // 10)
        if r["metric_name"] == "vus":
            vus[v] = float(r["metric_value"])
        elif r["metric_name"] == "http_reqs":
            peticiones[v] += 1
ventanas = sorted(set(vus) | set(peticiones))

with open(salida_serie, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["minuto", "replicas", "cpu_promedio_api_pct"])
    for m, n, c in filas:
        w.writerow([round(m, 2), n, round(c, 1)])

plt.rcParams.update({"font.size": 10, "text.color": TINTA, "axes.labelcolor": TINTA2,
                     "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.edgecolor": GRILLA})
fig, ejes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1, 1]})
for ax in ejes:
    ax.grid(axis="y", color=GRILLA, linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    for x0 in (2, FIN_SUBIDA):
        ax.axvline(x0, color=GRILLA, linewidth=1)
ejes[0].set_title(TITULO, loc="left",
                  fontsize=12, color=TINTA, pad=10)
for x, nombre in [
    (1.05, "calenta-\nmiento\n10 VU"),
    ((2 + FIN_SUBIDA) / 2, f"subida\n{VUS_SUBIDA} VU"),
    ((FIN_SUBIDA + FIN) / 2, f"bajada\n{VUS_BAJADA} VU"),
]:
    ejes[0].text(x, 4.5, nombre, ha="center", va="top", color=TINTA2, fontsize=9)

m = [x[0] for x in filas]
ejes[0].step(m, [x[1] for x in filas], where="post", color=SERIE, linewidth=2)
ejes[0].set_ylim(0, 4.9)
ejes[0].set_yticks([0, 1, 2, 3, 4])
ejes[0].set_ylabel("Réplicas de la API")

ejes[1].plot(m, [x[2] for x in filas], color=SERIE, linewidth=2)
for y, txt in [(70, "umbral de subida 70 %"), (30, "umbral de bajada 30 %")]:
    ejes[1].axhline(y, color=TINTA2, linewidth=1, linestyle=(0, (4, 3)))
    ejes[1].text(FIN - 0.1, y + 2, txt, va="bottom", ha="right", color=TINTA2, fontsize=9)
ejes[1].set_ylim(0, max(100, max((x[2] for x in filas), default=0) + 5))
ejes[1].set_ylabel("CPU promedio API (%)")

ejes[2].plot([v / 6 for v in ventanas], [peticiones[v] / 10 for v in ventanas], color=SERIE, linewidth=2)
ejes[2].set_ylim(bottom=0)
ejes[2].set_ylabel("Peticiones/s (k6)")
ejes[2].set_xlabel("Minutos desde el inicio de la carga")
ejes[2].set_xlim(0, FIN + 0.5)

fig.tight_layout()
fig.savefig(salida_png, dpi=150, facecolor="#ffffff")
print("ok", len(filas), "muestras,", len(ventanas), "ventanas de k6")
