# Research: Despliegue del SGA en producción (incremento 004)

Cada decisión indica qué se eligió, por qué y qué se descartó. Las decisiones de las aclaraciones
del 2026-11-30 (spec.md) se toman como dadas.

## §1. Servidor único con Docker Compose

- **Decisión**: una instancia EC2 `c7i-flex.large` (2 vCPU, 4 GB; ver §2) con Ubuntu 24.04 LTS y un disco gp3
  de 30 GB, en us-east-2, con una IP elástica. Todo el sistema corre allí con Docker Compose
  (RC08): `db`, `cache`, 2 réplicas de `api`, `web` (Nginx) y `monitoreo` (Uptime Kuma).
- **Por qué**: es el modelo de despliegue de `docs/` (C4 nivel 2, ADR-012, ADR-013) sin servicios
  administrados; 4 GB alcanzan para PostgreSQL, Redis (64 MB), dos procesos de la API, Nginx,
  Uptime Kuma y el build de las imágenes en el propio servidor.
- **Descartado**: ECS/Fargate o RDS (cambian el modelo de despliegue de `docs/` y cuestan más);
  `t3.small` (2 GB: el build del frontend y dos instancias de la API quedan al límite de memoria).

## §2. Costo y tipo de instancia (DA07, FR-016)

- **Hallazgo (2026-11-30)**: el proyecto de AWS está en el plan **FREE** (100 USD de créditos,
  vencen el 2027-05-30) y AWS rechazó `t3.medium` ("not eligible for Free Tier").
- **Decisión de la autora**: **`c7i-flex.large`** (2 vCPU, 4 GB, x86_64, apta para la capa
  gratuita): los mismos recursos que `t3.medium`, pagados con los créditos.

| Recurso (us-east-2, bajo demanda, 730 h) | USD/mes aprox. |
|---|---|
| EC2 c7i-flex.large (0,08479 USD/h, API de precios) | 61,9 |
| EBS gp3 30 GB | 2,4 |
| IPv4 pública (IP elástica asociada) | 3,7 |
| **Total** | **≈ 68** (sale de los créditos) |

- Con la instancia encendida todo el tiempo, los 100 USD de créditos duran unas **6 semanas**.
- **Presupuesto** `sga-mensual`: **40 USD/mes** con avisos por correo al **50 %, 80 % y 100 %**
  del gasto real. Se configuró **sin descontar los créditos**, para que la alerta refleje cuánto se
  consume de ellos (con los créditos incluidos, el gasto neto sería 0 y la alerta nunca sonaría).
  Con este tipo de instancia, el 100 % se alcanza hacia el día 18 de cada mes encendida.
- **Tras la evaluación final, la instancia se detendrá o se eliminará** (decisión de la autora).
  Detenida solo paga el disco y la IP (≈ 6 USD/mes); eliminada, además se libera la IP.
- **Descartado**: `t3.small` (2 GB, riesgo de falta de memoria al compilar), `m7i-flex.large`
  (más cara) y pasar al plan de pago con `t3.medium` (lo puede hacer la autora más adelante; el
  Compose no cambia).
## §3. Cloudflare delante del origen (HTTPS "Full (strict)")

- **Decisión**: registro DNS `sga` (y el dominio raíz) con proxy de Cloudflare hacia la IP
  elástica; modo SSL/TLS **Full (strict)**. Nginx presenta un **certificado de origen de
  Cloudflare** emitido a partir de un CSR generado en el servidor (la clave privada nunca sale de
  él; FR-004). Archivos: `/opt/sga/tecnologia/certs/sga.crt` y `sga.key`, que ya monta el
  Compose de despliegue y que `.gitignore` excluye.
- **Por qué**: cifra de punta a punta (AC01) sin Let's Encrypt (que necesitaría el puerto 80
  abierto a Internet y renovación); el certificado de origen dura hasta 15 años.
- **Descartado**: modo "Flexible" (Cloudflare → origen por HTTP, rompe AC01); certificado
  autofirmado con "Full" sin strict (no valida el origen).
