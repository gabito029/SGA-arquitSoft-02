#!/usr/bin/env bash
# EQ-06 en producción (incremento 004; research §8): fuerza la caída de una instancia de la API con
# "docker kill" y mide cuánto tarda en volver a responder /health (criterio de docs/: < 1 minuto).
# Se repite 3 veces. Mientras tanto mide también /health a través de Nginx (la otra instancia sigue
# atendiendo, ADR-012). Uptime Kuma registra en paralelo la caída y la recuperación (cada 20 s).
#
# Cómo se provoca la caída (EQ06_MODO):
# - proceso (por defecto): SIGKILL al proceso principal del contenedor desde el host (requiere sudo).
#   Es una caída inesperada: Docker la ve como un fallo y aplica "restart: always" (ADR-013).
# - docker-kill: "docker kill", literal a docs/. Desde Docker 20.10, docker kill marca el contenedor
#   como detenido a mano y la política de reinicio NO se aplica (comprobado en producción con Docker
#   29.10.1: 0 reinicios en 121 s; evidencias/EQ-06/produccion/README.md).
#
# Uso en el servidor (con sudo):
#   sudo bash eq06_recuperacion.sh [carpeta_resultados] [contenedor] [repeticiones] [pausa_entre_pruebas_s]
set -euo pipefail
MODO="${EQ06_MODO:-proceso}"

SALIDA="${1:-$HOME/eq06-$(date -u +%Y%m%dT%H%M%SZ)}"
CONTENEDOR="${2:-sga-api-1}"
REPETICIONES="${3:-3}"
PAUSA="${4:-90}"
LIMITE=120  # segundos máximos de espera por repetición

mkdir -p "$SALIDA"
CSV="$SALIDA/eq06.csv"
echo "modo=$MODO" > "$SALIDA/modo.txt"
echo "repeticion,inicio_utc,segundos_hasta_responder,reinicios_docker,fallos_via_nginx,cumple_menos_60s" > "$CSV"

# /health de la instancia, consultado desde el contenedor de Nginx (misma red de Compose).
instancia_responde() {
    docker exec sga-web-1 wget -q -T 2 -O /dev/null "http://$CONTENEDOR:8000/health" 2>/dev/null
}
nginx_responde() {
    curl -ksf -o /dev/null --max-time 2 https://localhost/health
}

instancia_responde || { echo "La instancia $CONTENEDOR no responde antes de empezar." >&2; exit 1; }

for n in $(seq 1 "$REPETICIONES"); do
    reinicios_antes="$(docker inspect -f '{{.RestartCount}}' "$CONTENEDOR")"
    inicio_utc="$(date -u +%H:%M:%S)"
    t0="$(date +%s%3N)"
    if [ "$MODO" = docker-kill ]; then
        docker kill "$CONTENEDOR" >/dev/null
    else
        kill -9 "$(docker inspect -f '{{.State.Pid}}' "$CONTENEDOR")"
    fi
    fallos_nginx=0
    # Primero espera a que la caída sea efectiva y luego a la recuperación.
    sleep 1
    while :; do
        nginx_responde || fallos_nginx=$((fallos_nginx + 1))
        if instancia_responde; then
            break
        fi
        if [ $(( $(date +%s%3N) - t0 )) -gt $((LIMITE * 1000)) ]; then
            break
        fi
        sleep 1
    done
    ms=$(( $(date +%s%3N) - t0 ))
    segundos="$((ms / 1000)).$(( (ms % 1000) / 100 ))"
    reinicios="$(( $(docker inspect -f '{{.RestartCount}}' "$CONTENEDOR") - reinicios_antes ))"
    if [ "$ms" -lt 60000 ]; then cumple=si; else cumple=no; fi
    echo "$n,$inicio_utc,$segundos,$reinicios,$fallos_nginx,$cumple" | tee -a "$CSV"
    if [ "$n" -lt "$REPETICIONES" ]; then sleep "$PAUSA"; fi
done

{
    echo "# EQ-06: recuperación de $CONTENEDOR (caída provocada con: $MODO)"
    echo
    echo "| Repetición | Inicio (UTC) | Segundos hasta responder | Reinicios de Docker | Fallos vía Nginx | < 60 s |"
    echo "|---|---|---|---|---|---|"
    tail -n +2 "$CSV" | awk -F, '{printf "| %s | %s | %s | %s | %s | %s |\n", $1, $2, $3, $4, $5, $6}'
} > "$SALIDA/eq06.md"
cat "$SALIDA/eq06.md"
