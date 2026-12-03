# Tasks: Despliegue del SGA en producción (incremento 004)

**Input**: Design documents from `specs/004-despliegue/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: no se piden pruebas automatizadas nuevas del código; la validación son las
verificaciones del quickstart y las evidencias de EQ-06, EQ-04 y EQ-09 (principio VII).

**Organization**: por historia de usuario. Las fases 1 y 2 crean la infraestructura y el
servidor; tienen paradas obligatorias con la autora (costo y Cloudflare).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (scripts versionados)

- [x] T001 [P] Crear `tecnologia/despliegue/preparar-servidor.sh` (idempotente, con sudo): Docker Engine y plugin Compose del repositorio oficial, sshd sin contraseñas (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`), fail2ban con la cárcel `sshd`, `unattended-upgrades` solo seguridad, usuario `deploy` (grupo `docker`) y clon de `main` en `/opt/sga` con dueño `deploy` (research §10; data-model.md Servidor.Usuarios, Servidor.Repositorio)
- [x] T002 [P] Crear `tecnologia/despliegue/generar-env-produccion.sh`: copia `.env.example` a `/opt/sga/tecnologia/.env` (600, dueño `deploy`) con `POSTGRES_PASSWORD`, `DATABASE_URL`, `JWT_SECRETO`, `CONTRASENA_DEMO` aleatorios (`openssl rand`) y la clave de `backend/scripts/generar_clave_firma.py`; no imprime valores y no sobrescribe un `.env` existente (data-model.md Servidor.Configuración de producción)
- [x] T003 [P] Crear `tecnologia/despliegue/generar-csr.sh`: clave EC P-256 o RSA 2048 en `tecnologia/certs/sga.key` (600) y CSR con SAN `sga.bluescreen404.me` y `bluescreen404.me` en `tecnologia/certs/sga.csr`; imprime solo el CSR (data-model.md Servidor.Certificado de origen)
- [x] T004 [P] Crear `tecnologia/despliegue/ips-cloudflare.sh` que imprima los rangos IPv4/IPv6 vigentes de Cloudflare (research §4)
- [x] T005 Modificar `tecnologia/docker-compose.despliegue.yml` según contracts/compose-produccion.md: `build:` para `api` y `web`, `deploy.replicas: 2` en `api`, servicio `monitoreo` (`louislam/uptime-kuma:1`, `127.0.0.1:3001`, volumen `datos_monitoreo`), `SGA_DOMINIO=sga.bluescreen404.me`, certs de solo lectura y healthcheck de `web`
- [x] T006 [P] Crear `tecnologia/despliegue/desplegar.sh <sha>` según contracts/despliegue-cd.md (checkout del commit, `up -d --build`, espera de `/health` 120 s, vuelta atrás y `image prune`)
- [x] T007 Verificar en local `docker compose -f tecnologia/docker-compose.despliegue.yml config` y `bash -n` de los scripts; commit `feat(despliegue): scripts del servidor y Compose de producción`

## Phase 2: Foundational (infraestructura; bloquea todas las historias)

**⚠️ Puerta de costo**: antes de T009, confirmar con la autora el gasto previsto (research §2).

- [x] T008 Comprobar con el AWS MCP (perfil `sga`) la cuenta, la región us-east-2 y el plan (`freetier get-account-plan-state`)
- [x] T009 Crear el par de claves `sga-admin` y guardar la privada en `~/.ssh/sga-admin.pem` con permisos de solo dueño, fuera del repositorio (data-model.md Recursos de AWS.Par de claves)
- [x] T010 Crear el grupo de seguridad `sga-produccion` con 22/tcp abierto y 80/443 solo para los rangos de T004 (data-model.md Recursos de AWS.Grupo de seguridad)
- [x] T011 Lanzar la instancia `c7i-flex.large` (research §2) Ubuntu 24.04 (AMI del parámetro SSM de Canonical), 30 GB gp3 cifrado, IMDSv2, `Name=sga-produccion` (data-model.md Recursos de AWS.Instancia)
- [x] T012 Asignar y asociar la IP elástica (data-model.md Recursos de AWS.IP elástica)
- [x] T013 Crear el presupuesto `sga-mensual` de 40 USD (avisos 50/80/100 %) al correo de la autora (data-model.md Recursos de AWS.Presupuesto)
- [x] T014 Registrar identificadores (no secretos) en `evidencias/DESPLIEGUE/infraestructura.md`
- [x] T015 Ejecutar T001 por SSH como `ubuntu`; verificar `docker compose version`, `sshd -T | grep -i passwordauthentication` y `unattended-upgrades`
- [x] T016 Ejecutar T002 en el servidor; leer una sola vez `CONTRASENA_DEMO` y guardarla en `~/sga-produccion-credenciales.txt` de la autora (data-model.md Archivo de credenciales local)
- [x] T017 Ejecutar T003 en el servidor y obtener el CSR
- [x] T018 **PARADA**: entregar a la autora la IP elástica, el CSR y los nombres de los secretos del CD; ella configura DNS y certificado de origen en Cloudflare (contracts/infraestructura.md)

