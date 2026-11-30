# Implementation Plan: Despliegue del SGA en producción (incremento 004)

**Branch**: `004-despliegue` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/004-despliegue/spec.md`

## Summary

Incremento de despliegue, sin reglas de negocio nuevas. El SGA de 001–003 corre en **un servidor
EC2** (us-east-2, c7i-flex.large, Ubuntu 24.04, 30 GB gp3, IP elástica) con **Docker Compose** (RC08):
PostgreSQL, Redis, **2 réplicas de la API** detrás de **Nginx** (ADR-012), reinicio automático y
`/health` (ADR-013), los PDF en un volumen del disco del servidor (ADR-010) y **Uptime Kuma**
(C4 nivel 2) solo en la interfaz local. Se publica en `https://sga.bluescreen404.me` detrás de
**Cloudflare** en modo **Full (strict)** con un certificado de origen cuyo CSR se genera en el
servidor. El workflow **CD** pasa de "copiar imágenes" a "actualizar el repositorio del servidor al
commit que pasó el CI y reconstruir", con verificación de `/health` y vuelta atrás. Se valida
**EQ-06** en producción y se repiten **EQ-04, EQ-09** y el estrés de 2 000 VU contra la URL
pública. Decisiones en [research.md](research.md).

## Technical Context

**Language/Version**: Bash (scripts del servidor) · YAML (Compose y GitHub Actions) · Python 3.12
(script de configuración de Uptime Kuma) · k6 (JavaScript, scripts de 003).

**Primary Dependencies**: Docker Engine + plugin Compose v2 · `louislam/uptime-kuma:1` ·
`uptime-kuma-api` (solo en la máquina de la autora) · AWS (EC2, EIP, Budgets) creado por el AWS
MCP · Cloudflare (DNS, proxy, certificado de origen) configurado por la autora.

**Storage**: volúmenes Docker en el disco gp3: `datos_db` (PostgreSQL 16), `documentos` (PDF,
ADR-010), `datos_monitoreo` (Uptime Kuma, SQLite). Sin respaldos automáticos en este incremento.

**Testing**: verificación de `/health` (servidor y URL pública), prueba de recuperación EQ-06
(`docker kill` × 3 + Uptime Kuma), k6 (EQ-04, EQ-09, estrés) contra producción, Newman y el CI
existente sin cambios.

**Target Platform**: Ubuntu 24.04 LTS x86_64 en EC2; GitHub Actions `ubuntu-latest`.

**Project Type**: aplicación web (API REST + SPA) con infraestructura de despliegue.

**Performance Goals**: EQ-04 p95 < 2 s con 20 VU; EQ-09 p95 < 2 s con 40 VU y 2 instancias;
EQ-06 recuperación < 60 s; CD completo < 15 min; arranque tras reinicio del servidor < 5 min.

**Constraints**: `docs/` no se modifica; ningún secreto se versiona ni se imprime; la clave del
certificado de origen no sale del servidor; recursos solo en us-east-2; gasto vigilado por una
alerta de 40 USD (research §2); tras la evaluación final la instancia se detiene o se elimina.

**Scale/Scope**: 1 servidor, 1 grupo de seguridad, 1 IP elástica, 1 presupuesto; 1 Compose de
despliegue modificado, 1 workflow modificado, 6 scripts en `tecnologia/despliegue/`, evidencias de
4 escenarios, README.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cumplimiento en este plan | Estado |
|---|---|---|
| I. Fidelidad a `docs/` | Docker Compose (RC08), Nginx con varias instancias (ADR-012), `/health` y reinicio (ADR-013), PDF en disco (ADR-010), Uptime Kuma (C4 nivel 2). Cloudflare y AWS son entorno externo, no contenedores; conflictos C1–C5 reportados en la spec. `docs/` no se toca | ✅ |
| II. SDD | spec, plan, tasks antes de tocar scripts; trazado a EQ-04/06/09 y AC01 | ✅ |
| III. Incremental | El sistema sigue funcionando en local; el despliegue se hace por fases (servidor → HTTPS → CD → monitoreo → carga) | ✅ |
| IV. API REST | Sin cambios en la API; `/health` es el punto de verificación del CD y del monitor | ✅ |
| V. Diseño limpio | Sin cambios en el código de la aplicación | ✅ |
| VI. Pruebas / pipeline | El CD solo corre si el CI de `main` termina en verde; el CI no cambia | ✅ |
| VII. Atributos de calidad | EQ-06 por fin validado con `docker kill` + Uptime Kuma; EQ-04/EQ-09 con k6 (desviación aprobada v1.1.0) y estrés de 2 000 VU; evidencias en `evidencias/` | ✅ |
| VIII. Datos y caché | Mismo esquema y migraciones; pool 2 × 20 ≤ 90; Redis DV-11 sin cambios; datos solo seeds ficticios (RC13) | ✅ |
| IX. Reglas de dominio | Sin cambios; la clave Ed25519 de producción es nueva | ✅ |
| X. Seguridad | HTTPS de punta a punta (AC01, DT-02 cerrada en 003 y ahora en producción real); puertos web solo para Cloudflare; SSH solo con clave; secretos nuevos en `.env` 600 fuera del repositorio; huella del host obligatoria en el CD | ✅ |
| XI. Español | Documentos, scripts y commits en español | ✅ |

