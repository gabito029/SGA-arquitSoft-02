# Quickstart: validar el despliegue (incremento 004)

Requisitos: la infraestructura y el servidor de [contracts/infraestructura.md](contracts/infraestructura.md),
el DNS y el certificado de origen en Cloudflare, y k6 en la máquina de la autora.

1. **Servidor** (`ssh -i ~/.ssh/sga-admin.pem ubuntu@<IP>`):
   `cd /opt/sga/tecnologia && docker compose -f docker-compose.despliegue.yml ps` → `db`, `cache`,
   `sga-api-1`, `sga-api-2`, `web` y `monitoreo` en `running (healthy)`.
   `curl -ks https://localhost/health` → estado sano.
2. **URL pública**: `curl -sI http://sga.bluescreen404.me` → 301 a `https://`;
   `curl -s https://sga.bluescreen404.me/health` → estado sano, sin `-k`.
3. **Origen cerrado**: `curl -m 5 -k https://<IP>/health` desde fuera de Cloudflare → tiempo de
   espera agotado.
4. **Flujo**: iniciar sesión con `oficial.bim11` y la `CONTRASENA_DEMO` del archivo local de
   credenciales; emitir y verificar un PDF (AUTENTICO).
5. **CD**: push a `main` → CI verde → CD verde; `git -C /opt/sga rev-parse HEAD` = commit del push.
6. **EQ-06**: `sudo bash tecnologia/despliegue/eq06_recuperacion.sh` en el servidor (mata el proceso de `sga-api-1`; `docker kill` no activa el reinicio) → 3 tiempos < 60 s;
   Uptime Kuma (por el túnel) muestra 3 caídas y recuperaciones de `API instancia 1`.
7. **Carga**: `k6 run -e BASE_URL=https://sga.bluescreen404.me -e CONTRASENA=... tecnologia/pruebas/k6/eq04_rendimiento.js`
   (y `eq09_escalabilidad.js`, `estres_2000.js`) → p95 < 2 s en EQ-04 y EQ-09.
8. **Reinicio**: `sudo reboot` → en < 5 min todo vuelve a `healthy` y los PDF siguen verificando.