- **Consecuencia**: el certificado de origen no es de confianza para un navegador que entre
  directo a la IP; no importa, porque el grupo de seguridad solo admite a Cloudflare (§4).

## §4. Grupo de seguridad

- **Decisión**: entrada TCP 80 y 443 solo desde los rangos IPv4 e IPv6 publicados en
  `https://www.cloudflare.com/ips/` (consultados al crear el grupo); TCP 22 desde cualquier
  origen, porque los ejecutores de GitHub Actions no tienen IP fija, pero sshd solo acepta claves
  (`PasswordAuthentication no`, `PermitRootLogin no`) y fail2ban bloquea a quien insista. Salida abierta.
- **Mantenimiento**: el script `tecnologia/despliegue/ips-cloudflare.sh` imprime los rangos
  vigentes para compararlos con el grupo; si Cloudflare los cambia, se actualizan las reglas.
- **Descartado**: limitar el 22 a la IP de la autora (rompe el CD); Cloudflare Tunnel (agrega un
  agente y otra dependencia externa).

## §5. Despliegue continuo: git en el servidor + build allí mismo

- **Decisión** (aclaración 1): el workflow `CD` se dispara con `workflow_run` del CI en `main`
  con conclusión `success` (un CI en rojo no despliega; C5) y por `workflow_dispatch`. Entra por
  SSH como el usuario `deploy` y ejecuta `tecnologia/despliegue/desplegar.sh <sha>` desde el
  repositorio del servidor: guarda el commit actual, hace `git fetch` y `git checkout --detach
  <sha>`, `docker compose -f docker-compose.despliegue.yml up -d --build --remove-orphans`, y
  espera `https://localhost/health` hasta 120 s. Si no responde, vuelve al commit anterior,
  reconstruye y termina con error (FR-014).
- **Por qué**: coincide con lo que la autora preparó (repositorio en `/opt/sga`, `.env` en
  `/opt/sga/tecnologia/.env`); no necesita un registro de imágenes ni copiar cientos de MB por SSH;
  el script versionado es el mismo que se usa a mano.
- **Concurrencia**: `concurrency: despliegue` sin cancelar: dos pushes seguidos se despliegan en
  orden.
- **Secretos del CD** (mismos nombres que 003, para no romper el contrato): `SSH_HOST`,
  `SSH_USUARIO`, `SSH_CLAVE_PRIVADA` (obligatorios), `SSH_HUELLA_HOST` (ahora **obligatorio**: con
  el puerto 22 abierto a Internet no se acepta la huella a ciegas), `SSH_PUERTO` y
  `DESPLIEGUE_DIR` (opcionales; por defecto 22 y `/opt/sga`). Sin los obligatorios el
  despliegue se omite con un aviso, como en 003.
- **Descartado**: `docker save | ssh docker load` de 003 (lento con imágenes grandes y obliga a
  sincronizar el Compose aparte); GHCR (otro servicio y otro secreto).

## §6. Usuario `deploy`

- **Decisión**: usuario sin contraseña, con su propia clave SSH (generada para el CD; la privada va
  solo al secreto `SSH_CLAVE_PRIVADA` y se borra del equipo local), miembro del grupo `docker` y
  dueño de `/opt/sga`. El administrador (`ubuntu`, clave `sga-admin`) no se usa en el CD.
- **Riesgo aceptado**: pertenecer al grupo `docker` equivale a privilegios de root en el
  servidor; se mitiga con una clave exclusiva, la huella del host fija y el `.env` con permisos
  `600`.

## §7. Compose de producción

- **Decisión**: `tecnologia/docker-compose.despliegue.yml` pasa a construir desde el código
  (`build:` como el Compose local) en lugar de esperar imágenes cargadas, fija `api` en **2
  réplicas** (`deploy.replicas: 2`, ADR-012), agrega `monitoreo` (Uptime Kuma 1.x) publicado solo
  en `127.0.0.1:3001` (aclaración 2) con su volumen, y fija `SGA_DOMINIO=sga.bluescreen404.me`.
  Se mantienen `restart` y los healthcheck (ADR-013), los volúmenes `datos_db` y `documentos`
  (ADR-010) y la redirección HTTP → HTTPS. Pool: 2 × (10 + 10) = 40 conexiones ≤ 90.
