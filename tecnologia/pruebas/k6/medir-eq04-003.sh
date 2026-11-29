#!/usr/bin/env bash
# EQ-04 y EQ-09 del incremento 003 (research §10): k6 con la caché del catálogo en Redis, en memoria
# y desactivada, y EQ-09 con 2 instancias y Redis. Antes de cada corrida la base se reinicia
# (docker compose down -v) para que todas empiecen con los mismos datos. Se registran:
#   - el resumen de k6 (p95, throughput, errores),
#   - pg_stat_database de la base "sga" antes y después (filas leídas, transacciones, bloques),
#   - INFO stats de Redis (aciertos y fallos de la caché).
# Uso, desde tecnologia/:   bash pruebas/k6/medir-eq04-003.sh
# La contraseña de demo se lee del .env (nunca se escribe aquí). Deja la base con datos de k6.
set -u
cd "$(dirname "$0")/../.."
EVID=../evidencias
CONTRASENA="$(grep '^CONTRASENA_DEMO=' .env | cut -d= -f2- | tr -d '\r')"
PGUSER_="$(grep '^POSTGRES_USER=' .env | cut -d= -f2- | tr -d '\r')"; PGUSER_="${PGUSER_:-sga}"
PGDB_="$(grep '^POSTGRES_DB=' .env | cut -d= -f2- | tr -d '\r')"; PGDB_="${PGDB_:-sga}"
TMP="$(mktemp -d)"

estadisticas_pg() {
  docker compose exec -T db psql -U "$PGUSER_" -d "$PGDB_" -At -F, -c \
    "SELECT tup_returned, tup_fetched, xact_commit, blks_read, blks_hit FROM pg_stat_database WHERE datname = current_database()"
}

estadisticas_redis() {
  docker compose exec -T cache redis-cli info stats | tr -d '\r' | grep -E '^keyspace_(hits|misses):' | cut -d: -f2 | paste -sd, -
}

levantar() {  # $1 CACHE_BACKEND, $2 CATALOGO_CACHE_ACTIVA, $3 instancias
  docker compose down -v >/dev/null 2>&1
  CACHE_BACKEND="$1" CATALOGO_CACHE_ACTIVA="$2" docker compose up -d --scale api="$3" >/dev/null 2>&1
  for _ in $(seq 1 60); do curl -fsS http://localhost:8080/health >/dev/null 2>&1 && break; sleep 3; done
  sleep 10
  echo "$(date +%T) levantado: CACHE_BACKEND=$1 CATALOGO_CACHE_ACTIVA=$2 instancias=$3"
}

correr() {  # $1 nombre, $2 script k6, $3 resumen
  docker compose exec -T cache redis-cli config resetstat >/dev/null
  estadisticas_pg > "$TMP/$1.pg.antes"
  echo "$(date +%T) k6 $2 -> $3"
  (cd pruebas && k6 run --quiet -e CONTRASENA="$CONTRASENA" --summary-export "$3" "$2") > "$TMP/$1.k6.log" 2>&1
  echo "$(date +%T) fin k6 (salida $?)"
  estadisticas_pg > "$TMP/$1.pg.despues"
  estadisticas_redis > "$TMP/$1.redis"
}

levantar redis true 1;   correr redis     k6/eq04_rendimiento.js   "../$EVID/EQ-04/k6-resumen-003-redis.json"
levantar memoria true 1; correr memoria   k6/eq04_rendimiento.js   "../$EVID/EQ-04/k6-resumen-003-memoria.json"
levantar redis false 1;  correr sin-cache k6/eq04_rendimiento.js   "../$EVID/EQ-04/k6-resumen-003-sin-cache.json"
levantar redis true 2;   correr eq09-redis k6/eq09_escalabilidad.js "../$EVID/EQ-09/k6-eq09-003-2-instancias-redis.json"

python - "$TMP" "$EVID" <<'PY'
import json, sys, pathlib
tmp, evid = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
resumenes = {
    "redis": evid / "EQ-04/k6-resumen-003-redis.json",
    "memoria": evid / "EQ-04/k6-resumen-003-memoria.json",
    "sin-cache": evid / "EQ-04/k6-resumen-003-sin-cache.json",
    "eq09-redis": evid / "EQ-09/k6-eq09-003-2-instancias-redis.json",
}
campos = ["tup_returned", "tup_fetched", "xact_commit", "blks_read", "blks_hit"]
salida = {"escenario": "EQ-04/EQ-09 incremento 003: caché del catálogo", "corridas": {}}
for nombre, ruta in resumenes.items():
    k6 = json.loads(ruta.read_text(encoding="utf-8"))["metrics"]
    antes = [int(x) for x in (tmp / f"{nombre}.pg.antes").read_text().strip().split(",")]
    despues = [int(x) for x in (tmp / f"{nombre}.pg.despues").read_text().strip().split(",")]
    delta = dict(zip(campos, (d - a for a, d in zip(antes, despues))))
    peticiones = k6["http_reqs"]["count"]
    hits_misses = (tmp / f"{nombre}.redis").read_text().strip().split(",")
    hits, misses = (int(hits_misses[0]), int(hits_misses[1])) if len(hits_misses) == 2 else (0, 0)
    def p95(m):
        return round(k6[m]["p(95)"], 1) if m in k6 else None
    salida["corridas"][nombre] = {
        "peticiones": peticiones,
        "throughput_req_s": round(k6["http_reqs"]["rate"], 2),
        "errores": k6["http_req_failed"]["value"],
        "p95_ms": p95("http_req_duration"),
        "p95_bandeja_ms": p95("http_req_duration{nombre:bandeja}"),
        "p95_detalle_ms": p95("http_req_duration{nombre:detalle}"),
        "p95_registro_ms": p95("http_req_duration{nombre:registro}"),
        "postgres": delta,
        "filas_por_peticion": round((delta["tup_returned"] + delta["tup_fetched"]) / peticiones, 1),
        "filas_obtenidas_por_peticion": round(delta["tup_fetched"] / peticiones, 1),
        "transacciones_por_peticion": round(delta["xact_commit"] / peticiones, 2),
        "redis_aciertos": hits,
        "redis_fallos": misses,
        "redis_tasa_aciertos": round(hits / (hits + misses), 4) if hits + misses else None,
    }
destino = evid / "EQ-04/analisis-bd-cache-003.json"
destino.write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(salida, indent=2, ensure_ascii=False))
PY
echo "$(date +%T) TERMINADO"
