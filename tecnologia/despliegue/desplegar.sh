#!/usr/bin/env bash
# Despliega un commit en el servidor de producción (incremento 004; contracts/despliegue-cd.md).
# Lo ejecuta el workflow CD por SSH como "deploy" y también se puede usar a mano:
#
#   bash /opt/sga/tecnologia/despliegue/desplegar.sh <sha-o-referencia>
#
# 1) mueve el repositorio al commit pedido, 2) reconstruye y levanta Docker Compose, 3) espera a que
# /health responda y, si no responde en 120 s, vuelve al commit anterior y sale con 1.
# No imprime secretos. DESPLIEGUE_URL_SALUD solo se cambia para probar la vuelta atrás (T026).
set -euo pipefail

OBJETIVO="${1:?Uso: desplegar.sh <sha-o-referencia>}"
RAIZ="${DESPLIEGUE_DIR:-/opt/sga}"
TEC="$RAIZ/tecnologia"
URL_SALUD="${DESPLIEGUE_URL_SALUD:-https://localhost/health}"
ESPERA="${DESPLIEGUE_ESPERA:-120}"
COMPOSE=(docker compose -f docker-compose.despliegue.yml)

# Autoescalador (006, DV-12): el despliegue deja la API en el mínimo de réplicas y el autoescalador
# ajusta desde ahí según el CPU (U1 de tasks.md: tras un despliegue se vuelve al mínimo; si la
# carga sigue alta, el autoescalador sube otra vez en 1 min). El autoescalador corre con el usuario
# de despliegue (lee el .env, permisos 600) y el proxy del socket con el grupo dueño del socket.
REPLICAS_MIN="${REPLICAS_MIN:-2}"
UID_DESPLIEGUE="$(id -u)"
GID_DESPLIEGUE="$(id -g)"
DOCKER_GID="$(stat -c %g /var/run/docker.sock)"
export UID_DESPLIEGUE GID_DESPLIEGUE DOCKER_GID

registrar() { echo "[desplegar $(date -u +%H:%M:%S)] $*"; }

for archivo in "$TEC/.env" "$TEC/certs/sga.crt" "$TEC/certs/sga.key"; do
    [ -s "$archivo" ] || { echo "::error::Falta $archivo en el servidor." >&2; exit 1; }
done

cd "$RAIZ"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "::error::El repositorio del servidor tiene cambios locales; no se despliega." >&2
    exit 1
fi

ANTERIOR="$(git rev-parse HEAD)"
git fetch --prune --quiet origin '+refs/heads/*:refs/remotes/origin/*'
if git rev-parse --verify --quiet "origin/$OBJETIVO^{commit}" >/dev/null; then
    OBJETIVO="origin/$OBJETIVO"
fi
NUEVO="$(git rev-parse --verify "$OBJETIVO^{commit}")"
registrar "commit actual ${ANTERIOR:0:12} -> nuevo ${NUEVO:0:12}"

levantar() {
    git checkout --quiet --detach "$1" || return 1
    (cd "$TEC" && "${COMPOSE[@]}" up -d --build --remove-orphans --scale "api=$REPLICAS_MIN")         || return 1
}

responde() {
    local fin=$((SECONDS + ESPERA))
    while [ "$SECONDS" -lt "$fin" ]; do
        if curl -kfsS -o /dev/null --max-time 5 "$1"; then
            return 0
        fi
        sleep 3
    done
    return 1
}

if levantar "$NUEVO" && responde "$URL_SALUD"; then
    registrar "OK: $URL_SALUD responde con ${NUEVO:0:12}"
    docker image prune -f >/dev/null
    exit 0
fi

registrar "ERROR: la versión nueva no se construyó o $URL_SALUD no respondió en ${ESPERA} s; se vuelve a ${ANTERIOR:0:12}"
if levantar "$ANTERIOR" && responde https://localhost/health; then
    registrar "Vuelta atrás completada: la versión anterior responde"
else
    registrar "La versión anterior tampoco responde: revisar el servidor"
fi
exit 1
