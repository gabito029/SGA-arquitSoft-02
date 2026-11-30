#!/usr/bin/env bash
# Genera la clave privada y el CSR del certificado de origen de Cloudflare (incremento 004; research §3).
# La clave privada se queda en el servidor (tecnologia/certs/sga.key, 600) y NUNCA sale de él;
# el CSR (público) se imprime para pegarlo en Cloudflare > SSL/TLS > Origin Server >
# "Use my private key and CSR". Uso en el servidor:
#
#   bash /opt/sga/tecnologia/despliegue/generar-csr.sh
set -euo pipefail

CERTS="${SGA_TECNOLOGIA:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}/certs"
DOMINIO="${SGA_DOMINIO:-sga.bluescreen404.me}"
RAIZ="${SGA_DOMINIO_RAIZ:-bluescreen404.me}"

install -d -m 755 "$CERTS"
umask 077
if [ -e "$CERTS/sga.key" ]; then
    echo "Ya existe $CERTS/sga.key; se reutiliza." >&2
else
    openssl ecparam -name prime256v1 -genkey -noout -out "$CERTS/sga.key"
fi
chmod 600 "$CERTS/sga.key"

umask 022
openssl req -new -key "$CERTS/sga.key" -out "$CERTS/sga.csr" \
    -subj "/CN=$DOMINIO" \
    -addext "subjectAltName=DNS:$DOMINIO,DNS:$RAIZ"
cat "$CERTS/sga.csr"
