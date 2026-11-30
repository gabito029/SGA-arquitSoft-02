#!/bin/sh
# Certificado HTTPS del SGA (cierre de DT-02; research §8).
# Si no hay un certificado montado en /etc/nginx/certs, genera uno autofirmado (365 días) con el
# nombre SGA_DOMINIO (o localhost). La clave privada se queda en el contenedor o en el volumen
# montado del servidor; nunca se versiona.
set -eu

DIR=/etc/nginx/certs
CRT="$DIR/sga.crt"
KEY="$DIR/sga.key"
DOMINIO="${SGA_DOMINIO:-localhost}"

if [ -s "$CRT" ] && [ -s "$KEY" ]; then
    echo "40-certificado-sga: se usa el certificado de $CRT"
    exit 0
fi

mkdir -p "$DIR"
echo "40-certificado-sga: no hay certificado; se genera uno autofirmado para $DOMINIO"
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
    -keyout "$KEY" -out "$CRT" \
    -subj "/CN=$DOMINIO/O=SGA (proyecto académico)" \
    -addext "subjectAltName=DNS:$DOMINIO,DNS:localhost,IP:127.0.0.1" >/dev/null 2>&1
chmod 600 "$KEY"