**Checkpoint**: servidor listo, sin la aplicación levantada.

## Phase 3: User Story 1 - Usar el SGA en producción por HTTPS (Priority: P1) 🎯 MVP

**Goal**: el sistema responde en `https://sga.bluescreen404.me` con 2 instancias de la API.

**Independent Test**: quickstart pasos 1–4.

- [x] T019 [US1] Instalar el certificado de origen recibido en `/opt/sga/tecnologia/certs/sga.crt` y verificar que corresponde a `sga.key` (comparar la clave pública)
- [x] T020 [US1] `docker compose -f docker-compose.despliegue.yml up -d --build` en `/opt/sga/tecnologia`; comprobar 2 réplicas `healthy` y `curl -ks https://localhost/health`
- [x] T021 [US1] Verificar desde fuera: redirección 301, `/health` público sin `-k`, conexión directa a la IP rechazada, inicio de sesión y PDF AUTENTICO; guardar en `evidencias/DESPLIEGUE/us1-https.md`
- [x] T022 [US1] Reiniciar el servidor y comprobar que todo vuelve en < 5 min con los PDF intactos (SC-006); anotar en `evidencias/DESPLIEGUE/us1-https.md`

**Checkpoint**: MVP en línea.

## Phase 4: User Story 2 - Actualización automática al integrar en main (Priority: P2)

**Goal**: un push a main con CI verde se despliega solo; uno roto vuelve atrás.

**Independent Test**: quickstart paso 5.

- [x] T023 [US2] Reescribir `.github/workflows/cd.yml` según contracts/despliegue-cd.md (SSH + `desplegar.sh`, `SSH_HUELLA_HOST` obligatorio, `StrictHostKeyChecking=yes`, sin imprimir secretos)
- [x] T024 [US2] Generar la clave SSH exclusiva de `deploy`, instalar la pública en `/home/deploy/.ssh/authorized_keys` y obtener `known_hosts` del servidor (data-model.md Servidor.Usuarios)
- [x] T025 [US2] Cargar los secretos en GitHub (`gh secret set` o la autora en la web) y borrar la clave privada local de `deploy`
- [x] T026 [US2] Probar `desplegar.sh` en el servidor como `deploy` (antes del merge): (a) con el último commit de `004-despliegue` → sale con 0 y `/health` responde; (b) vuelta atrás: con `DESPLIEGUE_URL_SALUD=https://localhost:9/health` (puerto sin servicio; `/no-existe` no sirve porque Nginx responde 200 con el index de la SPA) → sale con 1 y el repositorio vuelve al commit anterior con el sistema sano (acceptance US2-3); guardar en `evidencias/DESPLIEGUE/us2-cd.md`. La prueba del CD real por push a main es T039
- [x] T027 [US2] Actualizar la referencia de 003 en `specs/003-calidad-final/contracts/despliegue-cd.md` con una nota que remita al contrato v2 de 004

## Phase 5: User Story 3 - Disponibilidad monitoreada y recuperación (EQ-06) (Priority: P2)

**Goal**: Uptime Kuma registra caídas y la API se recupera en < 1 min.

**Independent Test**: quickstart paso 6.

