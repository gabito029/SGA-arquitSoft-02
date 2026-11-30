#!/usr/bin/env bash
# Prepara el servidor de producción del SGA (incremento 004; research §10, contracts/infraestructura.md).
# Ubuntu 24.04. Idempotente: se puede ejecutar varias veces. Uso (como ubuntu, con sudo):
#
#   sudo bash preparar-servidor.sh [URL_DEL_REPOSITORIO] [RAMA]
#
# Instala Docker Engine y el plugin Compose, endurece sshd (solo claves, sin root), instala fail2ban,
# activa las actualizaciones de seguridad automáticas, crea el usuario "deploy" del CD y clona el
# repositorio en /opt/sga. No crea secretos (eso lo hace generar-env-produccion.sh).
set -euo pipefail

REPO="${1:-https://github.com/gabito029/SGA-arquitSoft-02.git}"
RAMA="${2:-main}"
DESTINO=/opt/sga
USUARIO_CD=deploy

if [ "$(id -u)" -ne 0 ]; then
    echo "Ejecutar con sudo." >&2
    exit 1
fi
export DEBIAN_FRONTEND=noninteractive

echo "== Paquetes base"
apt-get update -q
apt-get install -y -q ca-certificates curl git openssl python3-cryptography \
    fail2ban unattended-upgrades

echo "== Docker Engine y plugin Compose (repositorio oficial de Docker)"
if ! command -v docker >/dev/null 2>&1; then
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc
    # shellcheck disable=SC1091
    . /etc/os-release
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
        > /etc/apt/sources.list.d/docker.list
    apt-get update -q
    apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
systemctl enable --now docker

echo "== sshd: solo claves y sin root"
cat > /etc/ssh/sshd_config.d/00-sga.conf <<'EOF'
# SGA (incremento 004): acceso solo con clave SSH.
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
EOF
sshd -t
systemctl reload ssh

echo "== fail2ban (cárcel sshd)"
cat > /etc/fail2ban/jail.d/sga.local <<'EOF'
[sshd]
enabled = true
backend = systemd
maxretry = 5
findtime = 10m
bantime = 1h
EOF
systemctl enable fail2ban
systemctl restart fail2ban

echo "== Actualizaciones de seguridad automáticas"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF
systemctl enable --now unattended-upgrades

echo "== Usuario $USUARIO_CD del CD"
if ! id "$USUARIO_CD" >/dev/null 2>&1; then
    adduser --disabled-password --gecos "Despliegue continuo SGA" "$USUARIO_CD"
fi
usermod -aG docker "$USUARIO_CD"
install -d -m 700 -o "$USUARIO_CD" -g "$USUARIO_CD" "/home/$USUARIO_CD/.ssh"
touch "/home/$USUARIO_CD/.ssh/authorized_keys"
chown "$USUARIO_CD:$USUARIO_CD" "/home/$USUARIO_CD/.ssh/authorized_keys"
chmod 600 "/home/$USUARIO_CD/.ssh/authorized_keys"

echo "== Repositorio en $DESTINO ($RAMA)"
if [ ! -d "$DESTINO/.git" ]; then
    install -d -o "$USUARIO_CD" -g "$USUARIO_CD" "$DESTINO"
    sudo -u "$USUARIO_CD" git clone --branch "$RAMA" "$REPO" "$DESTINO"
fi
chown -R "$USUARIO_CD:$USUARIO_CD" "$DESTINO"

echo "== Listo"
docker --version
docker compose version
sshd -T | grep -Ei '^(passwordauthentication|permitrootlogin|kbdinteractiveauthentication) '
fail2ban-client status sshd | head -n 3
systemctl is-active unattended-upgrades
