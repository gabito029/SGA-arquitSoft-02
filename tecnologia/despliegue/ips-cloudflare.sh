#!/usr/bin/env bash
# Imprime los rangos de IP vigentes de Cloudflare (incremento 004; research §4), para compararlos con
# las reglas 80/443 del grupo de seguridad "sga-produccion". Si cambian, se actualizan las reglas.
set -euo pipefail
echo "# IPv4"
curl -fsS https://www.cloudflare.com/ips-v4; echo
echo "# IPv6"
curl -fsS https://www.cloudflare.com/ips-v6; echo