- [x] T028 [P] [US3] Crear `tecnologia/despliegue/configurar_uptime_kuma.py` (paquete `uptime-kuma-api`): crea el administrador si no existe y los 3 monitores HTTP cada 20 s de research §8; lee la contraseña de una variable de entorno
- [x] T029 [P] [US3] Crear `tecnologia/despliegue/eq06_recuperacion.sh`: 3 × `docker kill sga-api-1`, sondeo de `/health` de esa instancia cada 1 s, tiempos en CSV y Markdown
- [x] T030 [US3] Configurar Uptime Kuma por el túnel SSH y guardar sus credenciales en `~/sga-produccion-credenciales.txt`
- [x] T031 [US3] Ejecutar T029 en el servidor; guardar resultados y la exportación/captura del historial de Uptime Kuma en `evidencias/EQ-06/produccion/`

## Phase 6: User Story 4 - Rendimiento medido en producción (Priority: P3)

**Goal**: EQ-04, EQ-09 y estrés medidos contra la URL pública.

**Independent Test**: quickstart paso 7.

- [x] T032 [US4] k6 `eq04_rendimiento.js` (20 VU, 5 min) contra `https://sga.bluescreen404.me`; resumen en `evidencias/EQ-04/produccion/`
- [x] T033 [US4] k6 `eq09_escalabilidad.js` con `--scale api=1` y luego `--scale api=2`; resúmenes y comparación en `evidencias/EQ-09/produccion/`
- [x] T034 [US4] k6 `estres_2000.js`; resumen (p95, errores, punto de quiebre, límites de Cloudflare si aparecen) en `evidencias/ESTRES/produccion/`; comprobar que el servidor vuelve a `healthy`

## Phase 7: Polish & Cross-Cutting Concerns

- [x] T035 [P] README: URL de producción, arquitectura del despliegue, cómo desplegar, monitorear y medir, sin secretos (`README.md`)
- [x] T036 [P] Actualizar `evidencias/README.md` con las carpetas de producción
- [x] T037 Revisar que ningún secreto quedó en el repositorio (`git grep` de patrones de clave y del valor de las contraseñas) ni en los registros del CD
- [x] T038 Marcar las tareas, commit y push por fase; `git merge --no-ff 004-despliegue` en `main` y push
- [x] T039 [US2] Verificar el CD real disparado por el push de T038: CI verde → CD verde y `git -C /opt/sga rev-parse HEAD` igual al commit de `main`; añadirlo a `evidencias/DESPLIEGUE/us2-cd.md` (acceptance US2-1)
- [x] T040 Preguntar a la autora si conserva los recursos de AWS o los detiene/elimina para reducir el costo

## Phase 8: Ajustes tras las pruebas en producción (2026-12-02)

- [x] T041 Limpiar los datos de prueba de producción (base de datos y PDF) con respaldo previo, conservando Uptime Kuma, `.env` y certificados; registrar en `evidencias/DESPLIEGUE/limpieza-datos.md`
- [x] T042 [P] Backend: `totales_por_estado` en la bandeja con un solo `COUNT ... GROUP BY estado` en `tecnologia/backend/app/modules/requests/` y su prueba en `tests/integracion/test_registro_envio.py` (FR-020)
- [x] T043 [P] Frontend: resumen con los totales de todas las solicitudes visibles en `tecnologia/frontend/src/paginas/Bandeja.tsx` y `src/logica/estados.ts`, con sus pruebas de Jest (FR-020)

## Dependencies & Execution Order

- Fase 1 → Fase 2 (los scripts se ejecutan en el servidor) → **parada T018** → Fase 3 (US1).
- US2 y US3 dependen de US1 (sistema en línea); son independientes entre sí.
- US4 depende de US1; EQ-09 con 1 instancia no debe coincidir con la prueba EQ-06.
- Fase 7 al final; T038 tras T026 (prueba manual del script), y T039 después de T038 porque el
  merge a main es lo que dispara el CD real.

## Parallel Example

```text
Fase 1: T001, T002, T003, T004 y T006 en paralelo (archivos distintos); luego T005 y T007.
US3:    T028 y T029 en paralelo; luego T030 y T031.
Polish: T035 y T036 en paralelo.
```

## Implementation Strategy

MVP = Fases 1–3 (sistema en HTTPS con 2 instancias). Luego CD (US2), monitoreo (US3) y carga
(US4), con commit y push al terminar cada fase.
