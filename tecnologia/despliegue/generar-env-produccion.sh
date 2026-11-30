#!/usr/bin/env bash
# Crea tecnologia/.env de producción con secretos NUEVOS y aleatorios (incremento 004; research §10).
# Uso en el servidor (como deploy o con sudo -u deploy), desde cualquier carpeta:
#
#   bash /opt/sga/tecnologia/despliegue/generar-env-produccion.sh
#
# No imprime ningún secreto y no sobrescribe un .env existente (constitución, principio X).
# CONTRASENA_DEMO se lee después una sola vez para entregarla a la autora.
set -euo pipefail

TEC="${SGA_TECNOLOGIA:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
ENV="$TEC/.env"

if [ -e "$ENV" ]; then
    echo "Ya existe $ENV; no se sobrescribe." >&2
    exit 1
fi

aleatorio() { openssl rand -base64 96 | tr -d '/+=\n' | cut -c1-"$1"; }

umask 077
POSTGRES_PASSWORD="$(aleatorio 40)"
JWT_SECRETO="$(aleatorio 64)"
CONTRASENA_DEMO="$(aleatorio 20)"
FIRMA="$(python3 "$TEC/backend/scripts/generar_clave_firma.py")"

# Parte de .env.example y reemplaza solo las variables con secretos o con valores de producción.
python3 - "$TEC/.env.example" "$ENV" <<PY
import sys
origen, destino = sys.argv[1], sys.argv[2]
valores = {
    "POSTGRES_PASSWORD": "$POSTGRES_PASSWORD",
    "DATABASE_URL": "postgresql+psycopg://sga:$POSTGRES_PASSWORD@db:5432/sga",
    "DATABASE_URL_TEST": "",
    "JWT_SECRETO": "$JWT_SECRETO",
    "CONTRASENA_DEMO": "$CONTRASENA_DEMO",
}
for linea in """$FIRMA""".splitlines():
    clave, _, valor = linea.partition("=")
    valores[clave] = valor
lineas = []
for linea in open(origen, encoding="utf-8").read().splitlines():
    clave = linea.split("=", 1)[0]
    if not linea.startswith("#") and "=" in linea and clave in valores:
        linea = f"{clave}={valores.pop(clave)}"
    lineas.append(linea)
lineas += [f"{k}={v}" for k, v in valores.items()]
open(destino, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
PY

chmod 600 "$ENV"
echo "Creado $ENV (permisos 600). Variables con valor nuevo:"
grep -oE '^(POSTGRES_PASSWORD|DATABASE_URL|JWT_SECRETO|CONTRASENA_DEMO|FIRMA_CLAVE_PRIVADA|FIRMA_CLAVE_ID)=' "$ENV" | tr -d '='