- **Medición de EQ-09 con 1 instancia**: `docker compose ... up -d --no-build --scale api=1`, y
  luego `--scale api=2`.
- **Descartado**: un tercer archivo Compose solo para producción (más archivos sin ganancia).

## §8. Uptime Kuma y EQ-06

- **Decisión**: imagen `louislam/uptime-kuma:1`. Tres monitores HTTP cada **20 s**: `SGA público`
  (`https://sga.bluescreen404.me/health`), `API instancia 1` (`http://sga-api-1:8000/health`) y
  `API instancia 2` (`http://sga-api-2:8000/health`), dentro de la red de Compose. Se configuran
  con `tecnologia/despliegue/configurar_uptime_kuma.py` (paquete `uptime-kuma-api`, por un túnel
  SSH); el usuario administrador y su contraseña se generan al configurarlo y se guardan solo en
  el archivo de credenciales local de la autora.
- **Prueba EQ-06**: `tecnologia/despliegue/eq06_recuperacion.sh` ejecuta `docker kill sga-api-1`
  3 veces y mide, sondeando `/health` de esa instancia cada segundo, el tiempo hasta que vuelve a
  responder (criterio < 60 s); el historial de Uptime Kuma (captura y exportación) es la segunda
  evidencia. Con 2 réplicas el monitor público no debería caer: se reporta como efecto de
  ADR-012.
- **Por qué**: `docs/` pide matar "el contenedor de la API" y registrar caída y recuperación; con
  dos réplicas, solo el monitor por instancia ve la caída.

## §9. k6 contra producción

- **Decisión**: los scripts de 003 sin cambios de lógica, con `BASE_URL=https://sga.bluescreen404.me`
  (ya parametrizado en `comun.js`) y la contraseña de demo por `CONTRASENA`. EQ-04 (20 VU, 5 min),
  EQ-09 (40 VU con 1 y 2 instancias) y estrés progresivo a 2 000 VU, desde la máquina de la
  autora. Resúmenes en `evidencias/EQ-04/produccion/`, `evidencias/EQ-09/produccion/` y
  `evidencias/ESTRES/produccion/`.
- **Riesgo**: el estrés puede activar la protección DDoS de Cloudflare o agotar el equipo
  generador; se reporta como límite del entorno (aclaración 5).

## §10. Preparación del servidor

- **Decisión**: `tecnologia/despliegue/preparar-servidor.sh` (idempotente, con sudo): instala
  Docker Engine y el plugin Compose desde el repositorio oficial de Docker, desactiva
  `PasswordAuthentication` y `KbdInteractiveAuthentication` y `PermitRootLogin`, instala **fail2ban** (cárcel `sshd`), activa `unattended-upgrades`
  (solo seguridad), crea `deploy` y clona `main` en `/opt/sga`. `generar-env-produccion.sh` crea
  `/opt/sga/tecnologia/.env` (permiso 600) con valores aleatorios (`openssl rand`) y la clave
  Ed25519 de `generar_clave_firma.py` (ejecutado con `python3-cryptography`); nunca imprime los
  valores salvo `CONTRASENA_DEMO`, que se lee una sola vez por SSH para guardarla en el archivo
  local de la autora. `generar-csr.sh` crea la clave y el CSR para `sga.bluescreen404.me` y
  `bluescreen404.me`.
- **Descartado**: cloud-init con todo dentro (más difícil de depurar y de repetir).

## §11. Cabeceras y CDN

- Sin cambios: 003 ya sirve los archivos con huella como `immutable` y la API con `no-store`, así
  Cloudflare cachea solo lo estático. El IP real del cliente (`CF-Connecting-IP`) no se usa:
  la API no registra IP (la auditoría registra usuario y órgano, AC08); se pospone.