**Re-check post-diseño**: sin cambios; ninguna violación que justificar.

## Project Structure

### Documentation (this feature)

```text
specs/004-despliegue/
├── plan.md
├── research.md
├── data-model.md          # Recursos y configuración del despliegue (no hay datos de negocio nuevos)
├── quickstart.md          # Cómo validar el despliegue de punta a punta
├── contracts/
│   ├── despliegue-cd.md       # Workflow CD v2 (reemplaza al de 003)
│   ├── compose-produccion.md  # Servicios, puertos y volúmenes del servidor
│   └── infraestructura.md     # AWS, Cloudflare y servidor
├── checklists/requirements.md
└── tasks.md               # /speckit-tasks
```

### Source Code (repository root)

```text
.github/workflows/cd.yml                    # Modificado: SSH + desplegar.sh en el servidor
tecnologia/
├── docker-compose.despliegue.yml           # Modificado: build, 2 réplicas, monitoreo
└── despliegue/                             # Nuevo
    ├── preparar-servidor.sh                # Docker, sshd, unattended-upgrades, deploy, clone
    ├── generar-env-produccion.sh           # .env con secretos aleatorios (no los imprime)
    ├── generar-csr.sh                      # Clave + CSR del certificado de origen
    ├── desplegar.sh                        # Lo ejecuta el CD (y la autora a mano)
    ├── ips-cloudflare.sh                   # Rangos vigentes de Cloudflare
    ├── eq06_recuperacion.sh                # docker kill × 3 y tiempos
    └── configurar_uptime_kuma.py           # Monitores cada 20 s (por túnel SSH)
evidencias/
├── DESPLIEGUE/      # health, cabeceras TLS, puertos cerrados, ejecución del CD
├── EQ-06/produccion/
├── EQ-04/produccion/
├── EQ-09/produccion/
└── ESTRES/produccion/
README.md            # URL de producción y operación
```

**Structure Decision**: los scripts de operación viven en `tecnologia/despliegue/` junto al
Compose que usan; la infraestructura de AWS se crea con el AWS MCP y se documenta en
`contracts/infraestructura.md` (identificadores, no secretos), sin IaC versionada (un solo
servidor; DA07).

## Fases de ejecución

1. **Infraestructura** (AWS MCP): par de claves, grupo de seguridad, instancia, IP elástica,
   presupuesto. **Puerta**: confirmación de costo por la autora (research §2).
2. **Servidor**: `preparar-servidor.sh`, `generar-env-produccion.sh`, `generar-csr.sh`.
   **Parada**: la autora configura DNS y certificado en Cloudflare con la IP y el CSR.
3. **HTTPS y arranque (US1)**: instalar `sga.crt`, `up -d --build` con 2 réplicas, `/health`
   desde el servidor y desde la URL pública.
4. **CD (US2)**: workflow v2, usuario `deploy`, secretos en GitHub, prueba con un push.
5. **Monitoreo y EQ-06 (US3)**: Uptime Kuma, monitores, prueba de recuperación.
6. **Carga (US4)**: k6 EQ-04, EQ-09 y estrés contra la URL pública.
7. **Cierre**: evidencias, README, merge `--no-ff` a `main`.

## Complexity Tracking

Sin violaciones de la constitución. Notas registradas:

| Decisión | Por qué | Alternativa más simple descartada |
|---|---|---|
| Build en el servidor en lugar de imágenes del CI | El servidor ya tiene el repositorio; sin registro ni transferencia de imágenes | `docker save | ssh` de 003: lento y con el Compose fuera de sincronía |
| Puerto 22 abierto a Internet | Los ejecutores de GitHub Actions no tienen IP fija | IP fija de la autora: rompe el CD |
| c7i-flex.large (≈ 68 USD/mes, pagado con créditos) en lugar de t3.medium | El plan FREE solo admite tipos de la capa gratuita; mismos 4 GB | t3.small: 2 GB, riesgo de falta de memoria |
