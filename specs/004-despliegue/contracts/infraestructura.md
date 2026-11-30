# Contrato: infraestructura de producción

## AWS (us-east-2, creado con el AWS MCP)

Los identificadores reales (instancia, grupo, IP) se anotan en
`evidencias/DESPLIEGUE/infraestructura.md` al crearlos; no son secretos.

- Par de claves `sga-admin`: privada en `~/.ssh/sga-admin.pem` de la autora.
- Grupo de seguridad `sga-produccion`: 22/tcp desde cualquier origen (solo clave); 80 y 443/tcp
  solo desde https://www.cloudflare.com/ips-v4 y https://www.cloudflare.com/ips-v6.
- Instancia `t3.medium`, AMI Ubuntu 24.04 LTS amd64 (parámetro SSM público de Canonical), 30 GB
  gp3 cifrado, IMDSv2 obligatorio, etiqueta `Name=sga-produccion`.
- IP elástica asociada.
- Presupuesto mensual de 20 USD con avisos por correo a la autora.

## Cloudflare (lo configura la autora)

- Registros `A` `sga` y `@` → IP elástica, con proxy (nube naranja).
- SSL/TLS: **Full (strict)**; "Always Use HTTPS" activado.
- Certificado de origen creado con "Use my private key and CSR" pegando el CSR de
  `generar-csr.sh`; el certificado (PEM) se instala en `/opt/sga/tecnologia/certs/sga.crt`.

## Servidor

- Ubuntu 24.04; Docker Engine + Compose v2 (repositorio oficial de Docker).
- sshd: `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin
  prohibit-password`.
- `unattended-upgrades` activo (solo actualizaciones de seguridad).
- Usuario `deploy` (grupo `docker`, dueño de `/opt/sga`), clave exclusiva del CD.
- Uptime Kuma por túnel: `ssh -i ~/.ssh/sga-admin.pem -L 3001:127.0.0.1:3001 ubuntu@<IP>`.
